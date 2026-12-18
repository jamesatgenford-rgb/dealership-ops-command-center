from core.inventory_rules import filter_curated_new_inventory, PINNED_BRONCO_VDP_ID

def test_excludes_used_bronco_sport_and_commercial():
    sample = [
        {"condition": "Used", "model": "F-150", "trim": "XLT"},
        {"condition": "New", "model": "Bronco Sport", "trim": "Big Bend"},
        {"condition": "New", "model": "F-550", "trim": "Chassis Cab"},
        {"condition": "New", "model": "F-150", "trim": "Lariat"},
    ]
    out = filter_curated_new_inventory(sample)
    assert len(out) == 1
    assert out[0]["model"] == "F-150"

def test_caps_super_duty_shelby_raptor_and_pins_bronco():
    sample = [
        {"condition": "New", "model": "F-250", "trim": "XLT"},
        {"condition": "New", "model": "F-250", "trim": "Lariat"},
        {"condition": "New", "model": "F-350", "trim": "King Ranch"},
        {"condition": "New", "model": "F-350", "trim": "Platinum"},
        {"condition": "New", "model": "F-150", "trim": "Shelby"},
        {"condition": "New", "model": "Mustang", "trim": "Shelby GT500"},
        {"condition": "New", "model": "F-150", "trim": "Raptor"},
        {"condition": "New", "model": "Bronco", "trim": "Raptor"},
        {"condition": "New", "model": "Bronco", "url": f"https://generationsford.com{PINNED_BRONCO_VDP_ID}.htm"},
    ]
    out = filter_curated_new_inventory(sample)
    assert PINNED_BRONCO_VDP_ID in out[0]["url"]
    assert len(out) == 5
