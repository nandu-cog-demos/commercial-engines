from datetime import date

from app.models import SbCategory, SbStatus, ServiceBulletin


def _sb_id(client, sb_number):
    sbs = client.get("/api/v1/service-bulletins").json()
    return next(s["id"] for s in sbs if s["sbNumber"] == sb_number)


def _impact(client, sb_number):
    resp = client.get(f"/api/v1/service-bulletins/{_sb_id(client, sb_number)}/impact")
    assert resp.status_code == 200
    return resp.json()




def test_impact_for_tf9_73_0044_matches_both_ranges_across_operators(client):
    body = _impact(client, "TF9-73-0044")
    assert body["bulletin"]["sbNumber"] == "TF9-73-0044"
    rows = [(e["serial"], e["operatorCode"]) for e in body["engines"]]
    assert rows == [("TF9-000812", "CCG"), ("TF9-001234", "NWA")]
    engine_ids = {e["serial"]: e["id"] for e in client.get("/api/v1/engines").json()}
    for row in body["engines"]:
        assert row["engineId"] == engine_ids[row["serial"]]
        assert {"family", "operatorName", "csn", "position"} <= set(row)


def test_impact_excludes_same_family_serial_outside_ranges(client):
    serials = {e["serial"] for e in _impact(client, "TF9-73-0044")["engines"]}
    assert "TF9-002000" not in serials


def test_raw_records_outside_range_do_not_create_matches(client):
    # Seed logs TF9-72-0027 records on TF9-001234, TF9-001750 and TF9-002000,
    # but its range 000800-000900 only covers TF9-000812.
    serials = [e["serial"] for e in _impact(client, "TF9-72-0027")["engines"]]
    assert serials == ["TF9-000812"]


def test_impact_is_empty_when_no_engine_matches(client, db):
    sb = ServiceBulletin(
        sb_number="TF9-99-0001", title="Fixture with no matching serials", family="TF-9",
        category=SbCategory.OPTIONAL, status=SbStatus.ACTIVE,
        applicability_ranges="009000-009100", compliance_deadline_cycles=None,
        related_ad_number=None, issued_on=date(2026, 1, 1), summary=None,
    )
    db.add(sb)
    db.commit()
    resp = client.get(f"/api/v1/service-bulletins/{sb.id}/impact")
    assert resp.status_code == 200
    assert resp.json()["bulletin"]["sbNumber"] == "TF9-99-0001"
    assert resp.json()["engines"] == []


def test_impact_for_unknown_bulletin_is_404(client):
    resp = client.get("/api/v1/service-bulletins/999999/impact")
    assert resp.status_code == 404
    assert resp.json()["detail"] == {
        "code": "SB_NOT_FOUND",
        "message": "Service bulletin not found",
    }


def test_impact_shows_terminated_bulletin_status(client):
    body = _impact(client, "TF9-72-0019")
    assert body["bulletin"]["status"] == "TERMINATED"
    assert [e["serial"] for e in body["engines"]] == ["TF9-001750"]


def test_release_rules_are_unchanged(client):
    visits = {v["engineSerial"]: v for v in client.get("/api/v1/shop-visits").json()}
    open_resp = client.post(
        f"/api/v1/shop-visits/{visits['TF9-001234']['id']}/release", json={"releasedBy": "qa"}
    )
    assert open_resp.status_code == 200
    assert open_resp.json()["status"] == "RELEASED"
    released_resp = client.post(
        f"/api/v1/shop-visits/{visits['TF9-000812']['id']}/release", json={"releasedBy": "qa"}
    )
    assert released_resp.status_code == 409
