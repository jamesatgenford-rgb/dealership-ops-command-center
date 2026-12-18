import json
import os
import re
from urllib.parse import urlunsplit
import streamlit as st

DEAL_MINER_VDP_ID = "1d6f1d6aac18452f2e4fe11e8c200a2f"

TAB_THEMES = {
    "deal miner": {
        "trim": "2026 Ford Bronco",
        "vdp_id": DEAL_MINER_VDP_ID,
        "kw": [DEAL_MINER_VDP_ID, "2026-ford-bronco", "bronco"],
        "ex": ["bronco sport", "sport", "used", "pre-owned", "certified"],
        "accent": "#A855F7",
        "tint": "rgba(20, 9, 34, 0.72)",
    },
    "salesboard": {
        "trim": "Shelby Super Snake",
        "kw": ["shelby", "super snake", "gt500", "gt350"],
        "ex": ["sport", "used", "pre-owned", "certified"],
        "accent": "#F43F5E",
        "tint": "rgba(32, 7, 16, 0.72)",
    },
    "posts": {
        "trim": "Bronco Raptor",
        "kw": ["bronco raptor", "raptor"],
        "ex": ["bronco sport", "sport", "used", "pre-owned", "certified"],
        "accent": "#F97316",
        "tint": "rgba(30, 14, 6, 0.72)",
    },
    "inventory": {
        "trim": "ROUSH Performance",
        "kw": ["roush"],
        "ex": ["sport", "used", "pre-owned", "certified"],
        "accent": "#EF4444",
        "tint": "rgba(30, 8, 12, 0.72)",
    },
    "profile": {
        "trim": "Mustang GT",
        "kw": ["mustang"],
        "ex": ["mach-e", "sport", "used", "pre-owned", "certified"],
        "accent": "#0055B8",
        "tint": "rgba(6, 16, 36, 0.72)",
    },
    "daily": {
        "trim": "F-150 Tremor",
        "kw": ["tremor", "f-150"],
        "ex": ["sport", "lightning", "used", "pre-owned", "certified"],
        "accent": "#F59E0B",
        "tint": "rgba(28, 19, 6, 0.72)",
    },
    "email": {
        "trim": "F-150 Lightning",
        "kw": ["lightning"],
        "ex": ["sport", "used", "pre-owned", "certified"],
        "accent": "#06B6D4",
        "tint": "rgba(6, 24, 32, 0.72)",
    },
    "lenny": {
        "trim": "Explorer ST",
        "kw": ["explorer st", "explorer"],
        "ex": ["sport", "used", "pre-owned", "certified"],
        "accent": "#3B82F6",
        "tint": "rgba(8, 18, 38, 0.72)",
    },
    "objections": {
        "trim": "Super Duty F-250 King Ranch",
        "kw": ["f-250", "king ranch"],
        "ex": ["sport", "used", "pre-owned", "certified"],
        "accent": "#B45309",
        "tint": "rgba(28, 15, 7, 0.72)",
    },
    "desking": {
        "trim": "Super Duty F-350 Limited",
        "kw": ["f-350", "limited", "platinum"],
        "ex": ["sport", "used", "pre-owned", "certified"],
        "accent": "#10B981",
        "tint": "rgba(6, 26, 20, 0.72)",
    },
    "crm": {
        "trim": "Ranger / Maverick",
        "kw": ["ranger", "maverick"],
        "ex": ["sport", "used", "pre-owned", "certified"],
        "accent": "#6366F1",
        "tint": "rgba(12, 12, 34, 0.72)",
    },
    "chat": {
        "trim": "Expedition / Mach-E",
        "kw": ["expedition", "mach-e", "maverick", "ranger"],
        "ex": ["sport", "used", "pre-owned", "certified"],
        "accent": "#0EA5E9",
        "tint": "rgba(7, 21, 34, 0.72)",
    },
}

def _norm(nav: str) -> str:
    c = re.sub(r"[^a-zA-Z0-9 ]+", " ", str(nav)).strip().lower()
    for k in TAB_THEMES:
        if k in c or c in k:
            return k
    return "profile"

def _safe_url(u: str) -> str:
    if "://" not in u:
        return u
    s, r = u.split("://", 1)
    h, pq = (r.split("/", 1) + [""])[:2]
    p, q = (pq.split("?", 1) + [""])[:2]
    return urlunsplit((s, h, p, q, ""))

def _get_img(it: dict) -> str | None:
    for v in it.values():
        if isinstance(v, str) and "://" in v and any(x in v.lower() for x in (".jpg", ".jpeg", ".png", ".webp", "image", "photo", "cdn", "media", "dealer")):
            return _safe_url(v)
        if isinstance(v, list) and v and isinstance(v[0], str) and "://" in v[0]:
            return _safe_url(v[0])
    return None

def _is_used(it: dict, blob: str) -> bool:
    cond = str(it.get("condition") or it.get("type") or it.get("status") or "").lower()
    if any(w in cond for w in ("used", "pre-owned", "preowned", "cpo", "certified")):
        return True
    if any(w in blob for w in ("/used-", "used ", "pre-owned", "preowned", "certified pre-owned")):
        return True
    return False

def _model_family(it: dict, blob: str) -> str:
    raw = str(it.get("model") or "").strip().lower()
    if "shelby" in blob:
        return "shelby"
    if "raptor" in blob:
        return "raptor"
    if "roush" in blob:
        return "roush"
    if "lightning" in blob:
        return "f-150-lightning"
    if raw:
        return raw
    for m in ("mustang", "f-150", "f-250", "f-350", "bronco", "explorer", "expedition", "ranger", "maverick", "mach-e", "edge", "escape"):
        if m in blob:
            return m
    return "other"

def _assign() -> dict[str, tuple[str | None, str | None]]:
    res: dict[str, tuple[str | None, str | None]] = {k: (None, None) for k in TAB_THEMES}
    if not os.path.exists("inv_cache.json"):
        return res
    try:
        data = json.load(open("inv_cache.json", encoding="utf-8"))
        items = data.get("items", []) if isinstance(data, dict) else data
        pool = []
        for i, it in enumerate(items):
            if not isinstance(it, dict):
                continue
            im = _get_img(it)
            if not im:
                continue
            uid = str(it.get("vin") or it.get("stock") or im or i)
            title = it.get("title") or f"{it.get('year', '')} {it.get('make', 'Ford')} {it.get('model', '')} {it.get('trim', '')}".strip()
            blob = f"{title} {json.dumps(it)}".lower()
            if "sport" in blob or _is_used(it, blob):
                continue
            fam = _model_family(it, blob)
            pool.append({"uid": uid, "img": im, "title": title, "blob": blob, "fam": fam})

        used_u, used_i, used_fam = set(), set(), set()

        # Pass 1: Lock exact VDP ID or trim keywords with distinct model families
        for tk, cfg in TAB_THEMES.items():
            for kw in cfg["kw"]:
                hit = next(
                    (
                        x for x in pool
                        if x["uid"] not in used_u
                        and x["img"] not in used_i
                        and x["fam"] not in used_fam
                        and not any(e in x["blob"] for e in cfg["ex"])
                        and kw in x["blob"]
                    ),
                    None,
                )
                if hit:
                    res[tk] = (hit["img"], hit["title"])
                    used_u.add(hit["uid"])
                    used_i.add(hit["img"])
                    used_fam.add(hit["fam"])
                    break

        # Pass 2: Fill remaining tabs with distinct unused model families
        for tk, cfg in TAB_THEMES.items():
            if res[tk][0]:
                continue
            hit = next(
                (
                    x for x in pool
                    if x["uid"] not in used_u
                    and x["img"] not in used_i
                    and x["fam"] not in used_fam
                    and not any(e in x["blob"] for e in cfg["ex"])
                ),
                None,
            )
            if hit:
                res[tk] = (hit["img"], hit["title"])
                used_u.add(hit["uid"])
                used_i.add(hit["img"])
                used_fam.add(hit["fam"])

        # Pass 3: Fallback to unique VINs if fewer than 12 distinct new model lines exist
        for tk, cfg in TAB_THEMES.items():
            if res[tk][0]:
                continue
            hit = next(
                (
                    x for x in pool
                    if x["uid"] not in used_u
                    and x["img"] not in used_i
                    and not any(e in x["blob"] for e in cfg["ex"])
                ),
                None,
            )
            if hit:
                res[tk] = (hit["img"], hit["title"])
                used_u.add(hit["uid"])
                used_i.add(hit["img"])
    except Exception:
        pass
    return res

def apply_ford_brand_theme(active_nav: str) -> None:
    nk = _norm(active_nav)
    cfg = TAB_THEMES[nk]
    photo, title = _assign().get(nk, (None, None))
    lbl = title if title else cfg["trim"].upper()
    bg = (
        f"linear-gradient(125deg, {cfg['tint']} 0%, rgba(10, 15, 28, 0.45) 100%), url('{photo}')"
        if photo
        else f"linear-gradient(135deg, {cfg['tint']}, #070B14)"
    )
    st.markdown(
        f"""
        <style>
        [data-testid="stAppViewContainer"], .stApp {{
            background-image: {bg} !important;
            background-size: cover !important;
            background-position: center !important;
            background-attachment: fixed !important;
        }}
        [data-testid="stMainBlockContainer"] {{
            background: rgba(11, 17, 32, 0.42) !important;
            backdrop-filter: blur(2px) !important;
            border-radius: 16px !important;
            padding: 20px 24px !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            margin-top: 12px !important;
        }}
        [data-testid="stMainBlockContainer"] h1,
        [data-testid="stMainBlockContainer"] h2,
        [data-testid="stMainBlockContainer"] h3,
        [data-testid="stMainBlockContainer"] h4,
        [data-testid="stMainBlockContainer"] p,
        [data-testid="stMainBlockContainer"] li,
        [data-testid="stMainBlockContainer"] label,
        [data-testid="stMainBlockContainer"] span,
        [data-testid="stMainBlockContainer"] div[data-testid="stMarkdownContainer"],
        [data-testid="stMetricValue"],
        [data-testid="stMetricLabel"] {{
            color: #FFFFFF !important;
            text-shadow: 0 1px 3px rgba(0, 0, 0, 0.85) !important;
        }}
        [data-testid="stMainBlockContainer"] input,
        [data-testid="stMainBlockContainer"] textarea,
        [data-testid="stMainBlockContainer"] [data-baseweb="select"] div,
        [data-testid="stMainBlockContainer"] [data-baseweb="select"] span {{
            color: #0F172A !important;
        }}
        [data-testid="stMainBlockContainer"] button {{
            background: rgba(15, 23, 42, 0.92) !important;
            color: #FFFFFF !important;
            border: 1px solid rgba(255, 255, 255, 0.35) !important;
        }}
        [data-testid="stMainBlockContainer"] button[kind="primary"] {{
            background: {cfg['accent']} !important;
            color: #FFFFFF !important;
            border: 1px solid #FFFFFF !important;
        }}
        [data-testid="stMainBlockContainer"] button p,
        [data-testid="stMainBlockContainer"] button span {{
            color: #FFFFFF !important;
        }}
        [data-testid="stExpander"] {{
            background: rgba(15, 23, 42, 0.92) !important;
            border: 1px solid rgba(255, 255, 255, 0.16) !important;
            border-radius: 10px !important;
        }}
        [data-baseweb="tab"] {{
            background: rgba(15, 23, 42, 0.92) !important;
            color: #FFFFFF !important;
            border-radius: 8px !important;
            padding: 6px 12px !important;
        }}
        [data-baseweb="tab"][aria-selected="true"] {{
            background: {cfg['accent']} !important;
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }}
        div[data-baseweb="button-group"] {{
            background: linear-gradient(90deg, rgba(6, 10, 20, 0.90) 0%, rgba(15, 23, 42, 0.85) 100%) !important;
            padding: 8px 14px !important;
            border-radius: 4px !important;
            border-top: 2px solid {cfg['accent']} !important;
            border-bottom: 1px solid rgba(255, 255, 255, 0.2) !important;
            box-shadow: 0 10px 28px rgba(0, 0, 0, 0.55) !important;
            gap: 4px !important;
            flex-wrap: wrap !important;
        }}
        div[data-baseweb="button-group"] button {{
            background: rgba(15, 23, 42, 0.95) !important;
            color: #E2E8F0 !important;
            border: none !important;
            border-bottom: 3px solid rgba(148, 163, 184, 0.3) !important;
            border-radius: 0px !important;
            clip-path: polygon(10px 0%, 100% 0%, calc(100% - 10px) 100%, 0% 100%) !important;
            padding: 8px 20px !important;
            transition: all 0.16s ease !important;
        }}
        div[data-baseweb="button-group"] button:hover {{
            background: rgba(30, 41, 59, 0.98) !important;
            border-bottom: 3px solid {cfg['accent']} !important;
            transform: translateY(-2px) !important;
        }}
        div[data-baseweb="button-group"] button[aria-checked="true"],
        div[data-baseweb="button-group"] button[aria-pressed="true"],
        div[data-baseweb="button-group"] button[data-testid="stBaseButton-segmented_controlActive"] {{
            background: linear-gradient(180deg, {cfg['accent']}55 0%, rgba(11, 17, 32, 0.98) 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-bottom: 3px solid {cfg['accent']} !important;
            border-radius: 0px !important;
            clip-path: polygon(10px 0%, 100% 0%, calc(100% - 10px) 100%, 0% 100%) !important;
            padding: 8px 20px !important;
        }}
        div[data-baseweb="button-group"] button p,
        div[data-baseweb="button-group"] button span {{
            font-family: Consolas, 'Courier New', monospace !important;
            text-transform: uppercase !important;
            letter-spacing: 0.7px !important;
            font-weight: 800 !important;
        }}
        div[data-testid="stMetric"] {{
            border-left: 4px solid {cfg['accent']} !important;
            background: rgba(11, 17, 32, 0.84) !important;
        }}
        .ford-pill {{
            display: inline-block;
            font-family: Consolas, monospace;
            font-size: 0.75rem;
            color: #FFF;
            background: {cfg['accent']}44;
            border: 1px solid {cfg['accent']};
            padding: 3px 10px;
            border-radius: 999px;
            margin-bottom: 8px;
        }}
        </style>
        <div class="ford-pill">GENFORD OPS // {lbl.upper()}</div>
        """,
        unsafe_allow_html=True,
    )
