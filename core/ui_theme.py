import streamlit as st
import streamlit.components.v1 as components

TRIM_MAP = {
    "Profile": ("PLATINUM LUXURY", "#e2e8f0", "#475569", "radial-gradient(circle at 20% 0%, #1e293b 0%, #090d16 62%)", "rgba(30,41,59,0.88)"),
    "Daily": ("F-150 TREMOR OFF-ROAD", "#fb923c", "#ea580c", "radial-gradient(circle at 25% 0%, #431407 0%, #120b08 62%)", "rgba(38,18,10,0.88)"),
    "Inventory": ("SUPER DUTY LIMITED", "#60a5fa", "#1d4ed8", "radial-gradient(circle at 25% 0%, #172554 0%, #080d1c 62%)", "rgba(14,24,52,0.90)"),
    "Posts": ("ROUSH STAGE 3", "#ef4444", "#991b1b", "radial-gradient(circle at 80% 0%, #4c0519 0%, #14070a 62%)", "rgba(42,10,16,0.90)"),
    "Email/Text": ("ST-LINE SPORT", "#fb7185", "#e11d48", "radial-gradient(circle at 50% 0%, #31101d 0%, #110b0e 62%)", "rgba(34,16,24,0.90)"),
    "Lenny": ("MUSTANG DARK HORSE", "#22d3ee", "#4f46e5", "radial-gradient(circle at 70% 0%, #162447 0%, #1e143b 48%, #070812 100%)", "rgba(18,22,52,0.90)"),
    "Objections/Playbook": ("SHELBY GT500", "#38bdf8", "#0047ab", "radial-gradient(circle at 20% 0%, #003380 0%, #071022 62%)", "rgba(8,24,54,0.90)"),
    "Desking": ("KING RANCH EDITION", "#f59e0b", "#92400e", "radial-gradient(circle at 30% 0%, #3b1d08 0%, #140c06 62%)", "rgba(40,22,10,0.90)"),
    "CRM": ("BRONCO RAPTOR", "#fbbf24", "#d97706", "radial-gradient(circle at 75% 0%, #422806 0%, #141009 62%)", "rgba(38,26,12,0.90)"),
    "Chat": ("F-150 LIGHTNING", "#38bdf8", "#0284c7", "radial-gradient(circle at 20% 0%, #082f49 0%, #07111d 62%)", "rgba(10,32,52,0.90)"),
    "Salesboard": ("MUSTANG MACH 1", "#f97316", "#c2410c", "radial-gradient(circle at 75% 0%, #3a1908 0%, #0f1115 62%)", "rgba(32,22,16,0.90)"),
    "Deal Miner": ("FORD GT HERITAGE", "#38bdf8", "#ea580c", "radial-gradient(circle at 50% 0%, #0c4a6e 0%, #1c120c 58%, #090a0f 100%)", "rgba(16,28,44,0.90)"),
}

def apply_ford_brand_theme() -> None:
    """Apply 12 bespoke Ford high-trim themes dynamically based on the active tab label."""
    css_parts = [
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
/* Sleek Dark Tab Strip & Buttons (replaces default white boxes) */
[role="tablist"] {
    gap: 6px !important;
    background: rgba(9, 14, 26, 0.94) !important;
    padding: 8px !important;
    border-radius: 14px !important;
    border: 1px solid rgba(148, 163, 184, 0.25) !important;
    flex-wrap: wrap !important;
}
[role="tab"] {
    background: rgba(15, 23, 42, 0.85) !important;
    color: #e2e8f0 !important;
    border-radius: 9px !important;
    padding: 7px 14px !important;
    font-weight: 700 !important;
    border: 1px solid rgba(148, 163, 184, 0.2) !important;
}
[role="tab"]:hover {
    border-color: #38bdf8 !important;
    color: #ffffff !important;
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

    for key, (label, accent, primary, bg_grad, card_bg) in TRIM_MAP.items():
        slug = key.lower().replace("/", "-").replace(" ", "-")
        css_parts.append(f"""
body[data-ford-trim="{slug}"] .stApp,
body[data-ford-trim="{slug}"] [data-testid="stAppViewContainer"],
body[data-ford-trim="{slug}"] [data-testid="stMain"] {{
    background: {bg_grad} !important;
}}
body[data-ford-trim="{slug}"] [role="tab"][aria-selected="true"] {{
    background: linear-gradient(135deg, {primary}, {accent}) !important;
    color: #ffffff !important;
    border: 1px solid {accent} !important;
    box-shadow: 0 0 16px {accent}88 !important;
}}
body[data-ford-trim="{slug}"] div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: {card_bg} !important;
    border: 1px solid {accent}66 !important;
    border-top: 3px solid {accent} !important;
}}
body[data-ford-trim="{slug}"] div[data-testid="stMetric"] {{
    background: {card_bg} !important;
    border-left: 4px solid {accent} !important;
}}
body[data-ford-trim="{slug}"] div[data-testid="stMetricValue"] {{
    color: {accent} !important;
}}
body[data-ford-trim="{slug}"] div.stButton > button {{
    background: linear-gradient(135deg, {primary}, {accent}) !important;
    border: 1px solid {accent} !important;
}}
body[data-ford-trim="{slug}"] [data-testid="stMainBlockContainer"]::before {{
    content: "FORD PERFORMANCE EDITION // {label}";
    display: block;
    font-size: 0.76rem;
    font-weight: 800;
    letter-spacing: 2px;
    color: {accent};
    background: rgba(0, 0, 0, 0.48);
    border: 1px solid {accent}66;
    border-radius: 8px;
    padding: 7px 14px;
    margin-bottom: 12px;
}}
""")

    css_parts.append("</style>")
    st.markdown("".join(css_parts), unsafe_allow_html=True)

    components.html(
        """
        <script>
        (function() {
            const keys = ["Profile","Daily","Inventory","Posts","Email/Text","Lenny","Objections/Playbook","Desking","CRM","Chat","Salesboard","Deal Miner"];
            function syncTrim() {
                const doc = window.parent.document;
                const activeTabs = doc.querySelectorAll('[role="tab"][aria-selected="true"]');
                for (const t of activeTabs) {
                    const txt = (t.innerText || "").trim();
                    for (const k of keys) {
                        if (txt.includes(k)) {
                            const slug = k.toLowerCase().replace(/\\//g, "-").replace(/ /g, "-");
                            if (doc.body.getAttribute("data-ford-trim") !== slug) {
                                doc.body.setAttribute("data-ford-trim", slug);
                            }
                            return;
                        }
                    }
                }
            }
            syncTrim();
            const obs = new MutationObserver(syncTrim);
            obs.observe(window.parent.document.body, { subtree: true, attributes: true, attributeFilter: ["aria-selected"] });
        })();
        </script>
        """,
        height=0,
    )
