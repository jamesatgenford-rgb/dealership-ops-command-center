import os
import sqlite3
import tempfile
import pytest
from fastapi.testclient import TestClient

from api.server import app as fastapi_app
from core.repository import LeadRepository
from core.telemetry import track_execution
import deal_miner

client = TestClient(fastapi_app)

def _init_temp_crm_db() -> str:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, phone TEXT, email TEXT, vehicle TEXT,
            source TEXT, score INTEGER, priority TEXT, status TEXT,
            next_action TEXT, notes TEXT, gross REAL,
            created_at TEXT, owner_user TEXT
        )
        """
    )
    conn.commit()
    conn.close()
    return path

def test_book_valuation_hierarchy():
    sd_val = deal_miner._est_book("2022 Ford F-250 Super Duty Lariat", ask=42000, miles=45000)
    f150_val = deal_miner._est_book("2022 Ford F-150 XLT", ask=32000, miles=45000)
    sedan_val = deal_miner._est_book("2022 Honda Civic LX", ask=18000, miles=45000)
    assert sd_val > f150_val > sedan_val
    assert sedan_val >= 5500

def test_graphql_recursive_node_extractor():
    mock_gql_payload = {
        "data": {
            "marketplace_search": {
                "feed_units": {
                    "edges": [
                        {
                            "node": {
                                "listing": {
                                    "id": "9988776655",
                                    "marketplace_listing_title": "2021 Ford F-150 Lariat 4x4",
                                    "listing_price": {"amount": "34500.00"},
                                    "is_dealership": False,
                                }
                            }
                        }
                    ]
                }
            }
        }
    }
    extracted = []
    deal_miner._walk_gql_nodes(mock_gql_payload, extracted)
    assert len(extracted) == 1
    assert extracted[0]["id"] == "9988776655"

def test_lead_repository_crud_and_blacklist():
    db_path = _init_temp_crm_db()
    try:
        repo = LeadRepository(db_path)
        sample_url = "https://facebook.com"
        assert repo.lead_url_exists(sample_url, "bryce") is False

        repo.insert_mined_lead(
            owner_user="bryce",
            name="Private Seller (FB)",
            vehicle="2020 Ford Mustang GT",
            source="FB Private",
            score=91,
            priority="Hot",
            next_action="Message ASAP",
            notes=f"Spread $3,200 | URL: {sample_url}",
            gross=3200.0,
        )
        assert repo.lead_url_exists(sample_url, "bryce") is True
        active = repo.fetch_active_leads("bryce")
        assert len(active) == 1
        repo.blacklist_and_delete_lead(active[0]["id"], sample_url)
        assert sample_url in repo.get_blacklisted_urls()
        assert len(repo.fetch_active_leads("bryce")) == 0
    finally:
        if os.path.exists(db_path):
            os.remove(db_path)

def test_telemetry_decorator_execution():
    @track_execution("test_suite", "sample_op")
    def multiply(a: int, b: int) -> int:
        return a * b
    assert multiply(6, 7) == 42

def test_fastapi_health_and_desking_endpoint():
    res_health = client.get("/api/v1/health")
    assert res_health.status_code == 200
    assert "status" in res_health.json()

    res_desk = client.post(
        "/api/v1/desking/calculate",
        json={"vehicle_price": 35000, "down_payment": 5000, "apr": 6.99, "term_months": 72, "tax_rate": 0.06, "doc_fee": 499},
    )
    assert res_desk.status_code == 200
    body = res_desk.json()
    assert body["amount_financed"] == 32299.0
    assert 545.0 < body["monthly_payment"] < 555.0

def test_fastapi_valuation_endpoint():
    res = client.post(
        "/api/v1/valuation/estimate",
        json={"title": "2022 Ford F-250 Super Duty Lariat", "ask_price": 33000, "miles": 42000},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["recommended_priority"] == "Hot"
    assert data["spread"] > 2200
