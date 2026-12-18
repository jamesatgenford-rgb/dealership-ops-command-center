from typing import List, Dict, Any

PINNED_BRONCO_VDP_ID = "1d6f1d6aac18452f2e4fe11e8c200a2f"

def filter_curated_new_inventory(vehicles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Enforce curated new-vehicle showroom rules:
    - New condition only (zero Used vehicles)
    - Exclude Bronco Sport and F-550 / commercial chassis
    - Cap F-250 (max 1), F-350 (max 1), Shelby (max 1), Raptor (max 1)
    - Pin the 2026 Ford Bronco VDP (1d6f1d6aac18452f2e4fe11e8c200a2f) first when present
    """
    pinned = []
    curated = []
    counts = {"f250": 0, "f350": 0, "shelby": 0, "raptor": 0}

    for v in vehicles:
        cond = str(v.get("condition", "")).strip().lower()
        if cond and cond != "new":
            continue

        blob = " ".join(
            str(v.get(k, "")) for k in ("year", "make", "model", "trim", "badge", "title", "url")
        ).lower()

        if PINNED_BRONCO_VDP_ID in blob:
            pinned.append(v)
            continue

        if "bronco sport" in blob:
            continue
        if any(term in blob for term in ("f-550", "f550", "f-650", "f650", "chassis", "cutaway", "transit cc")):
            continue

        if "shelby" in blob:
            if counts["shelby"] >= 1:
                continue
            counts["shelby"] += 1
        elif "raptor" in blob:
            if counts["raptor"] >= 1:
                continue
            counts["raptor"] += 1
        elif "f-250" in blob or "f250" in blob:
            if counts["f250"] >= 1:
                continue
            counts["f250"] += 1
        elif "f-350" in blob or "f350" in blob:
            if counts["f350"] >= 1:
                continue
            counts["f350"] += 1

        curated.append(v)

    return pinned + curated
