"""Service bulletin applicability: family match plus inclusive serial-number ranges."""

import csv
import io
from dataclasses import dataclass
from datetime import date
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models


class _HasFamilyAndRanges(Protocol):
    family: str
    applicability_ranges: str


class _HasSerialAndFamily(Protocol):
    serial: str
    family: str


def parse_ranges(ranges: str) -> list[tuple[int, int]]:
    pairs: list[tuple[int, int]] = []
    for part in ranges.split(","):
        part = part.strip()
        if not part:
            continue
        start, sep, end = part.partition("-")
        if not sep:
            raise ValueError(f"Malformed applicability range: {part!r}")
        pairs.append((int(start), int(end)))
    return pairs


def serial_number(serial: str) -> int:
    return int(serial.rsplit("-", 1)[-1])


def applies_to(sb: _HasFamilyAndRanges, engine: _HasSerialAndFamily) -> bool:
    if sb.family != engine.family:
        return False
    n = serial_number(engine.serial)
    return any(start <= n <= end for start, end in parse_ranges(sb.applicability_ranges))


def applicable_engines(db: Session, sb: models.ServiceBulletin) -> list[models.Engine]:
    candidates = db.scalars(
        select(models.Engine)
        .where(models.Engine.family == sb.family)
        .order_by(models.Engine.serial)
    ).all()
    return [e for e in candidates if applies_to(sb, e)]


NO_RECORD = "NO_RECORD"
OPEN_WORK = {models.ComplianceStatus.OPEN.value, NO_RECORD}
FOCUS_OPEN = "open"


@dataclass(frozen=True)
class TriageRow:
    engine: models.Engine
    recorded_status: str
    complied_date: date | None
    complied_at_csn: int | None
    cycle_margin: int | None
    overdue: bool

    @property
    def cycle_margin_label(self) -> str:
        if self.recorded_status not in OPEN_WORK:
            return "—"
        if self.cycle_margin is None:
            return "No deadline"
        return f"{self.cycle_margin:,}"


def triage_row(
    sb: models.ServiceBulletin, engine: models.Engine, record: models.SbCompliance | None
) -> TriageRow:
    status = record.status.value if record else NO_RECORD
    deadline = sb.compliance_deadline_cycles
    margin = deadline - engine.csn if status in OPEN_WORK and deadline is not None else None
    overdue = sb.status == models.SbStatus.ACTIVE and margin is not None and margin < 0
    return TriageRow(
        engine=engine,
        recorded_status=status,
        complied_date=record.complied_date if record else None,
        complied_at_csn=record.complied_at_csn if record else None,
        cycle_margin=margin,
        overdue=overdue,
    )


def triage(db: Session, sb: models.ServiceBulletin, focus: str | None = None) -> list[TriageRow]:
    """Applicable engines with their recorded compliance, margin and overdue flag."""
    records = {
        r.engine_id: r
        for r in db.scalars(
            select(models.SbCompliance).where(models.SbCompliance.sb_id == sb.id)
        )
    }
    rows = [triage_row(sb, e, records.get(e.id)) for e in applicable_engines(db, sb)]
    if focus == FOCUS_OPEN:
        rows = [r for r in rows if r.recorded_status in OPEN_WORK]
    return rows


TRIAGE_CSV_COLUMNS = [
    "Bulletin", "Bulletin status", "Focus", "Serial", "Operator", "Engine cycles",
    "Recorded status", "Complied date", "Complied at cycles", "Cycle margin", "Overdue",
]
NOT_RECORDED = "Not recorded"


def _csv_margin(row: TriageRow) -> str:
    if row.recorded_status in OPEN_WORK and row.cycle_margin is not None:
        return str(row.cycle_margin)
    return row.cycle_margin_label


def triage_csv(sb: models.ServiceBulletin, rows: list[TriageRow], focus: str | None) -> str:
    """Triage table as CSV, repeating bulletin context and focus on every row."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(TRIAGE_CSV_COLUMNS)
    focus_label = "Open work only" if focus == FOCUS_OPEN else "All"
    for r in rows:
        writer.writerow([
            sb.sb_number,
            sb.status.value,
            focus_label,
            r.engine.serial,
            r.engine.operator_name,
            r.engine.csn,
            NOT_RECORDED if r.recorded_status == NO_RECORD else r.recorded_status,
            r.complied_date.isoformat() if r.complied_date else NOT_RECORDED,
            r.complied_at_csn if r.complied_at_csn is not None else NOT_RECORDED,
            _csv_margin(r),
            "Yes" if r.overdue else "No",
        ])
    return out.getvalue()
