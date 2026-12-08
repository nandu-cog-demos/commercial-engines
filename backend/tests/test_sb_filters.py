def _numbers(resp):
    return [s["sbNumber"] for s in resp.json()]


def test_filter_mandatory_active_returns_three_bulletins_without_terminated(client):
    resp = client.get("/api/v1/service-bulletins?category=MANDATORY&status=ACTIVE")
    assert resp.status_code == 200
    assert _numbers(resp) == ["TF7X-75-0003", "TF9-72-0031", "TF9-73-0044"]
    assert all(s["category"] == "MANDATORY" and s["status"] == "ACTIVE" for s in resp.json())


def test_filter_category_and_status_combine_with_family(client):
    resp = client.get("/api/v1/service-bulletins?category=MANDATORY&status=ACTIVE&family=TF-9")
    assert resp.status_code == 200
    assert _numbers(resp) == ["TF9-72-0031", "TF9-73-0044"]


def test_filter_status_terminated_returns_only_tf9_72_0019(client):
    resp = client.get("/api/v1/service-bulletins?status=TERMINATED")
    assert resp.status_code == 200
    assert _numbers(resp) == ["TF9-72-0019"]
    assert resp.json()[0]["category"] == "MANDATORY"


def test_filter_category_recommended_returns_only_tf9_79_0012(client):
    resp = client.get("/api/v1/service-bulletins?category=RECOMMENDED")
    assert resp.status_code == 200
    assert _numbers(resp) == ["TF9-79-0012"]


def test_filter_optional_terminated_returns_empty_list(client):
    resp = client.get("/api/v1/service-bulletins?category=OPTIONAL&status=TERMINATED")
    assert resp.status_code == 200
    assert resp.json() == []


def test_filter_rejects_unknown_category_with_422(client):
    resp = client.get("/api/v1/service-bulletins?category=CRITICAL")
    assert resp.status_code == 422
    detail = resp.json()["detail"]
    assert isinstance(detail, list)
    assert detail[0]["loc"] == ["query", "category"]


def test_filter_rejects_unknown_status_with_422(client):
    resp = client.get("/api/v1/service-bulletins?status=closed")
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["loc"] == ["query", "status"]


def test_no_filters_returns_all_six_bulletins_in_sb_number_order(client):
    resp = client.get("/api/v1/service-bulletins")
    assert resp.status_code == 200
    assert _numbers(resp) == [
        "TF7X-75-0003", "TF9-72-0019", "TF9-72-0027", "TF9-72-0031", "TF9-73-0044", "TF9-79-0012",
    ]
    assert set(resp.json()[0]) == {
        "id", "sbNumber", "title", "family", "category", "status", "applicabilityRanges",
        "complianceDeadlineCycles", "relatedAdNumber", "issuedOn", "summary",
    }


def test_family_filter_alone_still_returns_five_tf9_bulletins(client):
    resp = client.get("/api/v1/service-bulletins?family=TF-9")
    assert resp.status_code == 200
    assert len(resp.json()) == 5
    assert all(s["family"] == "TF-9" for s in resp.json())


def test_service_bulletin_detail_is_unchanged(client):
    sb = next(s for s in client.get("/api/v1/service-bulletins").json()
              if s["sbNumber"] == "TF9-72-0019")
    resp = client.get(f"/api/v1/service-bulletins/{sb['id']}")
    assert resp.status_code == 200
    assert resp.json() == sb
