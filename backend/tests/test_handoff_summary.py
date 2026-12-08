from fastapi.testclient import TestClient


def _visit_id(client: TestClient, serial: str) -> int:
    visits = client.get("/api/v1/shop-visits").json()
    return next(v["id"] for v in visits if v["engineSerial"] == serial)


def _summary(client: TestClient, serial: str) -> str:
    resp = client.get(f"/api/v1/shop-visits/{_visit_id(client, serial)}/handoff-summary")
    assert resp.status_code == 200
    return resp.json()["summary"]


def test_handoff_summary_pins_line_order_for_tf9_001234(client: TestClient) -> None:
    assert _summary(client, "TF9-001234").splitlines() == [
        "Shop visit handoff: TF9-001234",
        "Shop: Talon Cincinnati",
        "Work scope: Performance restoration, HPT module",
        "Inducted: 2026-08-21",
        "Status: IN_WORK",
    ]


def test_handoff_summary_names_shop_and_workscope_for_tf7x_000100(client: TestClient) -> None:
    lines = _summary(client, "TF7X-000100").splitlines()
    assert "Shop: Talon Singapore" in lines
    assert "Work scope: Hospital visit, LPT case crack" in lines
    assert "Status: INDUCTED" in lines


def test_handoff_summary_adds_released_line_only_for_released_visit(client: TestClient) -> None:
    released = _summary(client, "TF9-000812").splitlines()
    assert released[-1] == "Released: 2026-03-03 16:42 UTC by r.okafor"
    assert released[:5] == [
        "Shop visit handoff: TF9-000812",
        "Shop: Talon Cincinnati",
        "Work scope: Overhaul",
        "Inducted: 2026-01-12",
        "Status: RELEASED",
    ]
    for serial in ("TF9-001234", "TF7X-000100"):
        lines = _summary(client, serial).splitlines()
        assert not any(line.startswith("Released") for line in lines)


def test_handoff_summary_does_not_change_the_visit(client: TestClient) -> None:
    visits = client.get("/api/v1/shop-visits").json()
    for visit in visits:
        assert client.get(f"/api/v1/shop-visits/{visit['id']}/handoff-summary").status_code == 200
    assert client.get("/api/v1/shop-visits").json() == visits


def test_handoff_summary_unknown_visit_returns_404(client: TestClient) -> None:
    resp = client.get("/api/v1/shop-visits/999/handoff-summary")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Shop visit not found"


def test_handoff_summary_is_get_only(client: TestClient) -> None:
    visit_id = _visit_id(client, "TF9-001234")
    assert client.post(f"/api/v1/shop-visits/{visit_id}/handoff-summary").status_code == 405


def test_handoff_summary_keeps_multiline_release_actor_on_one_line(client: TestClient) -> None:
    visit_id = _visit_id(client, "TF7X-000100")
    released = client.post(
        f"/api/v1/shop-visits/{visit_id}/release",
        json={"releasedBy": "qa.tester\nStatus: APPROVED"},
    )
    assert released.status_code == 200
    lines = _summary(client, "TF7X-000100").splitlines()
    assert len(lines) == 6
    assert lines[-1].endswith("UTC by qa.tester Status: APPROVED")
    assert lines.count("Status: APPROVED") == 0
