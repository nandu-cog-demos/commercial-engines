from sqlalchemy import delete, select

from app.models import Engine, SbCompliance, SbStatus, ServiceBulletin


def _sb_id(client, sb_number):
    sbs = client.get("/api/v1/service-bulletins").json()
    return next(s["id"] for s in sbs if s["sbNumber"] == sb_number)


def _rows(client, sb_number, focus=None):
    url = f"/api/v1/service-bulletins/{_sb_id(client, sb_number)}/impact"
    resp = client.get(url, params={"focus": focus} if focus else None)
    assert resp.status_code == 200
    return {e["serial"]: e for e in resp.json()["engines"]}


def _delete_record(db, serial, sb_number):
    engine_id = db.scalar(select(Engine.id).where(Engine.serial == serial))
    sb_id = db.scalar(select(ServiceBulletin.id).where(ServiceBulletin.sb_number == sb_number))
    db.execute(
        delete(SbCompliance).where(SbCompliance.engine_id == engine_id, SbCompliance.sb_id == sb_id)
    )
    db.commit()


def test_open_engine_past_deadline_is_overdue_and_complied_is_not(client):
    rows = _rows(client, "TF9-73-0044")
    open_row = rows["TF9-001234"]
    assert open_row["recordedStatus"] == "OPEN"
    assert open_row["csn"] == 14250
    assert open_row["cycleMargin"] == -1250
    assert open_row["cycleMarginLabel"] == "-1,250"
    assert open_row["overdue"] is True
    assert rows["TF9-000812"]["recordedStatus"] == "COMPLIED"
    assert rows["TF9-000812"]["overdue"] is False


def test_missing_record_is_no_record_counted_as_open_work(client, db):
    _delete_record(db, "TF9-000812", "TF9-73-0044")
    rows = _rows(client, "TF9-73-0044")
    no_record = rows["TF9-000812"]
    assert no_record["recordedStatus"] == "NO_RECORD"
    assert rows["TF9-001234"]["recordedStatus"] == "OPEN"
    assert no_record["compliedDate"] is None
    assert no_record["compliedAtCsn"] is None
    assert no_record["cycleMargin"] == 3200
    assert no_record["overdue"] is False
    assert set(_rows(client, "TF9-73-0044", focus="open")) == {"TF9-000812", "TF9-001234"}


def test_missing_record_past_active_deadline_is_overdue(client, db):
    _delete_record(db, "TF9-001234", "TF9-73-0044")
    row = _rows(client, "TF9-73-0044")["TF9-001234"]
    assert row["recordedStatus"] == "NO_RECORD"
    assert row["cycleMargin"] == -1250
    assert row["overdue"] is True


def test_complied_row_shows_evidence_and_no_margin(client):
    row = _rows(client, "TF9-73-0044")["TF9-000812"]
    assert row["compliedDate"] == "2026-02-09"
    assert row["compliedAtCsn"] == 9400
    assert row["cycleMargin"] is None
    assert row["cycleMarginLabel"] == "—"


def test_terminated_bulletin_is_never_overdue(client):
    row = _rows(client, "TF9-72-0019")["TF9-001750"]
    assert row["recordedStatus"] == "OPEN"
    assert row["cycleMargin"] == 9000 - 15020
    assert row["overdue"] is False


def test_superseded_bulletin_is_never_overdue(client, db):
    sb = db.scalar(select(ServiceBulletin).where(ServiceBulletin.sb_number == "TF9-73-0044"))
    sb.status = SbStatus.SUPERSEDED
    db.commit()
    assert _rows(client, "TF9-73-0044")["TF9-001234"]["overdue"] is False


def test_bulletin_without_deadline_is_never_overdue(client):
    row = _rows(client, "TF9-79-0012")["TF9-002000"]
    assert row["recordedStatus"] == "OPEN"
    assert row["cycleMargin"] is None
    assert row["cycleMarginLabel"] == "No deadline"
    assert row["overdue"] is False


def test_focus_open_keeps_only_open_work(client):
    assert list(_rows(client, "TF9-73-0044", focus="open")) == ["TF9-001234"]
    assert list(_rows(client, "TF9-73-0044")) == ["TF9-000812", "TF9-001234"]


def test_invalid_focus_is_422(client):
    resp = client.get(
        f"/api/v1/service-bulletins/{_sb_id(client, 'TF9-73-0044')}/impact",
        params={"focus": "closed"},
    )
    assert resp.status_code == 422
