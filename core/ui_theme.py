import streamlit as st

TRIM_CONFIG = {
    "Profile": (
        "FORD PLATINUM LUXURY EDITION",
        "Satin Chrome & Obsidian Slate Executive Command",
        "#e2e8f0", "#475569",
        "radial-gradient(circle at 20% 0%, #263348 0%, #0a0e17 62%)",
        "rgba(30, 41, 59, 0.88)", "none"
    ),
    "Daily": (
        "F-150 TREMOR OFF-ROAD EDITION",
        "Active Orange & Matte Trail Charcoal Tactical Ops",
        "#fb923c", "#ea580c",
        "radial-gradient(circle at 25% 0%, #4a1808 0%, #120b08 62%)",
        "rgba(42, 20, 11, 0.88)", "none"
    ),
    "Inventory": (
        "F-250 SUPER DUTY LIMITED",
        "Highland Chrome & Deep Cobalt Heavy-Duty Showroom",
        "#60a5fa", "#1d4ed8",
        "radial-gradient(circle at 25% 0%, #172a66 0%, #080d1c 62%)",
        "rgba(15, 28, 62, 0.90)", "none"
    ),
    "Posts": (
        "ROUSH STAGE 3 PERFORMANCE",
        "Signature Jack Roush Crimson & Carbon Fiber Broadcast",
        "#f87171", "#b91c1c",
        "radial-gradient(circle at 80% 0%, #590818 0%, #14070a 62%)",
        "rgba(48, 12, 18, 0.90)", "none"
    ),
    "Email/Text": (
        "FORD ST-LINE SPORT EDITION",
        "Stealth Magnetic Gray & Track-Red Contrast Stitching",
        "#fb7185", "#e11d48",
        "radial-gradient(circle at 50% 0%, #3b1224 0%, #110b0e 62%)",
        "rgba(38, 17, 26, 0.90)", "none"
    ),
    "Lenny": (
        "MUSTANG DARK HORSE // BLUE EMBER",
        "Iridescent Teal, Midnight Indigo & Sinister Chrome AI",
        "#22d3ee", "#4338ca",
        "radial-gradient(circle at 70% 0%, #162b56 0%, #231647 48%, #070812 100%)",
        "rgba(20, 25, 58, 0.90)", "none"
    ),
    "Objections/Playbook": (
        "SHELBY GT500 COBRA EDITION",
        "Guardsman Racing Blue & Wimbledon White Stripes",
        "#38bdf8", "#0047ab",
        "radial-gradient(circle at 20% 0%, #003a94 0%, #071022 62%)",
        "rgba(9, 27, 60, 0.90)",
        "repeating-linear-gradient(90deg, rgba(255,255,255,0.03) 0px, rgba(255,255,255,0.03) 16px, transparent 16px, transparent 32px)"
    ),
    "Desking": (
        "KING RANCH SADDLE EDITION",
        "Mesa Antique Leather Bronze & Heritage Gold Finance",
        "#f59e0b", "#92400e",
        "radial-gradient(circle at 30% 0%, #47230a 0%, #140c06 62%)",
        "rgba(44, 24, 11, 0.90)", "none"
    ),
    "CRM": (
        "BRONCO RAPTOR BAJA EDITION",
        "Code Orange & Desert Sand Off-Road Pipeline",
        "#fbbf24", "#d97706",
        "radial-gradient(circle at 75% 0%, #4a2d07 0%, #141009 62%)",
        "rgba(42, 29, 13, 0.90)", "none"
    ),
    "Chat": (
        "F-150 LIGHTNING PLATINUM",
        "Glacier Electric Cyan & High-Voltage Cobalt Comms",
        "#38bdf8", "#0284c7",
        "radial-gradient(circle at 20% 0%, #083858 0%, #07111d 62%)",
        "rgba(11, 36, 58, 0.90)", "none"
    ),
    "Salesboard": (
        "MUSTANG MACH 1 TRACK PACK",
        "Fighter Jet Gray & Heritage Orange Leaderboard",
        "#f97316", "#c2410c",
        "radial-gradient(circle at 75% 0%, #421d09 0%, #0f1115 62%)",
        "rgba(36, 24, 17, 0.90)",
        "repeating-linear-gradient(90deg, rgba(249,115,22,0.04) 0px, rgba(249,115,22,0.04) 12px, transparent 12px, transparent 24px)"
    ),
    "Deal Miner": (
        "FORD GT HERITAGE EDITION",
        "Gulf Racing Blue & Marigold Orange Acquisition Engine",
        "#38bdf8", "#ea580c",
        "radial-gradient(circle at 50% 0%, #0e547d 0%, #24160e 58%, #090a0f 100%)",
        "rgba(17, 31, 48, 0.90)", "none"
    ),
}

def apply_ford_brand_theme(active_nav: str = "") -> None:
    """Apply bespoke Ford flagship trim styling matched directly to active_nav."""
    chosen = TRIM_CONFIG["Inventory"]
    for key, cfg in TRIM_CONFIG.items():
        if key.lower() in str(active_nav).lower():
            chosen = cfg
            break

    trim_title, trim_sub, accent, primary, bg_grad, card_bg, stripe = chosen
    full_bg = f"{stripe}, {bg_grad}" if stripe != "none" else bg_grad

    st.markdown(
        f"""
<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
    background: {full_bg} !important;
    color: #f1f5f9 !important;
}}
[data-testid="stHeader"] {{
    background: rgba(8, 12, 20, 0.78) !important;
    backdrop-filter: blur(12px);
}}
/* Style horizontal radio/nav pills so they match dark automotive theme */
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
/* Glassmorphic Cards */
div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: {card_bg} !important;
    border: 1px solid {accent}66 !important;
    border-top: 3px solid {accent} !important;
    border-radius: 14px !important;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45) !important;
}}
/* KPI Metrics */
div[data-testid="stMetric"] {{
    background: {card_bg} !important;
    border: 1px solid {accent}44 !important;
    border-left: 4px solid {accent} !important;
    padding: 12px 16px !important;
    border-radius: 10px !important;
}}
div[data-testid="stMetricValue"] {{
    color: {accent} !important;
    font-weight: 800 !important;
}}
/* Primary Buttons */
div.stButton > button, div.stLinkButton > a {{
    background: linear-gradient(135deg, {primary}, {accent}) !important;
    color: #ffffff !important;
    border: 1px solid {accent} !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
}}
/* Trim Edition Strip */
.ford-trim-strip {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: linear-gradient(90deg, {primary}66 0%, rgba(10,14,24,0.88) 70%);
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
<div class="ford-trim-strip">
<span class="ford-trim-badge">&#9733; {trim_title}</span>
<span class="ford-trim-desc">{trim_sub}</span>
</div>
""",
        unsafe_allow_html=True,
    )
