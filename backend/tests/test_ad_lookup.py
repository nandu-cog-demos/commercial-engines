from fastapi.testclient import TestClient
from httpx import Response


def _lookup(client: TestClient, q: str) -> Response:
    return client.get("/api/v1/ad-lookup", params={"q": q})


def _numbers(resp: Response) -> list[str]:
    return [row["sbNumber"] for row in resp.json()]


def test_ad_lookup_partial_match_ignores_case_and_surrounding_whitespace(
    client: TestClient,
) -> None:
    resp = _lookup(client, "  ad 2025-14 ")
    assert resp.status_code == 200
    assert _numbers(resp) == ["TF9-72-0031"]


def test_ad_lookup_partial_year_returns_matches_sorted_by_sb_number(client: TestClient) -> None:
    resp = _lookup(client, "2025")
    assert resp.status_code == 200
    assert _numbers(resp) == ["TF9-72-0031", "TF9-73-0044"]


def test_ad_lookup_exact_ad_returns_active_mandatory_bulletin(client: TestClient) -> None:
    resp = _lookup(client, "2025-14-07")
    assert resp.status_code == 200
    rows = resp.json()
    assert len(rows) == 1
    row = rows[0]
    assert row["sbNumber"] == "TF9-72-0031"
    assert row["title"] == "HPT stage 1 blade retention pin inspection"
    assert row["family"] == "TF-9"
    assert row["category"] == "MANDATORY"
    assert row["status"] == "ACTIVE"
    assert row["relatedAdNumber"] == "AD 2025-14-07"


def test_ad_lookup_returns_terminated_bulletin_with_status(client: TestClient) -> None:
    resp = _lookup(client, "2023-08-11")
    assert resp.status_code == 200
    rows = resp.json()
    assert [(r["sbNumber"], r["status"], r["relatedAdNumber"]) for r in rows] == [
        ("TF9-72-0019", "TERMINATED", "AD 2023-08-11")
    ]


def test_ad_lookup_excludes_bulletins_without_an_ad(client: TestClient) -> None:
    resp = _lookup(client, "AD")
    assert resp.status_code == 200
    numbers = _numbers(resp)
    assert numbers == ["TF7X-75-0003", "TF9-72-0019", "TF9-72-0031", "TF9-73-0044"]
    assert "TF9-72-0027" not in numbers
    assert "TF9-79-0012" not in numbers


def test_ad_lookup_unmatched_search_returns_empty_list(client: TestClient) -> None:
    resp = _lookup(client, "1999-01-01")
    assert resp.status_code == 200
    assert resp.json() == []


def test_ad_lookup_treats_like_wildcards_literally(client: TestClient) -> None:
    for q in ["%", "_"]:
        resp = _lookup(client, q)
        assert resp.status_code == 200
        assert resp.json() == []


def test_ad_lookup_blank_query_is_rejected(client: TestClient) -> None:
    for q in ["", "   "]:
        resp = _lookup(client, q)
        assert resp.status_code == 422
        assert resp.json()["detail"] == {"field": "q", "message": "AD number is required"}


def test_ad_lookup_missing_query_is_rejected(client: TestClient) -> None:
    resp = client.get("/api/v1/ad-lookup")
    assert resp.status_code == 422
    assert [e["loc"] for e in resp.json()["detail"]] == [["query", "q"]]


def test_ad_lookup_does_not_change_shop_visits(client: TestClient) -> None:
    before = client.get("/api/v1/shop-visits").json()
    _lookup(client, "2025-14-07")
    assert client.get("/api/v1/shop-visits").json() == before
