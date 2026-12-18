import streamlit as st

THEMES = [
    ("PLATINUM LUXURY", "#e2e8f0", "#475569", "radial-gradient(circle at 20% 0%, #1e293b 0%, #090d16 60%)", "rgba(30,41,59,0.88)", "repeating-linear-gradient(90deg, rgba(255,255,255,0.02) 0 12px, transparent 12px 24px)"),
    ("F-150 TREMOR", "#fb923c", "#ea580c", "radial-gradient(circle at 25% 0%, #431407 0%, #120b08 60%)", "rgba(38,18,10,0.88)", "none"),
    ("MUSTANG MACH 1", "#f97316", "#64748b", "radial-gradient(circle at 75% 0%, #27272a 0%, #0f1115 60%)", "rgba(28,30,36,0.90)", "repeating-linear-gradient(90deg, rgba(249,115,22,0.04) 0 10px, transparent 10px 22px)"),
    ("ST-LINE SPORT", "#fb7185", "#e11d48", "radial-gradient(circle at 50% 0%, #31101d 0%, #110b0e 60%)", "rgba(34,16,24,0.90)", "none"),
    ("DARK HORSE", "#22d3ee", "#4f46e5", "radial-gradient(circle at 70% 0%, #162447 0%, #1e143b 48%, #070812 100%)", "rgba(18,22,52,0.90)", "none"),
    ("SHELBY GT500", "#60a5fa", "#0047ab", "radial-gradient(circle at 20% 0%, #003380 0%, #071022 60%)", "rgba(8,24,54,0.90)", "repeating-linear-gradient(90deg, rgba(255,255,255,0.035) 0 16px, transparent 16px 32px)"),
    ("KING RANCH", "#d97706", "#78350f", "radial-gradient(circle at 30% 0%, #3b1d08 0%, #140c06 60%)", "rgba(40,22,10,0.90)", "none"),
    ("BRONCO RAPTOR", "#fbbf24", "#d97706", "radial-gradient(circle at 75% 0%, #422806 0%, #141009 60%)", "rgba(38,26,12,0.90)", "none"),
    ("F-150 LIGHTNING", "#38bdf8", "#0284c7", "radial-gradient(circle at 20% 0%, #082f49 0%, #07111d 60%)", "rgba(10,32,52,0.90)", "none"),
    ("ROUSH STAGE 3", "#ef4444", "#991b1b", "radial-gradient(circle at 80% 0%, #4c0519 0%, #14070a 60%)", "rgba(42,10,16,0.90)", "none"),
    ("SUPER DUTY LIMITED", "#93c5fd", "#1e3a8a", "radial-gradient(circle at 25% 0%, #172554 0%, #080d1c 60%)", "rgba(14,24,52,0.90)", "none"),
    ("FORD GT HERITAGE", "#38bdf8", "#f97316", "radial-gradient(circle at 50% 0%, #0c4a6e 0%, #1c120c 58%, #090a0f 100%)", "rgba(16,28,44,0.90)", "none"),
]

def apply_ford_brand_theme() -> None:
    """Inject 12 bespoke Ford high-trim themes mapped to each of the 12 navigation tabs."""
    rules = [
        """
<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background: radial-gradient(circle at 15% 0%, #0d2144 0%, #080c14 60%) !important;
    color: #f1f5f9 !important;
    transition: background 0.3s ease !important;
}
[data-testid="stHeader"] {
    background: rgba(8, 12, 20, 0.78) !important;
    backdrop-filter: blur(12px);
}
[role="tablist"] {
    gap: 6px !important;
    background: rgba(9, 14, 26, 0.94) !important;
    padding: 8px !important;
    border-radius: 14px !important;
    border: 1px solid rgba(148, 163, 184, 0.22) !important;
    flex-wrap: wrap !important;
}
[role="tab"] {
    border-radius: 9px !important;
    padding: 7px 13px !important;
    font-weight: 700 !important;
    color: #cbd5e1 !important;
    border: 1px solid transparent !important;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 14px !important;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45) !important;
}
div.stButton > button, div.stLinkButton > a {
    color: #ffffff !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
}
"""
    ]

    for idx, (label, accent, primary, bg_grad, card_bg, stripe) in enumerate(THEMES, start=1):
        sel = f'[role="tablist"]:first-of-type > [role="tab"]:nth-of-type({idx})[aria-selected="true"]'
        bg_val = f"{stripe}, {bg_grad}" if stripe != "none" else bg_grad
        rules.append(f"""
{sel} {{
    background: linear-gradient(135deg, {primary}, {accent}) !important;
    color: #ffffff !important;
    border: 1px solid {accent} !important;
    box-shadow: 0 0 16px {accent}88 !important;
}}
body:has({sel}) .stApp,
body:has({sel}) [data-testid="stAppViewContainer"],
body:has({sel}) [data-testid="stMain"] {{
    background: {bg_val} !important;
}}
body:has({sel}) div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: {card_bg} !important;
    border: 1px solid {accent}66 !important;
    border-top: 3px solid {accent} !important;
}}
body:has({sel}) div[data-testid="stMetric"] {{
    background: {card_bg} !important;
    border-left: 4px solid {accent} !important;
}}
body:has({sel}) div[data-testid="stMetricValue"] {{
    color: {accent} !important;
}}
body:has({sel}) div.stButton > button {{
    background: linear-gradient(135deg, {primary}, {accent}) !important;
    border: 1px solid {accent} !important;
}}
body:has({sel}) [data-testid="stMainBlockContainer"]::before {{
    content: "FORD PERFORMANCE EDITION // {label}";
    display: block;
    font-size: 0.74rem;
    font-weight: 800;
    letter-spacing: 2px;
    color: {accent};
    background: rgba(0, 0, 0, 0.42);
    border: 1px solid {accent}55;
    border-radius: 8px;
    padding: 6px 14px;
    margin-bottom: 12px;
}}
""")

    rules.append("</style>")
    st.markdown("".join(rules), unsafe_allow_html=True)
