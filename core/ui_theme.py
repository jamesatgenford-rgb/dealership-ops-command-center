import base64
import json
import os
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_PATH = os.path.join(BASE_DIR, "core", "ford_assets.json")

@st.cache_data
def _load_b64_wallpaper(rel_path: str) -> str:
    full = os.path.join(BASE_DIR, rel_path)
    if not os.path.exists(full):
        return ""
    with open(full, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")

TRIM_CONFIG = {
    "Profile": ("FORD PLATINUM LUXURY EDITION", "Satin Chrome & Obsidian Slate Executive Command", "#e2e8f0", "#475569", "radial-gradient(circle at 20% 0%, #263348 0%, #0a0e17 65%)", "rgba(22, 30, 46, 0.78)", "platinum"),
    "Daily": ("F-150 TREMOR OFF-ROAD EDITION", "Active Orange & Matte Trail Charcoal Tactical Ops", "#fb923c", "#ea580c", "radial-gradient(circle at 25% 0%, #4a1808 0%, #120b08 65%)", "rgba(36, 17, 10, 0.78)", "tremor"),
    "Inventory": ("F-250 SUPER DUTY LIMITED", "Highland Chrome & Deep Cobalt Heavy-Duty Showroom", "#60a5fa", "#1d4ed8", "radial-gradient(circle at 25% 0%, #172a66 0%, #080d1c 65%)", "rgba(14, 24, 54, 0.80)", "super_duty"),
    "Posts": ("ROUSH STAGE 3 PERFORMANCE", "Signature Jack Roush Crimson & Carbon Fiber Broadcast", "#f87171", "#b91c1c", "radial-gradient(circle at 80% 0%, #590818 0%, #14070a 65%)", "rgba(42, 11, 16, 0.80)", "roush"),
    "Email/Text": ("FORD EXPLORER ST-LINE SPORT", "Stealth Magnetic Gray & Track-Red Contrast Stitching", "#fb7185", "#e11d48", "radial-gradient(circle at 50% 0%, #3b1224 0%, #110b0e 65%)", "rgba(34, 15, 24, 0.80)", "st_line"),
    "Lenny": ("MUSTANG DARK HORSE // BLUE EMBER", "Iridescent Teal, Midnight Indigo & Sinister Chrome AI", "#22d3ee", "#4338ca", "radial-gradient(circle at 70% 0%, #162b56 0%, #231647 48%, #070812 100%)", "rgba(18, 23, 52, 0.80)", "dark_horse"),
    "Objections/Playbook": ("SHELBY GT500 COBRA EDITION", "Guardsman Racing Blue & Wimbledon White Stripes", "#38bdf8", "#0047ab", "radial-gradient(circle at 20% 0%, #003a94 0%, #071022 65%)", "rgba(9, 25, 56, 0.80)", "shelby"),
    "Desking": ("KING RANCH SADDLE EDITION", "Mesa Antique Leather Bronze & Heritage Gold Finance", "#f59e0b", "#92400e", "radial-gradient(circle at 30% 0%, #47230a 0%, #140c06 65%)", "rgba(40, 22, 10, 0.80)", "king_ranch"),
    "CRM": ("BRONCO RAPTOR BAJA EDITION", "Code Orange & Desert Sand Off-Road Pipeline", "#fbbf24", "#d97706", "radial-gradient(circle at 75% 0%, #4a2d07 0%, #141009 65%)", "rgba(38, 26, 12, 0.80)", "bronco"),
    "Chat": ("F-150 LIGHTNING PLATINUM", "Glacier Electric Cyan & High-Voltage Cobalt Comms", "#38bdf8", "#0284c7", "radial-gradient(circle at 20% 0%, #083858 0%, #07111d 65%)", "rgba(10, 32, 52, 0.80)", "lightning"),
    "Salesboard": ("MUSTANG MACH 1 TRACK PACK", "Fighter Jet Gray & Heritage Orange Leaderboard", "#f97316", "#c2410c", "radial-gradient(circle at 75% 0%, #421d09 0%, #0f1115 65%)", "rgba(32, 22, 16, 0.80)", "mach1"),
    "Deal Miner": ("FORD GT HERITAGE EDITION", "Gulf Racing Blue & Marigold Orange Acquisition Engine", "#38bdf8", "#ea580c", "radial-gradient(circle at 50% 0%, #0e547d 0%, #24160e 58%, #090a0f 100%)", "rgba(16, 28, 44, 0.80)", "ford_gt"),
}

def apply_ford_brand_theme(active_nav: str = "") -> None:
    """Render bespoke Ford flagship trim styling + local base64 vehicle photo watermark."""
    chosen = TRIM_CONFIG["Inventory"]
    for key, cfg in TRIM_CONFIG.items():
        if key.lower() in str(active_nav).lower():
            chosen = cfg
            break

    trim_title, trim_sub, accent, primary, bg_grad, card_bg, asset_key = chosen
    try:
        with open(ASSETS_PATH, "r", encoding="utf-8") as f:
            assets = json.load(f)
    except Exception:
        assets = {}

    rel_img = assets.get(asset_key) or next(iter(assets.values()), "")
    b64_img = _load_b64_wallpaper(rel_img) if rel_img else ""

    bg_layer = ""
    if b64_img:
        bg_layer = f"""
.ford-real-car-bg {{
    position: fixed;
    right: 0;
    bottom: 0;
    width: min(76vw, 1080px);
    height: min(68vh, 620px);
    background-image:
        linear-gradient(to right, rgba(8, 12, 20, 0.96) 0%, rgba(8, 12, 20, 0.35) 42%, rgba(8, 12, 20, 0.08) 100%),
        linear-gradient(to bottom, rgba(8, 12, 20, 0.94) 0%, rgba(8, 12, 20, 0.15) 45%, rgba(8, 12, 20, 0.45) 100%),
        url("data:image/jpeg;base64,{b64_img}");
    background-size: cover;
    background-position: center right;
    background-repeat: no-repeat;
    opacity: 0.55;
    pointer-events: none;
    z-index: 0;
}}
"""

    st.markdown(
        f"""
<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
    background: {bg_grad} !important;
    color: #f1f5f9 !important;
}}
{bg_layer}
[data-testid="stMainBlockContainer"] {{
    position: relative;
    z-index: 2;
}}
[data-testid="stHeader"] {{
    background: rgba(8, 12, 20, 0.78) !important;
    backdrop-filter: blur(12px);
}}
div[role="radiogroup"] {{
    background: rgba(10, 15, 28, 0.92) !important;
    padding: 8px 10px !important;
    border-radius: 14px !important;
    border: 1px solid {accent}55 !important;
    gap: 6px !important;
}}
div[role="radiogroup"] label {{
    background: rgba(18, 26, 44, 0.9) !important;
    border: 1px solid rgba(148, 163, 184, 0.25) !important;
    border-radius: 9px !important;
    padding: 5px 12px !important;
    color: #f1f5f9 !important;
}}
div[role="radiogroup"] label:has(input:checked) {{
    background: linear-gradient(135deg, {primary}, {accent}) !important;
    border-color: {accent} !important;
    box-shadow: 0 0 14px {accent}77 !important;
}}
div[role="radiogroup"] label p {{
    color: #ffffff !important;
    font-weight: 700 !important;
}}
div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: {card_bg} !important;
    backdrop-filter: blur(8px);
    border: 1px solid {accent}66 !important;
    border-top: 3px solid {accent} !important;
    border-radius: 14px !important;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.48) !important;
}}
div[data-testid="stMetric"] {{
    background: {card_bg} !important;
    backdrop-filter: blur(8px);
    border: 1px solid {accent}44 !important;
    border-left: 4px solid {accent} !important;
    padding: 12px 16px !important;
    border-radius: 10px !important;
}}
div[data-testid="stMetricValue"] {{
    color: {accent} !important;
    font-weight: 800 !important;
}}
div.stButton > button, div.stLinkButton > a {{
    background: linear-gradient(135deg, {primary}, {accent}) !important;
    color: #ffffff !important;
    border: 1px solid {accent} !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
}}
.ford-trim-strip {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: linear-gradient(90deg, {primary}77 0%, rgba(10,14,24,0.90) 70%);
    border: 1px solid {accent}77;
    border-left: 5px solid {accent};
    border-radius: 10px;
    padding: 8px 16px;
    margin: 6px 0 14px 0;
}}
.ford-trim-badge {{
    font-size: 0.78rem;
    font-weight: 800;
    letter-spacing: 1.6px;
    color: {accent};
}}
.ford-trim-desc {{
    font-size: 0.78rem;
    color: #cbd5e1;
}}
</style>
<div class="ford-real-car-bg"></div>
<div class="ford-trim-strip">
<span class="ford-trim-badge">&#9733; {trim_title}</span>
<span class="ford-trim-desc">{trim_sub}</span>
</div>
""",
        unsafe_allow_html=True,
    )
