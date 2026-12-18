import streamlit as st

FORD_OVAL_SVG = """
<svg width="118" height="46" viewBox="0 0 240 94" xmlns="http://w3.org">
  <defs>
    <linearGradient id="fordChrome" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="50%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#64748b"/>
    </linearGradient>
    <radialGradient id="fordBlue" cx="40%" cy="35%" r="70%">
      <stop offset="0%" stop-color="#0066cc"/>
      <stop offset="65%" stop-color="#003478"/>
      <stop offset="100%" stop-color="#001d4a"/>
    </radialGradient>
  </defs>
  <ellipse cx="120" cy="47" rx="116" ry="43" fill="url(#fordChrome)"/>
  <ellipse cx="120" cy="47" rx="109" ry="37" fill="url(#fordBlue)"/>
  <ellipse cx="120" cy="47" rx="103" ry="32" fill="none" stroke="#e2e8f0" stroke-width="2.2"/>
  <text x="120" y="61" text-anchor="middle" fill="#ffffff"
        font-family="Georgia, 'Times New Roman', serif" font-style="italic"
        font-weight="bold" font-size="44" letter-spacing="1">Ford</text>
</svg>
"""

def apply_ford_brand_theme() -> None:
    """Inject bespoke Generations Ford automotive UI theme with distinct tab styling."""
    st.markdown(
        """
        <style>
        @import url('https://googleapis.com');

        :root {
            --ford-navy: #003478;
            --ford-royal: #0055b8;
            --ford-cyan: #00a8e8;
            --bg-dark: #090d16;
            --card-bg: rgba(17, 25, 40, 0.82);
            --card-border: rgba(0, 168, 232, 0.25);
        }

        /* Main App Canvas */
        .stApp {
            background: radial-gradient(circle at 12% 0%, #0f2347 0%, #090d16 48%, #060911 100%);
            color: #f1f5f9;
            font-family: 'Inter', sans-serif;
        }

        /* Top Header & Sidebar */
        header[data-testid="stHeader"] {
            background: rgba(9, 13, 22, 0.75);
            backdrop-filter: blur(10px);
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0b1324 0%, #070b14 100%);
            border-right: 1px solid rgba(0, 168, 232, 0.2);
        }

        /* Headings */
        h1, h2, h3 {
            font-family: 'Rajdhani', sans-serif !important;
            letter-spacing: 0.4px;
            color: #ffffff !important;
        }

        /* Glassmorphic Borders & Containers */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background: var(--card-bg);
            border: 1px solid var(--card-border) !important;
            border-radius: 12px !important;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
            transition: transform 0.16s ease, border-color 0.16s ease;
        }
        div[data-testid="stVerticalBlockBorderWrapper"]:hover {
            border-color: rgba(0, 168, 232, 0.65) !important;
            transform: translateY(-1px);
        }

        /* Distinct Color-Coded Navigation Tabs (each tab gets its own accent identity!) */
        div[data-baseweb="tab-list"] {
            gap: 6px;
            background: rgba(11, 18, 32, 0.85);
            padding: 6px;
            border-radius: 12px;
            border: 1px solid rgba(148, 163, 184, 0.15);
            flex-wrap: wrap;
        }
        button[data-baseweb="tab"] {
            border-radius: 8px !important;
            padding: 8px 14px !important;
            font-weight: 600 !important;
            color: #cbd5e1 !important;
            transition: all 0.18s ease;
        }
        /* Tab 1: Showroom Inventory (Ford Royal Blue) */
        button[data-baseweb="tab"]:nth-child(1)[aria-selected="true"] {
            background: linear-gradient(135deg, #003478, #0066cc) !important;
            color: #ffffff !important;
            box-shadow: 0 0 14px rgba(0, 102, 204, 0.5);
        }
        /* Tab 2: Desking & Payments (Emerald Finance) */
        button[data-baseweb="tab"]:nth-child(2)[aria-selected="true"] {
            background: linear-gradient(135deg, #065f46, #10b981) !important;
            color: #ffffff !important;
            box-shadow: 0 0 14px rgba(16, 185, 129, 0.45);
        }
        /* Tab 3: CRM Pipeline (Performance Amber/Gold) */
        button[data-baseweb="tab"]:nth-child(3)[aria-selected="true"] {
            background: linear-gradient(135deg, #92400e, #f59e0b) !important;
            color: #ffffff !important;
            box-shadow: 0 0 14px rgba(245, 158, 11, 0.45);
        }
        /* Tab 4: Social / Autopost (Electric Cyan) */
        button[data-baseweb="tab"]:nth-child(4)[aria-selected="true"] {
            background: linear-gradient(135deg, #0e7490, #06b6d4) !important;
            color: #ffffff !important;
            box-shadow: 0 0 14px rgba(6, 182, 212, 0.45);
        }
        /* Tab 5: Scoreboard / Leaderboard (Crimson Race Red) */
        button[data-baseweb="tab"]:nth-child(5)[aria-selected="true"] {
            background: linear-gradient(135deg, #991b1b, #ef4444) !important;
            color: #ffffff !important;
            box-shadow: 0 0 14px rgba(239, 68, 68, 0.45);
        }
        /* Tab 6+: Deal Miner & Virtual IT (Midnight Indigo / Violet) */
        button[data-baseweb="tab"]:nth-child(n+6)[aria-selected="true"] {
            background: linear-gradient(135deg, #3730a3, #6366f1) !important;
            color: #ffffff !important;
            box-shadow: 0 0 14px rgba(99, 102, 241, 0.5);
        }

        /* Primary Action Buttons */
        div.stButton > button, div.stLinkButton > a {
            background: linear-gradient(135deg, #003478 0%, #005eb8 100%) !important;
            color: #ffffff !important;
            border: 1px solid rgba(56, 189, 248, 0.4) !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            letter-spacing: 0.3px;
            transition: all 0.16s ease !important;
        }
        div.stButton > button:hover, div.stLinkButton > a:hover {
            background: linear-gradient(135deg, #004ba8 0%, #0077e6 100%) !important;
            border-color: #38bdf8 !important;
            box-shadow: 0 4px 14px rgba(0, 119, 230, 0.45) !important;
        }

        /* Metric KPI Cards */
        div[data-testid="stMetric"] {
            background: linear-gradient(145deg, rgba(15, 23, 42, 0.9), rgba(30, 41, 59, 0.65));
            border: 1px solid rgba(56, 189, 248, 0.25);
            border-left: 4px solid #00a8e8;
            padding: 12px 16px;
            border-radius: 10px;
        }
        div[data-testid="stMetricValue"] {
            color: #38bdf8 !important;
            font-family: 'Rajdhani', sans-serif !important;
            font-weight: 700 !important;
        }

        /* Branded Top Hero Banner */
        .ford-hero-banner {
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: linear-gradient(90deg, rgba(0, 52, 120, 0.88) 0%, rgba(15, 23, 42, 0.92) 65%, rgba(0, 118, 206, 0.45) 100%);
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-radius: 14px;
            padding: 14px 22px;
            margin-bottom: 16px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
        }
        .ford-hero-title {
            font-family: 'Rajdhani', sans-serif;
            font-size: 1.75rem;
            font-weight: 700;
            color: #ffffff;
            margin: 0;
            line-height: 1.15;
        }
        .ford-hero-sub {
            font-size: 0.85rem;
            color: #cbd5e1;
            margin: 2px 0 0 0;
        }
        .ford-live-pill {
            background: rgba(16, 185, 129, 0.18);
            border: 1px solid #10b981;
            color: #34d399;
            padding: 5px 12px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.5px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

