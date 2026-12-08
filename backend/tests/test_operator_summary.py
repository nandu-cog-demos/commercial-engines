from sqlalchemy import delete, select

from app import db as db_module
from app.models import Engine, SbCompliance, ShopVisit

SUMMARY_URL = "/api/v1/fleet/operator-summary"


def _summary(client):
    res = client.get(SUMMARY_URL)
    assert res.status_code == 200
    return res.json()


def _by_code(body):
    return {op["code"]: op for op in body["operators"]}


def test_operator_summary_lists_three_seeded_operators_with_two_engines_each(client):
    body = _summary(client)
    assert [(op["code"], op["name"], op["engineCount"]) for op in body["operators"]] == [
        ("CCG", "Cascadia Cargo", 2),
        ("CE", "Commercial Engines", 2),
        ("NWA", "Northwind Air", 2),
    ]


def test_operator_summary_family_breakdown_matches_seed(client):
    ops = _by_code(_summary(client))
    assert ops["NWA"]["families"] == [{"family": "TF-9", "count": 2}]
    assert ops["CCG"]["families"] == [{"family": "TF-9", "count": 2}]
    assert ops["CE"]["families"] == [{"family": "TF-7X", "count": 2}]


def test_operator_summary_fleet_total_is_six(client):
    body = _summary(client)
    assert body["fleetTotal"] == 6
    assert body["fleetTotal"] == sum(op["engineCount"] for op in body["operators"])


def test_operator_summary_reflects_current_engine_rows(client):
    with db_module.SessionLocal() as s:
        s.add(Engine(serial="TF7X-000350", family="TF-7X", operator_code="NWA",
                     operator_name="Northwind Air", csn=100, tsn=200, position="SPARE"))
        spare = s.scalar(select(Engine).where(Engine.serial == "TF9-002000"))
        s.execute(delete(SbCompliance).where(SbCompliance.engine_id == spare.id))
        s.delete(spare)
        s.commit()

    body = _summary(client)
    ops = _by_code(body)
    assert body["fleetTotal"] == 6
    assert ops["NWA"]["engineCount"] == 3
    assert ops["NWA"]["families"] == [
        {"family": "TF-7X", "count": 1},
        {"family": "TF-9", "count": 2},
    ]
    assert ops["CCG"]["engineCount"] == 1
    assert ops["CCG"]["families"] == [{"family": "TF-9", "count": 1}]


def test_operator_summary_empty_fleet_returns_zero(client):
    with db_module.SessionLocal() as s:
        s.execute(delete(SbCompliance))
        s.execute(delete(ShopVisit))
        s.execute(delete(Engine))
        s.commit()

    assert _summary(client) == {"operators": [], "fleetTotal": 0}


def test_engines_list_unchanged_by_operator_summary(client):
    _summary(client)
    engines = client.get("/api/v1/engines").json()
    assert [e["serial"] for e in engines] == [
        "TF7X-000100", "TF7X-000310", "TF9-000812", "TF9-001234", "TF9-001750", "TF9-002000",
    ]
