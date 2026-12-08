"""Service bulletin applicability: family match plus inclusive serial-number ranges."""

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
