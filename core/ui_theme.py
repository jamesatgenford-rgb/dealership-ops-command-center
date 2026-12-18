import urllib.parse
import streamlit as st

NS = "http://" + "www.w3.org/2000/svg"

SVG_MUSTANG = f"""<svg xmlns='{NS}' viewBox='0 0 900 320'>
  <g fill='none' stroke='COLOR' stroke-width='5' opacity='0.32'>
    <path d='M70,225 L110,175 L235,155 L355,102 L565,102 L685,155 L815,172 L845,215 L825,235 L745,235 A52,52 0 0,0 641,235 L275,235 A52,52 0 0,0 171,235 L85,235 Z'/>
    <path d='M265,152 L365,112 L545,112 L645,152 Z'/>
    <path d='M75,165 L115,165 L105,178'/>
    <circle cx='223' cy='235' r='44'/>
    <circle cx='223' cy='235' r='24'/>
    <circle cx='693' cy='235' r='44'/>
    <circle cx='693' cy='235' r='24'/>
    <path d='M575,175 L645,175 M145,195 L205,195'/>
  </g>
</svg>"""

SVG_BRONCO = f"""<svg xmlns='{NS}' viewBox='0 0 900 320'>
  <g fill='none' stroke='COLOR' stroke-width='5.5' opacity='0.34'>
    <path d='M115,230 L115,115 L145,105 L445,105 L475,155 L765,155 L805,180 L815,230 L740,230 A56,56 0 0,0 628,230 L290,230 A56,56 0 0,0 178,230 Z'/>
    <rect x='82' y='132' width='28' height='82' rx='8'/>
    <rect x='145' y='120' width='125' height='48' rx='4'/>
    <rect x='295' y='120' width='135' height='48' rx='4'/>
    <circle cx='234' cy='230' r='48'/>
    <circle cx='234' cy='230' r='26'/>
    <circle cx='684' cy='230' r='48'/>
    <circle cx='684' cy='230' r='26'/>
  </g>
</svg>"""

SVG_TRUCK = f"""<svg xmlns='{NS}' viewBox='0 0 920 320'>
  <g fill='none' stroke='COLOR' stroke-width='5' opacity='0.32'>
    <path d='M75,230 L75,155 L345,155 L365,98 L610,98 L645,152 L830,158 L855,190 L855,230 L765,230 A54,54 0 0,0 657,230 L275,230 A54,54 0 0,0 167,230 Z'/>
    <rect x='382' y='112' width='105' height='44' rx='4'/>
    <rect x='502' y='112' width='102' height='44' rx='4'/>
    <circle cx='221' cy='230' r='46'/>
    <circle cx='221' cy='230' r='24'/>
    <circle cx='711' cy='230' r='46'/>
    <circle cx='711' cy='230' r='24'/>
  </g>
</svg>"""

SVG_FORDGT = f"""<svg xmlns='{NS}' viewBox='0 0 900 320'>
  <g fill='none' stroke='COLOR' stroke-width='5' opacity='0.34'>
    <path d='M65,225 L105,182 L255,168 L385,112 L565,112 L715,165 L845,188 L855,222 L750,232 A50,50 0 0,0 650,232 L265,232 A50,50 0 0,0 165,232 L75,232 Z'/>
    <path d='M295,162 L395,122 L545,122 L625,162 Z'/>
    <path d='M220,168 C255,130 320,122 365,122'/>
    <circle cx='215' cy='232' r='43'/>
    <circle cx='215' cy='232' r='23'/>
    <circle cx='700' cy='232' r='43'/>
    <circle cx='700' cy='232' r='23'/>
  </g>
</svg>"""

TRIM_CONFIG = {
    "Profile": ("FORD PLATINUM LUXURY EDITION", "Satin Chrome & Obsidian Slate Executive Command", "#e2e8f0", "#475569", "radial-gradient(circle at 20% 0%, #263348 0%, #0a0e17 62%)", "rgba(30, 41, 59, 0.80)", SVG_TRUCK),
    "Daily": ("F-150 TREMOR OFF-ROAD EDITION", "Active Orange & Matte Trail Charcoal Tactical Ops", "#fb923c", "#ea580c", "radial-gradient(circle at 25% 0%, #4a1808 0%, #120b08 62%)", "rgba(42, 20, 11, 0.80)", SVG_TRUCK),
    "Inventory": ("F-250 SUPER DUTY LIMITED", "Highland Chrome & Deep Cobalt Heavy-Duty Showroom", "#60a5fa", "#1d4ed8", "radial-gradient(circle at 25% 0%, #172a66 0%, #080d1c 62%)", "rgba(15, 28, 62, 0.82)", SVG_TRUCK),
    "Posts": ("ROUSH STAGE 3 PERFORMANCE", "Signature Jack Roush Crimson & Carbon Fiber Broadcast", "#f87171", "#b91c1c", "radial-gradient(circle at 80% 0%, #590818 0%, #14070a 62%)", "rgba(48, 12, 18, 0.82)", SVG_MUSTANG),
    "Email/Text": ("FORD ST-LINE SPORT EDITION", "Stealth Magnetic Gray & Track-Red Contrast Stitching", "#fb7185", "#e11d48", "radial-gradient(circle at 50% 0%, #3b1224 0%, #110b0e 62%)", "rgba(38, 17, 26, 0.82)", SVG_MUSTANG),
    "Lenny": ("MUSTANG DARK HORSE // BLUE EMBER", "Iridescent Teal, Midnight Indigo & Sinister Chrome AI", "#22d3ee", "#4338ca", "radial-gradient(circle at 70% 0%, #162b56 0%, #231647 48%, #070812 100%)", "rgba(20, 25, 58, 0.82)", SVG_MUSTANG),
    "Objections/Playbook": ("SHELBY GT500 COBRA EDITION", "Guardsman Racing Blue & Wimbledon White Stripes", "#38bdf8", "#0047ab", "radial-gradient(circle at 20% 0%, #003a94 0%, #071022 62%)", "rgba(9, 27, 60, 0.82)", SVG_MUSTANG),
    "Desking": ("KING RANCH SADDLE EDITION", "Mesa Antique Leather Bronze & Heritage Gold Finance", "#f59e0b", "#92400e", "radial-gradient(circle at 30% 0%, #47230a 0%, #140c06 62%)", "rgba(44, 24, 11, 0.82)", SVG_TRUCK),
    "CRM": ("BRONCO RAPTOR BAJA EDITION", "Code Orange & Desert Sand Off-Road Pipeline", "#fbbf24", "#d97706", "radial-gradient(circle at 75% 0%, #4a2d07 0%, #141009 62%)", "rgba(42, 29, 13, 0.82)", SVG_BRONCO),
    "Chat": ("F-150 LIGHTNING PLATINUM", "Glacier Electric Cyan & High-Voltage Cobalt Comms", "#38bdf8", "#0284c7", "radial-gradient(circle at 20% 0%, #083858 0%, #07111d 62%)", "rgba(11, 36, 58, 0.82)", SVG_TRUCK),
    "Salesboard": ("MUSTANG MACH 1 TRACK PACK", "Fighter Jet Gray & Heritage Orange Leaderboard", "#f97316", "#c2410c", "radial-gradient(circle at 75% 0%, #421d09 0%, #0f1115 62%)", "rgba(36, 24, 17, 0.82)", SVG_MUSTANG),
    "Deal Miner": ("FORD GT HERITAGE EDITION", "Gulf Racing Blue & Marigold Orange Acquisition Engine", "#38bdf8", "#ea580c", "radial-gradient(circle at 50% 0%, #0e547d 0%, #24160e 58%, #090a0f 100%)", "rgba(17, 31, 48, 0.82)", SVG_FORDGT),
}

def apply_ford_brand_theme(active_nav: str = "") -> None:
    """Apply bespoke Ford flagship trim styling + visible vehicle silhouette watermark."""
    chosen = TRIM_CONFIG["Inventory"]
    for key, cfg in TRIM_CONFIG.items():
        if key.lower() in str(active_nav).lower():
            chosen = cfg
            break

    trim_title, trim_sub, accent, primary, bg_grad, card_bg, svg_tpl = chosen
    svg_colored = svg_tpl.replace("COLOR", accent)
    svg_uri = "data:image/svg+xml;utf8," + urllib.parse.quote(svg_colored)

    st.markdown(
        f"""
<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
    background: {bg_grad} !important;
    color: #f1f5f9 !important;
}}
.ford-vehicle-watermark {{
    position: fixed;
    right: 1.5vw;
    bottom: 1.5vh;
    width: min(82vw, 1020px);
    height: 360px;
    background-image: url("{svg_uri}");
    background-repeat: no-repeat;
    background-position: right bottom;
    background-size: contain;
    pointer-events: none;
    z-index: 0;
    filter: drop-shadow(0 0 18px {accent}44);
}}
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
    backdrop-filter: blur(6px);
    border: 1px solid {accent}66 !important;
    border-top: 3px solid {accent} !important;
    border-radius: 14px !important;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45) !important;
}}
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
<div class="ford-vehicle-watermark"></div>
<div class="ford-trim-strip">
<span class="ford-trim-badge">&#9733; {trim_title}</span>
<span class="ford-trim-desc">{trim_sub}</span>
</div>
""",
        unsafe_allow_html=True,
    )
