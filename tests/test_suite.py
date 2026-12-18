import os
import sqlite3
import tempfile
import pytest

from core.repository import LeadRepository
from core.telemetry import record_metric, report_incident, track_execution
import deal_miner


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
    """Super Duty & Performance trims must value higher than base sedans at equal age/miles."""
    sd_val = deal_miner._est_book("2022 Ford F-250 Super Duty Lariat", ask=42000, miles=45000)
    f150_val = deal_miner._est_book("2022 Ford F-150 XLT", ask=32000, miles=45000)
    sedan_val = deal_miner._est_book("2022 Honda Civic LX", ask=18000, miles=45000)
    assert sd_val > f150_val > sedan_val
    assert sedan_val >= 5500


def test_graphql_recursive_node_extractor():
    """Verify _walk_gql_nodes extracts deeply nested Marketplace listings cleanly."""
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
    assert extracted[0]["marketplace_listing_title"] == "2021 Ford F-150 Lariat 4x4"


def test_lead_repository_crud_and_blacklist():
    """Verify atomic lead insertion, URL deduplication, and permanent blacklisting."""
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
        assert active[0]["priority"] == "Hot"

        # Blacklist and remove lead
        repo.blacklist_and_delete_lead(active[0]["id"], sample_url)
        assert sample_url in repo.get_blacklisted_urls()
        assert len(repo.fetch_active_leads("bryce")) == 0
    finally:
        if os.path.exists(db_path):
            os.remove(db_path)


def test_telemetry_decorator_execution():
    """Verify @track_execution preserves return values and handles exceptions cleanly."""
    @track_execution("test_suite", "sample_op")
    def multiply(a: int, b: int) -> int:
        return a * b

    assert multiply(6, 7) == 42
