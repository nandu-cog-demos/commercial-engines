import csv
import io

from sqlalchemy import select

from app.models import Engine, SbCompliance, ShopVisit

HEADER = [
    "Bulletin", "Bulletin status", "Focus", "Serial", "Operator", "Engine cycles",
    "Recorded status", "Complied date", "Complied at cycles", "Cycle margin", "Overdue",
]


def _sb_id(client, sb_number):
    sbs = client.get("/api/v1/service-bulletins").json()
    return next(s["id"] for s in sbs if s["sbNumber"] == sb_number)


def _csv_url(client, sb_number):
    return f"/api/v1/service-bulletins/{_sb_id(client, sb_number)}/triage.csv"


def _download(client, sb_number, focus=None):
    resp = client.get(_csv_url(client, sb_number), params={"focus": focus} if focus else None)
    assert resp.status_code == 200
    return resp, list(csv.reader(io.StringIO(resp.text)))


def _by_serial(rows):
    return {r[3]: dict(zip(HEADER, r)) for r in rows[1:]}


def test_full_export_has_header_and_both_applicable_engines(client):
    resp, rows = _download(client, "TF9-73-0044")
    assert resp.headers["content-type"].startswith("text/csv")
    assert resp.headers["content-disposition"] == 'attachment; filename="TF9-73-0044-triage.csv"'
    assert rows[0] == HEADER
    assert [r[3] for r in rows[1:]] == ["TF9-000812", "TF9-001234"]
    by_serial = _by_serial(rows)
    assert by_serial["TF9-001234"] == {
        "Bulletin": "TF9-73-0044", "Bulletin status": "ACTIVE", "Focus": "All",
        "Serial": "TF9-001234", "Operator": "Northwind Air", "Engine cycles": "14250",
        "Recorded status": "OPEN", "Complied date": "Not recorded",
        "Complied at cycles": "Not recorded", "Cycle margin": "-1250", "Overdue": "Yes",
    }
    complied = by_serial["TF9-000812"]
    assert complied["Recorded status"] == "COMPLIED"
    assert complied["Complied date"] == "2026-02-09"
    assert complied["Complied at cycles"] == "9400"
    assert complied["Cycle margin"] == "—"
    assert complied["Overdue"] == "No"


def test_open_focus_export_keeps_only_open_work(client):
    _, rows = _download(client, "TF9-73-0044", focus="open")
    assert [r[3] for r in rows[1:]] == ["TF9-001234"]
    assert {r[2] for r in rows[1:]} == {"Open work only"}


def test_open_focus_export_with_no_open_work_is_header_only(client):
    # TF9-72-0027 applies only to TF9-000812, which has complied.
    _, rows = _download(client, "TF9-72-0027", focus="open")
    assert rows == [HEADER]


def test_csv_is_documented_as_text_csv(client):
    op = client.get("/openapi.json").json()["paths"][
        "/api/v1/service-bulletins/{sb_id}/triage.csv"
    ]["get"]
    assert "text/csv" in op["responses"]["200"]["content"]


def test_invalid_focus_is_422(client):
    resp = client.get(_csv_url(client, "TF9-73-0044"), params={"focus": "all"})
    assert resp.status_code == 422


def test_no_deadline_and_missing_record_use_plain_words(client, db):
    _, rows = _download(client, "TF9-79-0012")
    assert _by_serial(rows)["TF9-002000"]["Cycle margin"] == "No deadline"
    engine_id = db.scalar(select(Engine.id).where(Engine.serial == "TF9-002000"))
    record = db.scalar(
        select(SbCompliance).where(
            SbCompliance.engine_id == engine_id,
            SbCompliance.sb_id == _sb_id(client, "TF9-79-0012"),
        )
    )
    db.delete(record)
    db.commit()
    _, rows = _download(client, "TF9-79-0012")
    assert _by_serial(rows)["TF9-002000"]["Recorded status"] == "Not recorded"


def test_commas_and_quotes_round_trip(client, db):
    engine = db.scalar(select(Engine).where(Engine.serial == "TF9-001234"))
    engine.operator_name = 'Northwind "North", Air'
    db.commit()
    resp, rows = _download(client, "TF9-73-0044")
    assert '"Northwind ""North"", Air"' in resp.text
    assert _by_serial(rows)["TF9-001234"]["Operator"] == 'Northwind "North", Air'


def test_unknown_bulletin_is_404(client):
    resp = client.get("/api/v1/service-bulletins/999999/triage.csv")
    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "SB_NOT_FOUND"


def _snapshot(db):
    db.expire_all()
    return (
        [(c.engine_id, c.sb_id, c.status, c.complied_date, c.complied_at_csn)
         for c in db.scalars(select(SbCompliance).order_by(SbCompliance.id))],
        [(v.id, v.status, v.released_at, v.released_by)
         for v in db.scalars(select(ShopVisit).order_by(ShopVisit.id))],
    )


def test_download_is_read_only(client, db):
    before = _snapshot(db)
    _download(client, "TF9-73-0044")
    _download(client, "TF9-73-0044", focus="open")
    assert _snapshot(db) == before


def test_post_to_csv_url_is_not_allowed(client):
    assert client.post(_csv_url(client, "TF9-73-0044")).status_code == 405
