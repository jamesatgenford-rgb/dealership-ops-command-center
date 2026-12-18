from core.live_scanner import filter_inventory

def test_inventory_stock_make_model_year_miles_search():
    sample = [
        {"year": "2026", "make": "Ford", "model": "F-150", "trim": "ROUSH", "stock": "GF2601", "vin": "1FTFW5L59TFA00142", "miles": 12, "price": 84900, "badge": "ROUSH", "condition": "New", "url": "https://generationsford.com"},
        {"year": "2021", "make": "Jeep", "model": "Cherokee", "trim": "Limited", "stock": "P4945A", "vin": "1C4PJMLB0LD554751", "miles": 39629, "price": 21900, "badge": "Used", "condition": "Used", "url": "https://generationsford.com"},
    ]
    assert len(filter_inventory(sample, stock_or_vin="#p4945a")) == 1
    assert len(filter_inventory(sample, stock_or_vin="D554751")) == 1
    assert len(filter_inventory(sample, make="Ford", model="F-150", year="2026", max_miles=100)) == 1
    assert len(filter_inventory(sample, max_miles=10000)) == 1
