from fastapi.testclient import TestClient


def _visit_by_serial(client: TestClient, serial: str) -> dict:
    visits = client.get("/api/v1/shop-visits").json()
    return next(v for v in visits if v["engineSerial"] == serial)


def test_shop_visit_detail_returns_in_work_visit_for_tf9_001234(client: TestClient) -> None:
    listed = _visit_by_serial(client, "TF9-001234")
    resp = client.get(f"/api/v1/shop-visits/{listed['id']}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["engineSerial"] == "TF9-001234"
    assert body["engineId"] == listed["engineId"]
    assert body["shop"] == "Talon Cincinnati"
    assert body["workscope"] == "Performance restoration, HPT module"
    assert body["inductedOn"] == "2026-08-21"
    assert body["status"] == "IN_WORK"
    assert body["releasedAt"] is None
    assert body["releasedBy"] is None


def test_shop_visit_detail_is_stable_across_repeated_reads(client: TestClient) -> None:
    visit_id = _visit_by_serial(client, "TF9-001234")["id"]
    first = client.get(f"/api/v1/shop-visits/{visit_id}")
    second = client.get(f"/api/v1/shop-visits/{visit_id}")
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["id"] == visit_id
    assert first.json() == second.json()


def test_shop_visit_detail_unknown_id_returns_404(client: TestClient) -> None:
    resp = client.get("/api/v1/shop-visits/999")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Shop visit not found"


def test_shop_visit_detail_non_numeric_id_is_rejected(client: TestClient) -> None:
    assert client.get("/api/v1/shop-visits/abc").status_code == 422


def test_shop_visit_detail_shows_release_actor_and_time_for_tf9_000812(client: TestClient) -> None:
    visit_id = _visit_by_serial(client, "TF9-000812")["id"]
    body = client.get(f"/api/v1/shop-visits/{visit_id}").json()
    assert body["status"] == "RELEASED"
    assert body["releasedBy"] == "r.okafor"
    assert body["releasedAt"] == "2026-03-03T16:42:00"
    assert body["shop"] == "Talon Cincinnati"
    assert body["workscope"] == "Overhaul"


def test_release_behaviour_unchanged_409_for_released_and_200_for_open(client: TestClient) -> None:
    released_id = _visit_by_serial(client, "TF9-000812")["id"]
    conflict = client.post(
        f"/api/v1/shop-visits/{released_id}/release", json={"releasedBy": "qa.tester"}
    )
    assert conflict.status_code == 409

    open_id = _visit_by_serial(client, "TF7X-000100")["id"]
    ok = client.post(f"/api/v1/shop-visits/{open_id}/release", json={"releasedBy": "qa.tester"})
    assert ok.status_code == 200
    assert ok.json()["status"] == "RELEASED"
    assert ok.json()["releasedBy"] == "qa.tester"
