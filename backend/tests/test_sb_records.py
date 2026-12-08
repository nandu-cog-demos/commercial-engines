from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import delete

from app import db as db_module
from app import models


def _engine_by_serial(client: TestClient, serial: str) -> dict[str, Any]:
    engines = client.get("/api/v1/engines").json()
    return next(e for e in engines if e["serial"] == serial)


def _records(client: TestClient, serial: str) -> dict[str, dict[str, Any]]:
    e = _engine_by_serial(client, serial)
    resp = client.get(f"/api/v1/engines/{e['id']}/sb-records")
    assert resp.status_code == 200
    return {r["sbNumber"]: r for r in resp.json()}


def test_sb_records_show_logged_compliance_date_and_csn(client: TestClient) -> None:
    rec = _records(client, "TF9-000812")["TF9-73-0044"]
    assert rec["status"] == "COMPLIED"
    assert rec["compliedDate"] == "2026-02-09"
    assert rec["compliedAtCsn"] == 9400
    assert rec["sbTitle"] == "Fuel metering unit seal replacement"


def test_sb_records_open_record_has_no_date_or_csn(client: TestClient) -> None:
    rec = _records(client, "TF9-001234")["TF9-72-0031"]
    assert rec["status"] == "OPEN"
    assert rec["compliedDate"] is None
    assert rec["compliedAtCsn"] is None
    assert rec["sbTitle"] == "HPT stage 1 blade retention pin inspection"


def test_sb_records_keep_records_outside_applicability(client: TestClient) -> None:
    tf9_001234 = _records(client, "TF9-001234")
    assert set(tf9_001234) == {"TF9-72-0031", "TF9-73-0044", "TF9-72-0027"}
    assert tf9_001234["TF9-72-0027"]["status"] == "COMPLIED"
    assert tf9_001234["TF9-72-0027"]["compliedAtCsn"] == 11900
    assert _records(client, "TF9-002000")["TF9-72-0027"]["status"] == "OPEN"


def test_sb_records_expose_no_applicability_or_overdue_fields(client: TestClient) -> None:
    rec = _records(client, "TF9-001234")["TF9-72-0031"]
    assert set(rec) == {
        "id", "engineId", "sbId", "sbNumber", "sbTitle", "status", "compliedDate", "compliedAtCsn",
    }
    again = _records(client, "TF9-001234")
    assert {k: v["status"] for k, v in again.items()} == {
        "TF9-72-0031": "OPEN", "TF9-73-0044": "OPEN", "TF9-72-0027": "COMPLIED",
    }


def test_sb_records_empty_for_engine_with_no_records(client: TestClient) -> None:
    e = _engine_by_serial(client, "TF7X-000100")
    resp = client.get(f"/api/v1/engines/{e['id']}/sb-records")
    assert resp.status_code == 200
    assert resp.json() == []


def test_sb_records_empty_after_records_removed(client: TestClient) -> None:
    e = _engine_by_serial(client, "TF9-000812")
    with db_module.SessionLocal() as s:
        s.execute(delete(models.SbCompliance).where(models.SbCompliance.engine_id == e["id"]))
        s.commit()
    resp = client.get(f"/api/v1/engines/{e['id']}/sb-records")
    assert resp.status_code == 200
    assert resp.json() == []


def test_sb_records_unknown_engine_returns_404(client: TestClient) -> None:
    resp = client.get("/api/v1/engines/999/sb-records")
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Engine not found"}


def test_release_behaviour_unchanged_after_reading_sb_records(client: TestClient) -> None:
    _records(client, "TF9-001234")
    visits = {v["engineSerial"]: v for v in client.get("/api/v1/shop-visits").json()}
    open_visit = client.post(
        f"/api/v1/shop-visits/{visits['TF9-001234']['id']}/release", json={"releasedBy": "qa"}
    )
    assert open_visit.status_code == 200
    assert open_visit.json()["status"] == "RELEASED"
    released = client.post(
        f"/api/v1/shop-visits/{visits['TF9-000812']['id']}/release", json={"releasedBy": "qa"}
    )
    assert released.status_code == 409
