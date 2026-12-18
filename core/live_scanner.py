import json
import sqlite3
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Tuple

_SCAN_LOCK = threading.Lock()
_SCAN_THREAD_STARTED = False
_SCAN_STATE: Dict[str, Any] = {
    "running": False,
    "last_scan": "Never",
    "vehicle_count": 0,
    "is_live": False,
}

def _ensure_cache_table(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS live_lot_cache ("
        "id INTEGER PRIMARY KEY CHECK (id = 1), "
        "scanned_at TEXT, is_live INTEGER, payload_json TEXT)"
    )
    conn.commit()
    conn.close()

def run_single_lot_scan(db_path: str, fallback_fetcher=None) -> Tuple[List[Dict[str, Any]], bool]:
    with _SCAN_LOCK:
        _SCAN_STATE["running"] = True
        try:
            from live_inv import get_live_lot
            items = get_live_lot() or []
            is_live = len(items) > 0
            if not items and fallback_fetcher is not None:
                items, is_live = fallback_fetcher()
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            _ensure_cache_table(db_path)
            conn = sqlite3.connect(db_path)
            conn.execute(
                "INSERT OR REPLACE INTO live_lot_cache (id, scanned_at, is_live, payload_json) VALUES (1, ?, ?, ?)",
                (now_str, 1 if is_live else 0, json.dumps(items)),
            )
            conn.commit()
            conn.close()
            _SCAN_STATE["last_scan"] = now_str
            _SCAN_STATE["vehicle_count"] = len(items)
            _SCAN_STATE["is_live"] = is_live
            return items, is_live
        finally:
            _SCAN_STATE["running"] = False

def start_fulltime_lot_scanner(db_path: str, fallback_fetcher=None, interval_seconds: int = 900) -> None:
    global _SCAN_THREAD_STARTED
    if _SCAN_THREAD_STARTED:
        return
    _SCAN_THREAD_STARTED = True

    def _loop() -> None:
        while True:
            try:
                run_single_lot_scan(db_path, fallback_fetcher=fallback_fetcher)
            except Exception:
                pass
            time.sleep(interval_seconds)

    t = threading.Thread(target=_loop, name="GenFordFullTimeLotScanner", daemon=True)
    t.start()

def get_cached_or_live_lot(db_path: str, fallback_fetcher=None) -> Tuple[List[Dict[str, Any]], bool, Dict[str, Any]]:
    _ensure_cache_table(db_path)
    conn = sqlite3.connect(db_path)
    row = conn.execute("SELECT scanned_at, is_live, payload_json FROM live_lot_cache WHERE id = 1").fetchone()
    conn.close()
    if row and row[2]:
        try:
            items = json.loads(row[2])
            if items:
                _SCAN_STATE["last_scan"] = row[0] or _SCAN_STATE["last_scan"]
                _SCAN_STATE["is_live"] = bool(row[1])
                _SCAN_STATE["vehicle_count"] = len(items)
                return items, bool(row[1]), dict(_SCAN_STATE)
        except Exception:
            pass
    items, is_live = run_single_lot_scan(db_path, fallback_fetcher=fallback_fetcher)
    return items, is_live, dict(_SCAN_STATE)

def filter_inventory(
    vehicles: List[Dict[str, Any]],
    stock_or_vin: str = "",
    category: str = "All",
    make: str = "All",
    model: str = "All",
    year: str = "All",
    max_miles: int = 250000,
    max_price: int = 200000,
) -> List[Dict[str, Any]]:
    q_stk = stock_or_vin.strip().lstrip("#").lower()
    out = []
    for v in vehicles:
        v_cat = str(v.get("badge") or v.get("condition") or "").lower()
        v_cond = str(v.get("condition") or "").lower()
        if category != "All" and category.lower() not in (v_cat, v_cond):
            continue
        if make != "All" and str(v.get("make") or "").strip().lower() != make.lower():
            continue
        if model != "All" and str(v.get("model") or "").strip().lower() != model.lower():
            continue
        if year != "All" and str(v.get("year") or "").strip() != str(year):
            continue
        miles = int(v.get("miles") or 0)
        if max_miles > 0 and miles > max_miles:
            continue
        price = int(v.get("price") or 0)
        if price > 0 and max_price > 0 and price > max_price:
            continue
        if q_stk:
            stk = str(v.get("stock") or "").strip().lstrip("#").lower()
            vin = str(v.get("vin") or "").strip().lower()
            url = str(v.get("url") or "").strip().lower()
            if q_stk not in stk and q_stk not in vin and q_stk not in url:
                continue
        out.append(v)
    return out
