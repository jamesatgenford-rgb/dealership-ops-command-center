from fastapi.testclient import TestClient
from api.server import app

client = TestClient(app)

def test_desking_endpoint_matches_core_engine():
    resp = client.post(
        "/api/v1/desking/calculate",
        json={"vehicle_price": 50000, "down_payment": 5000, "apr": 6.0, "term_months": 60, "tax_rate": 0.06, "doc_fee": 500},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["amount_financed"] == 48200.0
    assert data["monthly_payment"] == 931.84

def test_curated_inventory_endpoint_returns_valid_schema():
    resp = client.get("/api/v1/inventory/curated")
    assert resp.status_code == 200
    data = resp.json()
    assert "count" in data and "vehicles" in data
    assert data["count"] == len(data["vehicles"])
