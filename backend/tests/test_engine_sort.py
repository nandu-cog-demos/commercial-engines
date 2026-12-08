from datetime import datetime

from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select

from app import db as db_module
from app.models import Engine


def _serials(resp: Response) -> list[str]:
    return [e["serial"] for e in resp.json()]


def _csns(resp: Response) -> list[int]:
    return [e["csn"] for e in resp.json()]


def test_engines_sorted_by_csn_descending(client: TestClient) -> None:
    resp = client.get("/api/v1/engines?sort=csn&order=desc")
    assert resp.status_code == 200
    assert _csns(resp) == [22000, 15020, 14250, 9800, 8400, 3100]
    assert _serials(resp)[0] == "TF7X-000100"


def test_engines_sorted_by_csn_ascending(client: TestClient) -> None:
    resp = client.get("/api/v1/engines?sort=csn&order=asc")
    assert resp.status_code == 200
    assert _csns(resp) == [3100, 8400, 9800, 14250, 15020, 22000]
    assert _serials(resp)[0] == "TF9-002000"


def test_engines_sort_without_order_defaults_to_ascending(client: TestClient) -> None:
    resp = client.get("/api/v1/engines?sort=csn")
    assert resp.status_code == 200
    assert _serials(resp)[0] == "TF9-002000"


def test_engines_without_sort_keep_serial_order(client: TestClient) -> None:
    resp = client.get("/api/v1/engines")
    assert resp.status_code == 200
    assert _serials(resp) == [
        "TF7X-000100", "TF7X-000310", "TF9-000812", "TF9-001234", "TF9-001750", "TF9-002000",
    ]


def test_engines_with_equal_csn_fall_back_to_serial_order(client: TestClient) -> None:
    with db_module.SessionLocal() as s:
        for serial in ("TF9-001750", "TF9-001234"):
            s.scalars(select(Engine).where(Engine.serial == serial)).one().csn = 15000
        s.commit()
    for order in ("asc", "desc"):
        serials = _serials(client.get(f"/api/v1/engines?sort=csn&order={order}"))
        assert serials.index("TF9-001234") + 1 == serials.index("TF9-001750")


def test_engines_reject_unknown_sort_field(client: TestClient) -> None:
    resp = client.get("/api/v1/engines?sort=tsn")
    assert resp.status_code == 422
    assert [err["loc"] for err in resp.json()["detail"]] == [["query", "sort"]]


def test_engines_reject_unknown_sort_order(client: TestClient) -> None:
    resp = client.get("/api/v1/engines?sort=csn&order=sideways")
    assert resp.status_code == 422
    assert [err["loc"] for err in resp.json()["detail"]] == [["query", "order"]]


def test_release_behaviour_unchanged_by_engine_sort(client: TestClient) -> None:
    visits = client.get("/api/v1/shop-visits").json()
    open_visit = next(v for v in visits if v["engineSerial"] == "TF9-001234")
    ok = client.post(
        f"/api/v1/shop-visits/{open_visit['id']}/release", json={"releasedBy": "qa.tester"}
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "RELEASED"
    again = client.post(
        f"/api/v1/shop-visits/{open_visit['id']}/release", json={"releasedBy": "qa.tester"}
    )
    assert again.status_code == 409
    assert isinstance(datetime.fromisoformat(ok.json()["releasedAt"]), datetime)
