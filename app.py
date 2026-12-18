import streamlit as st
import sqlite3, os, re, random, urllib.parse
from datetime import datetime, date
import requests
from bs4 import BeautifulSoup
import pandas as pd
import qrcode
from io import BytesIO

st.set_page_config(page_title="Generations Ford | Top Sales Command Center", page_icon="🚘", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    .main-header { background: linear-gradient(90deg, #00274C 0%, #004B87 100%); padding: 16px 24px; border-radius: 10px; color: white; margin-bottom: 18px; border-left: 6px solid #D4AF37; }
    .main-header h1 { margin: 0; font-size: 1.65rem; color: white; }
    .main-header p { margin: 4px 0 0 0; font-size: 0.95rem; color: #E2E8F0; }
rep_name = "Sales Consultant"
    .call-card { background-color: #EFF6FF; border: 1px solid #BFDBFE; border-left: 5px solid #1D4ED8; padding: 18px; border-radius: 8px; font-size: 1.05rem; color: #1E293B; }
    .stTabs [data-baseweb="tab-list"] { gap: 6px; flex-wrap: wrap; }
    .stTabs [data-baseweb="tab"] { background-color: #F1F5F9; border-radius: 6px 6px 0 0; padding: 8px 14px; font-weight: 600; }
    .stTabs [aria-selected="true"] { background-color: #00274C !important; color: white !important; }
</style>
""", unsafe_allow_html=True)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generations_data.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS checklist (id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT, task TEXT, done INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS leads (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, phone TEXT, email TEXT, vehicle TEXT, source TEXT, score INTEGER, priority TEXT, status TEXT, next_action TEXT, notes TEXT, gross REAL DEFAULT 0, created_at TEXT)")
    defaults = {
        "rep_name": "Bryce Terry", "rep_title": "Sales Consultant", "dealership": "Generations Ford",
        "work_phone": "304-562-3315", "cell_phone": "681-775-1041", "email": "jterry@generationsford.com",
        "unit_goal": "15", "gemini_api_key": ""
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))
    c.execute("SELECT COUNT(*) FROM checklist")
    if c.fetchone()[0] == 0:
        tasks = [
            ("Morning Playbook Drill (10-15 Min)", "Role-play 1 objection out loud: Acknowledge -> Clarify -> Respond -> Advance (3 min)"),
            ("Morning Playbook Drill (10-15 Min)", "Write 1 personalized closing script for an active deal on your board"),
            ("Morning Playbook Drill (10-15 Min)", "Pick 1 WV talking point (ROUSH exclusivity, I-64 Exit 34 service, 4WD) to use today"),
            ("Morning Playbook Drill (10-15 Min)", "Review all due VinSolutions follow-ups and prep value-add call/text openers"),
            ("Daily Floor & Marketing Non-Negotiables", "Post today's 2 featured vehicles (New/Used/ROUSH/Shelby) on Facebook Marketplace"),
            ("Daily Floor & Marketing Non-Negotiables", "Walk the new & pre-owned lot (check fresh trades, ROUSH units, and key tags)"),
            ("Daily Floor & Marketing Non-Negotiables", "Call every HOT lead within 5 minutes of arrival"),
            ("Daily Floor & Marketing Non-Negotiables", "Complete mandatory 72-hour post-sale CSI & referral check-in calls"),
            ("End-of-Day Lockout", "Log every up/lead in VinSolutions with a scheduled next-action date (zero orphan leads)")
        ]
        c.executemany("INSERT INTO checklist (category, task, done, owner_user) VALUES (?, ?, 0, "" + CUR_USER + "")", tasks)
    conn.commit()
    conn.close()

def get_setting(key):
    conn = sqlite3.connect(DB_PATH)
    u = st.session_state.get("auth_user") or "bryce"
    col_map = {"rep_name": "full_name", "rep_title": "title", "cell_phone": "cell_phone", "work_phone": "work_phone", "email": "email", "unit_goal": "unit_goal", "gemini_api_key": "gemini_api_key"}
    if key in col_map:
        row = conn.execute(f"SELECT {col_map[key]} FROM users WHERE username=?", (u,)).fetchone()
        if row and str(row[0] or "").strip():
            conn.close()
            return str(row[0])
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return row[0] if row else ""

def set_setting(key, value):
    conn = sqlite3.connect(DB_PATH)
    u = st.session_state.get("auth_user") or "bryce"
    col_map = {"rep_name": "full_name", "rep_title": "title", "cell_phone": "cell_phone", "work_phone": "work_phone", "email": "email", "unit_goal": "unit_goal", "gemini_api_key": "gemini_api_key"}
    if key in col_map:
        conn.execute(f"UPDATE users SET {col_map[key]}=? WHERE username=?", (value, u))
        if key == "unit_goal":
            try:
                g_num = float(str(value).strip() or 15.0)
                conn.execute("UPDATE team_scoreboard SET goal=? WHERE LOWER(username)=LOWER(?)", (g_num, u))
                st.session_state.pop("sb_editor", None)
                st.session_state.pop("sb_editor", None)
            except Exception:
                pass
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()

from team_db import init_team_db, hash_pw, seed_user_checklist
if "db_initialized" not in st.session_state:
    init_db()
    init_team_db()
    st.session_state["db_initialized"] = True

if "auth_user" not in st.session_state:
    st.session_state.auth_user = st.query_params.get("u", None)

if not st.session_state.auth_user:
    st.markdown('<div class="main-header"><h1>🏆 GENERATIONS FORD — SALES TEAM PORTAL</h1><p>Hurricane, WV • Employee Login & Account Registration</p></div>', unsafe_allow_html=True)
    lc1, lc2 = st.columns(2)
    with lc1:
        st.subheader("🔐 Employee Login")
        with st.form("login_form"):
            u_in = st.text_input("Username", placeholder="e.g., bryce").strip().lower()
            p_in = st.text_input("Password", type="password")
            if st.form_submit_button("Sign In", use_container_width=True):
                conn = sqlite3.connect(DB_PATH)
                row = conn.execute("SELECT username, full_name FROM users WHERE username=? AND password_hash=?", (u_in, hash_pw(p_in))).fetchone()
                conn.close()
                if row:
                    st.session_state.auth_user = row[0]
                    st.query_params["u"] = row[0]
                    seed_user_checklist(row[0])
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
    with lc2:
        st.subheader("🆕 New Rep Sign-Up")
        with st.form("reg_form"):
            r_code = st.text_input("Dealership Access Code *", placeholder="Ask Bryce for code")
            r_user = st.text_input("Choose Username *").strip().lower()
            r_pw = st.text_input("Choose Password *", type="password")
            r_name = st.text_input("Full Name *", placeholder="e.g., Tyler Smith")
            r_cell = st.text_input("Cell Phone", placeholder="304-555-1234")
            r_email = st.text_input("Work Email", placeholder="tsmith@generationsford.com")
            if st.form_submit_button("Create My Account", use_container_width=True):
                code_up = r_code.strip().upper()
                if code_up not in ("FORD34", "MGR34", "GM34"):
                    st.error("Incorrect Dealership Access Code.")
                elif not r_user or not r_pw or not r_name:
                    st.error("Please fill out Username, Password, and Full Name.")
                else:
                    conn = sqlite3.connect(DB_PATH)
                    exists = conn.execute("SELECT 1 FROM users WHERE username=?", (r_user,)).fetchone()
                    if exists:
                        st.error("That username is already taken.")
                    else:
                        from datetime import datetime as _dt
                        assigned_role = "GM" if code_up == "GM34" else ("Sales Manager" if code_up == "MGR34" else "Sales")
                        assigned_title = "General Manager" if code_up == "GM34" else ("Sales Manager" if code_up == "MGR34" else "Sales Consultant")
                        import random as _rnd
                        rand_ride = _rnd.choice(["🔥 ROUSH F-150 Supercharged", "🐍 Shelby GT500 Track Pack", "🏜️ Bronco Raptor 4WD", "💪 F-250 Power Stroke Tremor", "🐎 Mustang Dark Horse V8", "🏁 Ford GT Heritage Edition", "🌲 Maverick Tremor Off-Road", "⚡ F-150 Lightning Platinum", "🚙 Explorer ST Twin-Turbo"])
                        conn.execute("INSERT INTO users (username, password_hash, full_name, title, cell_phone, work_phone, email, unit_goal, gemini_api_key, created_at, role, ford_avatar) VALUES (?, ?, ?, ?, ?, '304-562-3315', ?, 15, '', ?, ?, ?)",
                                     (r_user, hash_pw(r_pw), r_name.strip(), assigned_title, r_cell.strip(), r_email.strip(), _dt.now().strftime("%Y-%m-%d %H:%M"), assigned_role, rand_ride))
                        conn.commit()
                        st.session_state.auth_user = r_user
                        st.query_params["u"] = r_user
                        seed_user_checklist(r_user)
                        st.success("Account created!")
                        st.rerun()
                    conn.close()
    st.stop()
    st.stop()

CUR_USER = st.session_state.auth_user
FORD_RIDES = [
    "🔥 ROUSH F-150 Supercharged",
    "🐍 Shelby GT500 Track Pack",
    "🏜️ Bronco Raptor 4WD",
    "💪 F-250 Power Stroke Tremor",
    "🐎 Mustang Dark Horse V8",
    "🏁 Ford GT Heritage Edition",
    "🌲 Maverick Tremor Off-Road",
    "⚡ F-150 Lightning Platinum",
    "🚙 Explorer ST Twin-Turbo"
]
def get_user_avatar(un):
    conn = sqlite3.connect(DB_PATH)
    r = conn.execute("SELECT ford_avatar FROM users WHERE username=?", (un,)).fetchone()
    conn.close()
    if r and r[0]:
        return r[0]
    import hashlib
    return FORD_RIDES[int(hashlib.md5(un.encode()).hexdigest(), 16) % len(FORD_RIDES)]
MY_AVATAR = get_user_avatar(CUR_USER)
import base64
AVATAR_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "avatars")
os.makedirs(AVATAR_DIR, exist_ok=True)

def avatar_img_src(val):
    s = str(val or "").lower()
    if s.startswith("custom:"):
        fname = str(val).split(":", 1)[1]
    elif "bronco" in s:
        fname = "bronco.jpg"
    elif "shelby" in s or "gt500" in s:
        fname = "shelby.jpg"
    elif "mustang" in s or "dark horse" in s:
        fname = "mustang.jpg"
    elif "250" in s or "power stroke" in s:
        fname = "f250.jpg"
    elif "maverick" in s:
        fname = "maverick.jpg"
    elif "lightning" in s:
        fname = "lightning.jpg"
    elif "explorer" in s:
        fname = "explorer.jpg"
    elif "ford gt" in s or "heritage" in s:
        fname = "ford_gt.jpg"
    else:
        fname = "roush.jpg"
    fpath = os.path.join(AVATAR_DIR, fname)
    if os.path.exists(fpath):
        ext = os.path.splitext(fname)[1].lower().lstrip(".") or "jpeg"
        if ext == "jpg":
            ext = "jpeg"
        with open(fpath, "rb") as img_f:
            b64 = base64.b64encode(img_f.read()).decode("utf-8")
        return f"data:image/{ext};base64,{b64}"
    return ""

def avatar_html(val, size=48):
    src = avatar_img_src(val)
    return f'<img src="{src}" style="width:{size}px;height:{size}px;border-radius:50%;object-fit:cover;border:2px solid #003478;vertical-align:middle;margin-right:8px;" />'

def get_cur_role():
    conn = sqlite3.connect(DB_PATH)
    r = conn.execute("SELECT role FROM users WHERE username=?", (CUR_USER,)).fetchone()
    conn.close()
    return r[0] if (r and r[0]) else ("Admin" if CUR_USER == "bryce" else "Sales")
CUR_ROLE = get_cur_role()


OBJECTIONS = {
    "Payment is too high": {
        "Acknowledge": "I hear you – payment is the most important number for most folks around here.",
        "Clarify": "When you say too high, are we talking about the monthly number itself, or the total cost over the term?",
        "Respond": "Let’s look at a couple ways to bring that down without giving up the capability you need – different term, different money down, or maybe a slightly different package. What feels like a number that would work comfortably for you?",
        "Advance": "If we can get that monthly where you need it, are you ready to move forward today?"
    },
    "I need to think about it / talk to my spouse": {
        "Acknowledge": "Absolutely – this is a big decision and I wouldn’t want you to rush it.",
        "Clarify": "Is there a specific piece you’re still weighing – the vehicle itself, the numbers, the timing, or something else?",
        "Respond": "A lot of people in West Virginia want to make sure the truck or SUV can handle the roads and weather year-round. What would help you feel solid about the decision?",
        "Advance": "Would it help if I put the exact numbers in writing and we looked at them together one more time, or would you rather sleep on it and talk tomorrow?"
    },
    "I can get it cheaper elsewhere": {
        "Acknowledge": "Makes sense to shop around – you should.",
        "Clarify": "When you say cheaper, is it the out-the-door price, the payment, or the overall package including service and warranty?",
        "Respond": "A lot of times the advertised price doesn’t include the same equipment or the same support after the sale. Around here, being able to get service quickly at I-64 Exit 34 matters when the weather turns. What specifically looked better at the other place?",
        "Advance": "If I can match or beat the real out-the-door number and keep the service local, would that make this the right move?"
    },
    "Trade value is too low": {
        "Acknowledge": "Trade values can feel low, especially with higher-mileage vehicles common in West Virginia.",
        "Clarify": "Is the number lower than you expected based on online estimates like KBB/CarGurus, or lower than what you need to make the deal work?",
        "Respond": "Online numbers are national averages. We look at actual wholesale in this market—plus in WV, trading saves you 6% sales tax on the entire trade value, which puts real cash back into your deal. Which way feels better to you?",
        "Advance": "If we can get the net difference where you need it, are you comfortable moving forward?"
    },
    "I'm not ready yet / just looking": {
        "Acknowledge": "Totally fair – timing has to be right, and browsing is the best way to start.",
        "Clarify": "Is it more about the budget right now, or still deciding between a few models like an F-150, Bronco, or Explorer?",
        "Respond": "No problem at all. A lot of people wait for the right inventory or incentive. I can keep an eye out and only reach out when something strong matches what you want.",
        "Advance": "Would you rather I text you when a solid match hits our lot, or check back in a couple weeks?"
    },
    "Credit concerns": {
        "Acknowledge": "Credit is something a lot of solid people deal with – especially after the last few years.",
        "Clarify": "Have you pulled your own score recently, or are you going off what another place told you?",
        "Respond": "We work with multiple lenders who understand West Virginia buyers. Sometimes the structure—term, down payment, or trade equity—makes a bigger difference than people expect. Want me to run options confidentially?",
        "Advance": "If we can find a payment and approval that works, would you want to move on a vehicle this week?"
    },
    "What's your best Out-The-Door (OTD) price?": {
        "Acknowledge": "I appreciate you getting straight to the point—transparent numbers save everybody time.",
        "Clarify": "Just so I quote you accurately, are you paying cash or financing with us, and will you be trading a vehicle in for the WV 6% tax credit?",
        "Respond": "In West Virginia we have 6% sales tax and capped doc fees, so there are never hidden surprises here at Generations Ford. Let me pull the exact VIN sheet so I can send you a real line-by-line OTD breakdown.",
        "Advance": "If the out-the-door number makes sense, when could you swing by Exit 34 to drive it?"
    }
}

WV_TALKING_POINTS = [
    "**WV's Only Authorized ROUSH Dealer:** Exclusive supercharged trucks and performance builds buyers cannot buy anywhere else in West Virginia.",
    "**I-64 Exit 34 Location:** Convenient access for Charleston, Huntington, Teays Valley, Scott Depot, and Milton buyers.",
    "**Local Full-Service Department:** Critical when WV winter weather and mountain roads hit—local buyers get priority service support after the sale.",
    "**Family-Owned Accountability:** Local ownership and decision-making since the 1980s (rebranded Generations Ford in 2025).",
    "**13.5-Year Average WV Vehicle Age:** Massive upgrade opportunity—highlight modern 4WD/AWD safety, towing tech, and warranty peace of mind.",
    "**WV 6% Trade-In Tax Advantage:** Trading in reduces taxable purchase price dollar-for-dollar (a $20k trade saves $1,200 in WV sales tax)."
]

FALLBACK_INVENTORY = [
    {"stock": "GF2601", "condition": "New", "badge": "ROUSH", "year": "2026", "make": "Ford", "model": "F-150 ROUSH", "trim": "5.0L V8 Supercharged 4WD", "price": 84950, "miles": 14, "url": "https://generationsford.com", "img": "https://unsplash.com"},
    {"stock": "GF2602", "condition": "New", "badge": "Shelby", "year": "2026", "make": "Ford", "model": "Mustang Shelby GT500", "trim": "Track Pack Carbon", "price": 96500, "miles": 9, "url": "generationsford.com", "img": "https://unsplash.com"},
    {"stock": "GF2614", "condition": "New", "badge": "New", "year": "2026", "make": "Ford", "model": "F-150", "trim": "XLT 302A FX4 4WD", "price": 56490, "miles": 11, "url": "generationsford.com", "img": "https://unsplash.com"},
    {"stock": "GF2619", "condition": "New", "badge": "New", "year": "2026", "make": "Ford", "model": "Bronco", "trim": "Badlands Sasquatch 4WD", "price": 61200, "miles": 8, "url": "generationsford.com", "img": "https://unsplash.com"},
    {"stock": "GF2625", "condition": "New", "badge": "New", "year": "2026", "make": "Ford", "model": "F-250 Super Duty", "trim": "Lariat 6.7L Power Stroke 4WD", "price": 78900, "miles": 19, "url": "generationsford.com", "img": "https://unsplash.com"},
    {"stock": "GF9411A", "condition": "Used", "badge": "Used", "year": "2023", "make": "Ford", "model": "F-150", "trim": "Lariat 4WD EcoBoost", "price": 42800, "miles": 28450, "url": "generationsford.com", "img": "https://unsplash.com"},
    {"stock": "GF9422B", "condition": "Used", "badge": "Used", "year": "2022", "make": "Ford", "model": "Explorer", "trim": "ST 4WD Twin-Turbo", "price": 37900, "miles": 34120, "url": "generationsford.com", "img": "https://unsplash.com"},
    {"stock": "GF9430A", "condition": "Used", "badge": "Used", "year": "2021", "make": "Chevrolet", "model": "Silverado 1500", "trim": "LT Trail Boss 4WD", "price": 36400, "miles": 41200, "url": "generationsford.com", "img": "https://unsplash.com"}
]

for item in FALLBACK_INVENTORY:
    if not item["url"].startswith("http"):
        item["url"] = "https://" + item["url"]
    if not item["img"].startswith("http"):
        item["img"] = "https://" + item["img"]

from live_inv import get_live_lot

@st.cache_data(ttl=1800, show_spinner=False)


def _merge_custom_vehicles(base_list):
    try:
        import json as _j
        c = sqlite3.connect(DB_PATH)
        c.execute("CREATE TABLE IF NOT EXISTS custom_vehicles (url TEXT PRIMARY KEY, badge TEXT, data_json TEXT)")
        rows = c.execute("SELECT data_json FROM custom_vehicles").fetchall()
        c.close()
        customs = [_j.loads(r[0]) for r in rows]
        c_urls = {x.get("url") for x in customs}
        return customs + [v for v in base_list if v.get("url") not in c_urls]
    except Exception:
        return base_list

def fetch_generations_inventory():
    if "ss_inv_data" in st.session_state and st.session_state["ss_inv_data"][0]:
        return st.session_state["ss_inv_data"]
    import json as _inv_j, time as _inv_t
    _cache_f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inv_cache.json")
    if not st.session_state.get("force_lot_refresh") and os.path.exists(_cache_f):
        try:
            with open(_cache_f, "r", encoding="utf-8") as _cf:
                _payload = _inv_j.load(_cf)
            if _payload.get("items") and (_inv_t.time() - _payload.get("ts", 0)) < 43200:
                res = (_payload["items"], True)
                st.session_state["ss_inv_data"] = res
                return res
        except Exception:
            pass
    st.session_state["force_lot_refresh"] = False
    live = get_live_lot()
    if len(live) >= 2:
        try:
            with open(_cache_f, "w", encoding="utf-8") as _cf:
                _inv_j.dump({"ts": _inv_t.time(), "items": live}, _cf)
        except Exception:
            pass
        res = (live, True)
        st.session_state["ss_inv_data"] = res
        return res
    base = "https://generationsford.com"
    headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"}
    scraped = []
    for cond, path in [("New", "/new-inventory/index.htm"), ("Used", "/used-inventory/index.htm")]:
        target_url = base + path
        try:
            resp = requests.get(target_url, headers=headers, timeout=8)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                for idx, card in enumerate(soup.select(".vehicle-card, .inventory-listing, li[data-vin], div[data-vin]")):
                    text = " ".join(card.get_text(" ", strip=True).split())
                    title_el = card.select_one("h2, h3, .vehicle-card-title, a[href*='/new/'], a[href*='/used/']")
                    title = title_el.get_text(" ", strip=True) if title_el else text[:65]
                    link_el = card.select_one("a[href]")
                    v_url = urllib.parse.urljoin(base, link_el["href"]) if link_el else target_url
                    img_el = card.select_one("img[src], img[data-src]")
                    img_url = (img_el.get("data-src") or img_el.get("src") or "") if img_el else ""
                    if img_url.startswith("//"):
                        img_url = "https:" + img_url
                    elif img_url.startswith("/"):
                        img_url = base + img_url
                    pm = re.search(r"\$([0-9]{2,3},[0-9]{3})", text)
                    price = int(pm.group(1).replace(",", "")) if pm else 0
                    ym = re.search(r"\b(20[1-2][0-9])\b", title)
                    year = ym.group(1) if ym else "2026"
                    sm = re.search(r"Stock\s*#?:?\s*([A-Z0-9-]+)", text, re.I)
                    stock = sm.group(1) if sm else f"GF-{cond[0]}{idx+101}"
                    badge = "ROUSH" if "roush" in (title + text).lower() else ("Shelby" if "shelby" in (title + text).lower() else cond)
                    scraped.append({"stock": stock, "condition": cond, "badge": badge, "year": year, "make": "Ford", "model": title, "trim": "", "price": price, "miles": 12, "url": v_url, "img": img_url or FALLBACK_INVENTORY[2]["img"]})
        except Exception:
            pass
    return (scraped, True) if len(scraped) >= 2 else (FALLBACK_INVENTORY, False)

def ask_sales_ai(prompt, system_instruction="", fallback_text=""):
    api_key = get_setting("gemini_api_key").strip()
    if api_key:
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            full_prompt = f"{system_instruction}\n\n{prompt}" if system_instruction else prompt
            for m in ["gemini-3.5-flash-lite", "gemini-3.5-flash"]:
                try:
                    return client.models.generate_content(model=m, contents=full_prompt).text
                except Exception as inner_e:
                    last_err = inner_e
            raise last_err
        except Exception as e:
            return f"⚠️ Gemini API Error: {e}\n\n---\n**Playbook Offline Draft:**\n{fallback_text}"
    return fallback_text
rep_name = get_setting("rep_name") or "Bryce Terry"
rep_title = get_setting("rep_title") or "Sales Consultant"
cell_phone = get_setting("cell_phone") or "681-775-1041"
work_phone = get_setting("work_phone") or "304-562-3315"

st.markdown(f"""
<style>
[data-testid="stAppViewContainer"]::before {{
    content: ""; position: fixed; top: 55%; left: 56%; width: 82vw; max-width: 1050px; height: 480px;
    transform: translate(-50%, -50%); opacity: 0.11; pointer-events: none; z-index: 0;
    background: url("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAALwAAABGCAYAAAB2QP7UAAAFN0lEQVR4nO2d63LaRhiGvzWyjW1sE6e3wvSUTqeHtFeUSYkPceK4NO0VZdLm4OY43EoDmBBqhLD6p3gAS0Ir7Xnf5yfSoJX20advV6tdFscxuQxrNHOdYNxuMdllAfoJdBdgMplQ8MXBlZSL4l1eXlLl8/1EaZMkzSs48BOhwkdRRKtfHsYfn++zWq2WuW+v16Mbtx+nyskjLiQHeWGiUppF6c7/arKdnZ1r+w2HQ9r69sQoQZHO+IM04Ymui2RiJIbsfiEkpUkTmTWacdxuMRNFX2SxjLgR3ERIhLdBaF7ytEOAfazoLoCpQHY30d4tCZb3WCVhWsoVhiGtf30/8xyGZ0dsY2NDVZESQUqTgUipOp0O3fz5D2nXqf/sHtve3pb196mUqft//77PqtWqyOLMMRqNqHrreK58EN5BLl4ds/X1denHEV3v47cnLAjKJR39fp92f2ilv98pKzxkNxtZqY+qeu/9+Qvb3d1N3c77Xqew8Ofn51T/8TfIbgkixbc5yBV6fth8wr4yfSdS9n+iKBJRHG1wRfjFgV7ATsqIb3uwy90PPx6PIbsjsEYznkwmuouhhdwR3vY7GyTDE+2no2Fllkc2uSI8ZHcX1mjGvV4v1762yx63WwxDCwDduP049iWoQXhwBWs0nRV/mrphLA24xqz0po3ZKcLsOSxttLp6xwM/WLxhkdIAZXSf3lX2tIjbLZb4kX9WhEd0B6JIS41Ed3WOXj9ga2trqdtTc/jBYCCqDInY8ukfKE9WOyAIgrntRd7m8wwzTo3wMmW04eNuIAbTGr2JwquUXdVxgXrSpmrRybVG63A4lHawZXd73G6x8dsToyICKI5pshMlRHgZUbbIYw3R3m5MS2WmzAlviuxTut0u7f30O8S3DFNlJ5oR/uLigja+eSBMLlEnPR6Pae2rI0ivGJOlLcOV8KKiu4gPcRfBhydqcVV2ov8braJkj9st4bITEVUqFRqeHTlbCSbhsuxEREEYhqX/RMVF0j2Bjw+4LjsR0cqy2aKWofIi+VAhQC6lBo9BQHfwpS4LC6/rAn16eehFxahk8v7Um2taSHid0WBzc1PXoZ1lZcWfUeLcZ/rPkztao4Htb2AHLw6Miqa+pDJTAt5hujf39mSWx1lMFMvEMsmGq9Pcp1xPBNG7R6xSqVz7vf/sHtv5/letT6rwzUMv65JLeJ9yvaKEbx6y1dXVzH10y/7hyZ2lZXSVgCjf10c+Pv7yYtu12fM4Lb2K8ElfIQ1eHLCtrS31pUpB53yIn14eMhd6iGy7OUUjbJ1WFajsoZEphq6eJt9lJ8JETEvJMzyZR6R+v1++UJzoWv/JRNAKzaDT6eQai88TsbPWH5JB3G5B9hkQ4TMQveqeKymZzVgjvOq8l+d4pshlWieDiVgjvKnklV3mDatqmUoXgPAlyDMuRvaTyZSniy1A+ILMTcGMbkZrgPCcdJ/eZfV6nYj0jtyE7MVAtyQn9XqdoiiC7JaCN60cmDDjMWQvByI8B5DdfpzM4YdnRyxpWo/BYEDb353a80gDwrEqpSGaj7KT96es6Bj9D50OfSb4TapMEN3FYJ3wIgnDkMrOy6OC2Z4hUA6vc/istYBMArKLw8kcngcVPS8fn++zWq2WuE13Q9g3vE5pkhAtYJHcezQaUfXWcYxx7OKB8AmIkB6NTDOB8AvoWtANqAHCk/pVRiC+PrxttOpqLEbvHkF2jXjZLamzZyRpJjKgDu+ExyhHv/E2pSlKmrSYuc0OIHwGPJLG7RZLW20QspvDfzznkEHWidKzAAAAAElFTkSuQmCC") center/contain no-repeat;
}}
.gf-pro-banner {{
    background: linear-gradient(135deg, #001a44 0%, #003478 55%, #08489c 100%);
    border: 1px solid rgba(255,255,255,0.22); border-radius: 14px;
    padding: 16px 22px; margin-bottom: 14px; color: #fff;
    box-shadow: 0 8px 24px rgba(0, 26, 68, 0.25);
}}
.gf-top-row {{
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;
    gap: 14px; border-bottom: 1px solid rgba(255,255,255,0.18); padding-bottom: 12px; margin-bottom: 10px;
}}
.gf-rep-row {{ display: flex; align-items: center; gap: 10px; font-size: 14px; color: #e2e8f0; }}
</style>
<div class="gf-pro-banner">
    <div class="gf-top-row">
        <div style="display:flex;align-items:center;gap:16px;">
            <img src="data:image/png;base64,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" style="height:56px;width:auto;filter:brightness(0) invert(1) drop-shadow(0 2px 6px rgba(0,0,0,0.4));" />
            <div>
                <div style="font-size:21px;font-weight:800;letter-spacing:0.6px;line-height:1.15;">GENERATIONS FORD</div>
                <div style="font-size:12px;color:#93c5fd;font-weight:600;letter-spacing:1.2px;">TOP SALES COMMAND CENTER · HURRICANE, WV</div>
            </div>
        </div>
        <div style="background:rgba(255,255,255,0.12);padding:5px 12px;border-radius:999px;font-size:12px;font-weight:700;color:#fde047;">
            🔥 WV's Only Authorized ROUSH Dealer
        </div>
    </div>
    <div class="gf-rep-row">
        {avatar_html(MY_AVATAR, 46)}
        <div><strong>{rep_name}</strong> ({rep_title}) &nbsp;•&nbsp; 📱 {cell_phone} &nbsp;•&nbsp; ☎️ {work_phone}</div>
    </div>
</div>
""", unsafe_allow_html=True)

nav_options = [
    "\U0001F464 Profile",
    "\u2705 Daily",
    "\U0001F698 Inventory",
    "\U0001F525 Posts",
    "\u2709\uFE0F Email/Text",
    "\U0001F916 Lenny",
    "\U0001F4D8 Objections/Playbook",
    "\U0001F9EE Desking",
    "\U0001F517 CRM",
    "\U0001F4AC Chat",
    "\U0001F4CA Salesboard",
] + (["\u26CF\uFE0F Deal Miner"] if CUR_USER == "bryce" else [])
active_nav = st.segmented_control("Navigation", nav_options, default=nav_options[1], label_visibility="collapsed", key="top_nav_bar") or nav_options[1]

from core.ui_theme import apply_ford_brand_theme
apply_ford_brand_theme(active_nav)

if active_nav == "\U0001F464 Profile":
    st.subheader("\U0001F464 My Sales Dashboard, QR Card & Settings")
    st.markdown("### 🚘 Generations Ford")
    st.caption("201 Orchard Park Rd • Hurricane, WV 25526")

    conn = sqlite3.connect(DB_PATH)
    lead_sold, total_gross = conn.execute("SELECT COUNT(*), COALESCE(SUM(gross), 0) FROM leads WHERE status='sold' AND owner_user=?", (CUR_USER,)).fetchone()
    sb_row = conn.execute("SELECT COALESCE(new_units, 0) + COALESCE(used_units, 0) FROM team_scoreboard WHERE LOWER(username)=LOWER(?)", (CUR_USER,)).fetchone()
    conn.close()

    sold_count = float(sb_row[0]) if sb_row is not None else float(lead_sold or 0)
    goal = float(get_setting("unit_goal") or 15)
    st.markdown(f"**Monthly Unit Goal:** `{sold_count:g} / {goal:g} Cars`")
    st.progress(min(sold_count / max(goal, 1), 1.0))
    if total_gross > 0:
        st.caption(f"Logged Total Gross: **${total_gross:,.0f}**")

    st.divider()

    rep_name = get_setting("rep_name")
    rep_title = get_setting("rep_title")
    work_phone = get_setting("work_phone")
    cell_phone = get_setting("cell_phone")
    rep_email = get_setting("email")

    st.markdown("**📲 Scan My Digital Business Card**")
    vcard = f"""BEGIN:VCARD
VERSION:3.0
N:{rep_name.split(" ", 1)[1] if " " in rep_name.strip() else ""};{rep_name.strip().split(" ")[0]};;;
FN:{rep_name}
ORG:Generations Ford
TITLE:{rep_title}
TEL;TYPE=CELL,VOICE:{cell_phone}
TEL;TYPE=WORK,VOICE:{work_phone}
EMAIL;TYPE=PREF,INTERNET:{rep_email}
ADR;TYPE=WORK:;;201 Orchard Park Road;Hurricane;WV;25526;USA
END:VCARD"""

    if "cached_qr_bytes" not in st.session_state:
        qr = qrcode.QRCode(box_size=4, border=2)
        qr.add_data(vcard)
        qr.make(fit=True)
        img_qr = qr.make_image(fill_color="#00274C", back_color="white")
        buf = BytesIO()
        img_qr.save(buf, format="PNG")
        st.session_state["cached_qr_bytes"] = buf.getvalue()
    st.image(st.session_state["cached_qr_bytes"], width=175)
    st.download_button("⬇️ Download Contact (.vcf)", data=vcard, file_name=f"{rep_name.replace(' ', '_')}_Generations_Ford.vcf", mime="text/vcard", use_container_width=True)

    st.divider()

    if CUR_USER == "bryce":
        with st.expander("\U0001F6E1\uFE0F Virtual IT Watchdog & System Health (Bryce Only)", expanded=False):
            from core.ui_telemetry import render_telemetry_dashboard
            render_telemetry_dashboard()
            _base = os.path.dirname(os.path.abspath(__file__))
            _log_f = os.path.join(_base, "virtual_it.log")
            _bk_dir = os.path.join(_base, "db_backups")
            _inv_f = os.path.join(_base, "inv_cache.json")
            c1, c2, c3 = st.columns(3)
            c1.metric("DB Size", f"{os.path.getsize(DB_PATH) / 1024:.1f} KB" if os.path.exists(DB_PATH) else "N/A")
            _bks = sorted(os.listdir(_bk_dir)) if os.path.exists(_bk_dir) else []
            c2.metric("Hourly Backups", len(_bks), _bks[-1] if _bks else "Pending")
            if os.path.exists(_inv_f):
                import time as _t
                _age_m = int((_t.time() - os.path.getmtime(_inv_f)) / 60)
                c3.metric("Inventory Cache", "Healthy", f"{_age_m}m ago")
            else:
                c3.metric("Inventory Cache", "Live Sync", "Ready")
            if os.path.exists(_log_f):
                with open(_log_f, "r", encoding="utf-8", errors="ignore") as _lf:
                    _recent = "".join(_lf.readlines()[-25:])
                st.code(_recent or "No events logged yet.", language="text")

    if CUR_ROLE == "Admin" or CUR_USER == "bryce":
        with st.expander("👑 Creator Admin: Manage Team Roles"):
            conn = sqlite3.connect(DB_PATH)
            u_rows = conn.execute("SELECT username, full_name, role FROM users ORDER BY full_name").fetchall()
            conn.close()
            u_map = {f"{fn} (@{un}) [{rl}]": un for un, fn, rl in u_rows}
            if len(u_map) == 1:
                st.caption("ℹ️ Only your account is registered so far. Once coworkers sign up, they will appear in the dropdown below.")
            pick_u = st.selectbox("Select Employee", list(u_map.keys()), key="adm_u")
            pick_r = st.selectbox("Assign Role", ["Sales", "Sales Manager", "Finance", "GM", "Admin"], key="adm_r")
            if st.button("Update Role", use_container_width=True):
                conn = sqlite3.connect(DB_PATH)
                conn.execute("UPDATE users SET role=?, title=? WHERE username=?", (pick_r, "Sales Consultant" if pick_r in ("Sales", "Admin") else pick_r, u_map[pick_u]))
                conn.commit()
                conn.close()
                st.success("Role updated!")
                st.rerun()
            st.divider()
            st.markdown("**🔑 Reset Employee Password**")
            rst_u = st.selectbox("Select User to Reset Password", list(u_map.keys()), key="adm_rst_u")
            rst_pw = st.text_input("New Temp Password", type="password", key="adm_rst_pw")
            if st.button("Reset Password", use_container_width=True) and rst_pw.strip():
                conn = sqlite3.connect(DB_PATH)
                conn.execute("UPDATE users SET password_hash=? WHERE username=?", (hash_pw(rst_pw), u_map[rst_u]))
                conn.commit()
                conn.close()
                st.success(f"✅ Password reset for {rst_u}!")
            st.divider()
            st.markdown("**➕ Add New Employee**")
            new_fn = st.text_input("Full Name", placeholder="Landon Smith", key="adm_new_fn")
            new_un = st.text_input("Username (login ID)", placeholder="landon", key="adm_new_un")
            new_rl = st.selectbox("Role", ["Sales", "Sales Manager", "Finance", "GM", "Admin"], key="adm_new_rl")
            new_pw = st.text_input("Temp Password", type="password", placeholder="Welcome123", key="adm_new_pw")
            if st.button("➕ Create Employee Account", use_container_width=True, key="adm_btn_add"):
                u_clean = new_un.strip().lower().replace(" ", "")
                f_clean = new_fn.strip()
                if not u_clean or not f_clean or not new_pw.strip():
                    st.error("Enter Full Name, Username, and Temp Password.")
                else:
                    conn = sqlite3.connect(DB_PATH)
                    exists = conn.execute("SELECT 1 FROM users WHERE username=?", (u_clean,)).fetchone()
                    if exists:
                        conn.close()
                        st.error(f"Username @{u_clean} already exists.")
                    else:
                        ttl = "Sales Consultant" if new_rl in ("Sales", "Admin") else new_rl
                        conn.execute("INSERT INTO users (username, password_hash, full_name, role, title) VALUES (?, ?, ?, ?, ?)", (u_clean, hash_pw(new_pw.strip()), f_clean, new_rl, ttl))
                        conn.commit()
                        conn.close()
                        st.success(f"✅ Added {f_clean} (@{u_clean}) as {new_rl}!")
                        st.rerun()
            st.divider()
            st.markdown("**🚫 Remove / Terminate Employee**")
            rem_candidates = {k: v for k, v in u_map.items() if v != "bryce"}
            if rem_candidates:
                rem_u = st.selectbox("Select User to Remove", list(rem_candidates.keys()), key="adm_rem_u")
                if st.button("🗑️ Permanently Remove User", use_container_width=True):
                    target_del = rem_candidates[rem_u]
                    conn = sqlite3.connect(DB_PATH)
                    conn.execute("DELETE FROM users WHERE username=?", (target_del,))
                    conn.execute("DELETE FROM pushed_pencils WHERE target_user=?", (target_del,))
                    conn.commit()
                    conn.close()
                    st.warning(f"Removed {rem_u} from the portal.")
                    st.rerun()
    if st.button("🚪 Sign Out (" + CUR_USER + ")", use_container_width=True):
        st.session_state.auth_user = None
        st.query_params.clear()
        st.rerun()
    with st.expander("⚙️ Rep Profile & Free AI Key"):
        new_name = st.text_input("Your Name", value=rep_name)
        new_title = st.text_input("Title", value=rep_title)
        new_cell = st.text_input("Cell Phone", value=cell_phone)
        new_work = st.text_input("Work Phone", value=work_phone)
        new_email = st.text_input("Outlook Email", value=rep_email)
        new_goal = st.number_input("Monthly Car Goal", min_value=1.0, max_value=100.0, value=float(goal), step=0.5)
        _c_sb = sqlite3.connect(DB_PATH)
        _sb_cur = _c_sb.execute("SELECT COALESCE(new_units, 0.0), COALESCE(used_units, 0.0) FROM team_scoreboard WHERE LOWER(username)=LOWER(?)", (CUR_USER,)).fetchone()
        _c_sb.close()
        _cur_new = float(_sb_cur[0]) if _sb_cur else 0.0
        _cur_used = float(_sb_cur[1]) if _sb_cur else 0.0
        sc1, sc2 = st.columns(2)
        my_new_units = sc1.number_input("My New Sold", min_value=0.0, max_value=100.0, value=_cur_new, step=0.5)
        my_used_units = sc2.number_input("My Used Sold", min_value=0.0, max_value=100.0, value=_cur_used, step=0.5)
        cur_idx = FORD_RIDES.index(MY_AVATAR) if MY_AVATAR in FORD_RIDES else 0
        new_ride = st.selectbox("My Ford Profile Ride", FORD_RIDES, index=cur_idx)
        new_key = st.text_input("Gemini API Key (Free at https://google.com)", value=get_setting("gemini_api_key"), type="password")
        if st.button("Save Settings", use_container_width=True):
            set_setting("rep_name", new_name)
            set_setting("rep_title", new_title)
            set_setting("cell_phone", new_cell)
            set_setting("work_phone", new_work)
            set_setting("email", new_email)
            set_setting("unit_goal", new_goal)
            conn = sqlite3.connect(DB_PATH)
            conn.execute("UPDATE users SET ford_avatar=? WHERE username=?", (new_ride, CUR_USER))
            _exists = conn.execute("SELECT id FROM team_scoreboard WHERE LOWER(username)=LOWER(?)", (CUR_USER,)).fetchone()
            if _exists:
                conn.execute("UPDATE team_scoreboard SET rep_name=?, goal=?, new_units=?, used_units=? WHERE id=?", (new_name, float(new_goal), float(my_new_units), float(my_used_units), _exists[0]))
            else:
                _mord = conn.execute("SELECT COALESCE(MAX(sort_order), -1) + 1 FROM team_scoreboard").fetchone()[0]
                conn.execute("INSERT INTO team_scoreboard (sort_order, username, rep_name, goal, new_units, used_units) VALUES (?, ?, ?, ?, ?, ?)", (_mord, CUR_USER, new_name, float(new_goal), float(my_new_units), float(my_used_units)))
            conn.commit()
            conn.close()
            set_setting("gemini_api_key", new_key)
            st.success("Saved!")
            st.rerun()
        st.divider()
        st.markdown("**🔑 Change My Password**")
        new_pw1 = st.text_input("New Password", type="password", key="self_pw1")
        new_pw2 = st.text_input("Confirm New Password", type="password", key="self_pw2")
        if st.button("Update My Password", use_container_width=True):
            if not new_pw1.strip():
                st.error("Enter a new password.")
            elif new_pw1 != new_pw2:
                st.error("Passwords do not match.")
            else:
                conn = sqlite3.connect(DB_PATH)
                conn.execute("UPDATE users SET password_hash=? WHERE username=?", (hash_pw(new_pw1), CUR_USER))
                conn.commit()
                conn.close()
                st.success("✅ Password updated!")


elif active_nav == "\u2705 Daily":
    st.subheader("✅ Daily Sales & Playbook Execution Checklist")
    st.caption("Your progress automatically saves locally on your Chromebook.")
    conn = sqlite3.connect(DB_PATH)
    df_tasks = pd.read_sql_query("SELECT * FROM checklist WHERE owner_user=?", conn, params=(CUR_USER,))
    conn.close()

    total_t = len(df_tasks)
    done_t = int(df_tasks["done"].sum()) if total_t > 0 else 0
    col_p1, col_p2, col_p3 = st.columns([3, 1, 1])
    with col_p1:
        st.progress(done_t / max(total_t, 1))
        st.write(f"**Completed Today:** {done_t} of {total_t} tasks ({int((done_t/max(total_t,1))*100)}%)")
    with col_p2:
        if st.button("🔄 Reset for New Day", use_container_width=True):
            conn = sqlite3.connect(DB_PATH)
            conn.execute("UPDATE checklist SET done=0 WHERE owner_user=?", (CUR_USER,))
            conn.commit()
            conn.close()
            st.rerun()
    with col_p3:
        if st.button("✔️ Mark All Done", use_container_width=True):
            conn = sqlite3.connect(DB_PATH)
            conn.execute("UPDATE checklist SET done=1 WHERE owner_user=?", (CUR_USER,))
            conn.commit()
            conn.close()
            st.rerun()

    st.divider()
    for cat in df_tasks["category"].unique():
        st.markdown(f"#### {cat}")
        for _, row in df_tasks[df_tasks["category"] == cat].iterrows():
            c1, c2 = st.columns([0.92, 0.08])
            with c1:
                checked = st.checkbox(row["task"], value=bool(row["done"]), key=f"chk_{row['id']}")
                if int(checked) != row["done"]:
                    conn = sqlite3.connect(DB_PATH)
                    conn.execute("UPDATE checklist SET done=? WHERE id=?", (int(checked), row["id"]))
                    conn.commit()
                    conn.close()
                    st.rerun()
            with c2:
                if st.button("🗑️", key=f"del_t_{row['id']}"):
                    conn = sqlite3.connect(DB_PATH)
                    conn.execute("DELETE FROM checklist WHERE id=?", (row["id"],))
                    conn.commit()
                    conn.close()
                    st.rerun()

    st.divider()
    with st.form("add_task_form", clear_on_submit=True):
        st.markdown("**➕ Add Custom Daily Task**")
        tc1, tc2, tc3 = st.columns([2, 4, 1])
        new_cat = tc1.selectbox("Section", ["Morning Playbook Drill (10-15 Min)", "Daily Floor & Marketing Non-Negotiables", "End-of-Day Lockout"])
        new_task_txt = tc2.text_input("Task description", placeholder="e.g., Follow up with John Doe on 2026 F-150 XLT")
        if tc3.form_submit_button("Add Task") and new_task_txt.strip():
            conn = sqlite3.connect(DB_PATH)
            conn.execute("INSERT INTO checklist (category, task, done, owner_user) VALUES (?, ?, 0, "" + CUR_USER + "")", (new_cat, new_task_txt.strip()))
            conn.commit()
            conn.close()
            st.rerun()

elif active_nav == "\U0001F698 Inventory":
    st.subheader("🚘 Generations Ford Live Inventory")
    inv_list, is_live = fetch_generations_inventory()
    inv_list = _merge_custom_vehicles(inv_list)
    ic1, ic2, ic3, ic4 = st.columns([2, 1.5, 1.5, 1])
    search_q = ic1.text_input("🔍 Search Model, Trim, Stock #, or Year", placeholder="F-150, Bronco, ROUSH, Shelby...")
    filter_type = ic2.selectbox("Category", ["All", "New", "Used", "ROUSH", "Shelby"])
    max_price = ic3.number_input("Max Price ($)", min_value=0, value=150000, step=5000)
    if ic4.button("🔄 Refresh Lot", use_container_width=True):
        st.cache_data.clear(); st.session_state.pop("ss_inv_data", None); st.session_state["force_lot_refresh"] = True
        st.rerun()

    if is_live:
        st.success("✅ Connected live to generationsford.com")
    else:
        st.info("ℹ️ Showing Generations Ford lot feed (click Refresh Lot anytime or open generationsford.com below).")
    st.link_button("🌐 Open generationsford.com in Chrome", "https://" + "https://generationsford.com")

    conn_cv = sqlite3.connect(DB_PATH)
    conn_cv.execute("CREATE TABLE IF NOT EXISTS custom_vehicles (url TEXT PRIMARY KEY, badge TEXT, data_json TEXT)")
    conn_cv.commit()
    with st.expander("➕ Add or Manage ROUSH / Shelby / Custom Links", expanded=False):
        ac1, ac2, ac3, ac4 = st.columns([2.6, 1.1, 1.1, 1])
        add_url = ac1.text_input("Vehicle URL", placeholder="https://generationsford.com...", key="add_v_url")
        add_badge = ac2.selectbox("Tag As", ["ROUSH", "Shelby", "New", "Used"], key="add_v_badge")
        add_price = ac3.number_input("Price Override ($)", min_value=0, value=0, step=500, key="add_v_price")
        if ac4.button("Add Vehicle", use_container_width=True, key="btn_add_v") and add_url.strip():
            import json
            from live_inv import _parse_vdp
            clean_u = add_url.strip().split("?")[0]
            parsed = _parse_vdp(clean_u) or {"stock": clean_u[-8:].upper(), "vin": "", "condition": "New", "badge": add_badge, "year": 2026, "make": "Ford", "model": add_badge + " Build", "trim": "", "price": 0, "miles": 0, "url": clean_u, "img": ""}
            parsed["badge"] = add_badge
            if add_price > 0: parsed["price"] = int(add_price)
            c_add = sqlite3.connect(DB_PATH)
            c_add.execute("INSERT OR REPLACE INTO custom_vehicles VALUES (?, ?, ?)", (clean_u, add_badge, json.dumps(parsed)))
            c_add.commit(); c_add.close(); st.rerun()
        c_ls = sqlite3.connect(DB_PATH)
        s_rows = c_ls.execute("SELECT url, badge, data_json FROM custom_vehicles").fetchall()
        c_ls.close()
        if s_rows:
            import json as _j2
            for r_u, r_b, r_js in s_rows:
                ro = _j2.loads(r_js)
                rc1, rc2 = st.columns([4, 1])
                rc1.write(f"**[{r_b}]** {ro.get('year')} {ro.get('model')} — #{ro.get('stock')} (${ro.get('price',0):,})")
                if rc2.button("🗑️ Remove", key=f"del_{r_u}"):
                    cd = sqlite3.connect(DB_PATH); cd.execute("DELETE FROM custom_vehicles WHERE url=?", (r_u,)); cd.commit(); cd.close(); st.rerun()
    filtered = []
    for v in inv_list:
        if filter_type != "All" and v["badge"].lower() != filter_type.lower() and v["condition"].lower() != filter_type.lower():
            continue
        if v["price"] > 0 and v["price"] > max_price:
            continue
        blob = f"{v['year']} {v['make']} {v['model']} {v['trim']} {v['stock']} {v['badge']}".lower()
        if search_q and search_q.lower() not in blob:
            continue
        filtered.append(v)

    page_size = 18
    total_pages = max(1, (len(filtered) + page_size - 1) // page_size)
    pg_c1, pg_c2 = st.columns([3, 1])
    pg_c1.write(f"Showing **{len(filtered)}** vehicles")
    inv_page = pg_c2.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1, key="inv_pg_sel") if total_pages > 1 else 1
    page_items = filtered[(inv_page - 1) * page_size : inv_page * page_size]
    cols = st.columns(3)
    for idx, v in enumerate(page_items):
        with cols[idx % 3]:
            with st.container(border=True):
                if v.get("img"):
                    st.markdown(f'<img src="{v["img"]}" loading="lazy" style="width:100%;height:175px;object-fit:cover;border-radius:6px;margin-bottom:8px;">', unsafe_allow_html=True)
                else:
                    st.info("Photo Coming Soon")
                st.markdown(f"**{v['year']} {v['make']} {v['model']}**")
                st.caption(f"{v['trim']} • Stock: `{v['stock']}` • `{v['badge']}`")
                st.markdown(f"### {'$' + format(v['price'], ',') if v['price'] > 0 else 'Call for Price'}")
                st.link_button("View on Website", v["url"], use_container_width=True)

elif active_nav == "\U0001F525 Posts":
    st.subheader("📣 Daily 2-Vehicle Auto-Spotlight & Safe Facebook Marketplace Poster")
    inv_list, _ = fetch_generations_inventory()
    fc1, fc2 = st.columns([3, 1])
    cat_pref = fc1.multiselect("Include Categories", ["New", "Used", "ROUSH", "Shelby"], default=["New", "Used", "ROUSH", "Shelby"])
    pool = [v for v in inv_list if v["badge"] in cat_pref or v["condition"] in cat_pref] or inv_list

    if "fb_seed" not in st.session_state:
        st.session_state.fb_seed = int(date.today().strftime("%Y%m%d"))
    if fc2.button("🎲 Reroll 2 Vehicles", use_container_width=True):
        st.session_state.fb_seed = random.randint(1, 999999)

    picks = random.Random(st.session_state.fb_seed).sample(pool, min(2, len(pool)))
    fb_cols = st.columns(2)
    from fb_writer import make_human_post
    for i, car in enumerate(picks):
        with fb_cols[i]:
            with st.container(border=True):
                st.markdown(f"### Spot #{i+1}: {car['year']} {car['make']} {car['model']}")
                if car.get("img"):
                    st.image(car["img"], use_container_width=True)
                else:
                    st.info("📷 Photo Coming Soon")
                do_ai = st.button(f"✨ Rewrite Post #{i+1} (Person-to-Person)", key=f"ai_fb_{i}", use_container_width=True)
                fb_title, fb_desc = make_human_post(car, i, rep_name, cell_phone, ask_sales_ai, do_ai)
                st.session_state[f"fbt_{i}"] = fb_title
                st.session_state[f"fbd_{i}"] = fb_desc
                st.text_input(f"Marketplace Title #{i+1} (Click & Ctrl+C)", value=fb_title, key=f"fbt_{i}")
                st.text_area(f"Marketplace Description #{i+1} (Click & Ctrl+C)", value=fb_desc, height=220, key=f"fbd_{i}")
                b1, b2, b3 = st.columns(3)
                try:
                    img_bytes = requests.get(car["img"], timeout=5).content
                    b1.download_button("⬇️ Save Photo", data=img_bytes, file_name=f"{car['stock']}_{car['year']}.jpg", mime="image/jpeg", use_container_width=True, key=f"dl_{i}")
                except Exception:
                    b1.link_button("🖼️ Open Photo", car.get("img") or "https://generationsford.com", use_container_width=True)
                b2.link_button("🚗 FB Marketplace", "https://facebook.com", use_container_width=True)
                b3.link_button("📘 Facebook Feed", "https://facebook.com", use_container_width=True)


    if CUR_USER == "bryce":
        st.divider()
        st.markdown("#### \U0001F680 Auto-Post Today's Vehicles to Facebook Feed & Marketplace (Bryce)")
        from fb_autopost import FB_PROFILE_DIR, post_vehicle_to_fb_feed, post_vehicle_to_marketplace
        from deal_miner import launch_fb_login_window
        if not os.path.exists(FB_PROFILE_DIR):
            if st.button("\U0001F510 Connect Facebook Login Once (Required for Auto-Post)", key="posts_fb_connect"):
                launch_fb_login_window()
                st.rerun()
        else:
            ap_inv, _ = fetch_generations_inventory()
            if ap_inv:
                ap_c1, ap_c2 = st.columns([2.5, 1])
                ap_veh = ap_c1.selectbox(
                    "Select Vehicle to Auto-Post",
                    ap_inv,
                    format_func=lambda x: f"[{x.get('badge','Lot')}] {x.get('year')} {x.get('model')} {x.get('trim')} (#{x.get('stock')})",
                    key="ap_veh_sel"
                )
                auto_pub = ap_c2.checkbox("Auto-Click Publish", value=True, key="ap_auto_pub")
                ap_cap = st.text_area(
                    "Post & Marketplace Description",
                    value=f"FRESH ON THE LOT AT GENERATIONS FORD! {ap_veh.get('year')} Ford {ap_veh.get('model')} {ap_veh.get('trim')} (Stock #{ap_veh.get('stock')}). Available right now off I-64 Exit 34 in Hurricane, WV! Call or text Bryce direct at 681-775-1041 for OTD numbers or to schedule your VIP test drive!",
                    height=95,
                    key="ap_cap_txt"
                )
                b_feed, b_mkt, b_both = st.columns(3)
                if b_feed.button("\U0001F4D8 Auto-Post to FB Feed / Page", use_container_width=True, key="btn_ap_feed"):
                    with st.spinner("Posting vehicle & photo to Facebook Feed..."):
                        ok, msg = post_vehicle_to_fb_feed(ap_cap, ap_veh.get("img", ""), auto_submit=auto_pub)
                        st.success(msg) if ok else st.error(msg)
                if b_mkt.button("\U0001F3F7\uFE0F Auto-Post to FB Marketplace", use_container_width=True, key="btn_ap_mkt"):
                    with st.spinner("Listing vehicle on Facebook Marketplace..."):
                        ok, msg = post_vehicle_to_marketplace(ap_veh, ap_cap, auto_submit=auto_pub)
                        st.success(msg) if ok else st.error(msg)
                if b_both.button("\U0001F525 Auto-Post to BOTH (Feed + Marketplace)", use_container_width=True, key="btn_ap_both"):
                    with st.spinner("Publishing to Facebook Feed & Marketplace..."):
                        ok1, m1 = post_vehicle_to_fb_feed(ap_cap, ap_veh.get("img", ""), auto_submit=auto_pub)
                        ok2, m2 = post_vehicle_to_marketplace(ap_veh, ap_cap, auto_submit=auto_pub)
                        st.info(f"Feed: {m1} | Marketplace: {m2}")

elif active_nav == "\u2709\uFE0F Email/Text":
    st.subheader("📧 Outlook Web Email Drafter & 💬 Natural Text Rewriter")
    col_email, col_text = st.columns(2)
    with col_email:
        st.markdown("#### 📨 Outlook Email Generator (1-Click Launch)")
        cust_email = st.text_input("Customer Email Address", placeholder="customer@email.com")
        cust_name = st.text_input("Customer First Name", placeholder="Mike")
        veh_interest = st.text_input("Vehicle of Interest", placeholder="2026 Ford F-150 XLT 4WD")
        scenario = st.selectbox("Email Template / Scenario", [
            "Day 0 – Same-Day Visit / Digital Lead Follow-Up",
            "Day 1 – Comparable Options & Availability Update",
            "Day 3 – New Value / Incentive or Trade Shift",
            "Custom Reply (Paste Customer's Email Below)"
        ])
        incoming_msg = st.text_area("Customer's Email or Specific Details (Optional)", height=100)
        if st.button("✨ Generate Email Draft", use_container_width=True):
            cname = cust_name.strip() or "there"
            veh = veh_interest.strip() or "the vehicle you inquired about"
            if "Day 0" in scenario:
                subj = f"Quick follow-up on the {veh} – Generations Ford"
                body = f"Hi {cname},\n\nThanks again for reaching out today. I wanted to make sure you have everything you need on the {veh}—it is available here at Generations Ford in Hurricane, and I have the transparent out-the-door numbers ready whenever you'd like to look them over.\n\nJust reply here or call/text my cell directly at {cell_phone}.\n\nTalk soon,\n{rep_name}\n{rep_title} | Generations Ford\nCell: {cell_phone} | Work: {work_phone}"
            elif "Day 1" in scenario:
                subj = f"Update on the {veh} + comparable options – Generations Ford"
                body = f"Hi {cname},\n\nQuick update—we still have the {veh} on the lot at Exit 34, and I pulled two comparable options in case you want to see a range of equipment and payments. Free for a quick 2-minute call today, or prefer I text the numbers over?\n\nBest,\n{rep_name}\n{rep_title} | Generations Ford\nCell: {cell_phone}"
            elif "Day 3" in scenario:
                subj = f"Quick update on {veh} numbers – Generations Ford"
                body = f"Hi {cname},\n\nWanted to share a quick update on the {veh}—we had a shift in current incentives and trade-in values that could work in your favor compared to earlier this week. Worth a quick 2-minute chat? Reply or text me at {cell_phone}.\n\nBest,\n{rep_name}\n{rep_title} | Generations Ford\nCell: {cell_phone}"
            else:
                fb_body = f"Hi {cname},\n\nThanks for reaching out about the {veh}. I checked our lot here at Generations Ford and would be glad to get you exact out-the-door pricing and trade numbers with no runaround. When is a good time for a quick call, or feel free to text me at {cell_phone}.\n\nBest,\n{rep_name}\n{rep_title} | Generations Ford\nCell: {cell_phone}"
                body = ask_sales_ai(f"Write a concise, friendly car sales email reply from {rep_name} ({rep_title} at Generations Ford, Hurricane WV, Cell {cell_phone}) to {cname} about {veh}. Customer notes: {incoming_msg}. Output ONLY email body.", fallback_text=fb_body)
                subj = f"Re: {veh} – Generations Ford"
            st.session_state.draft_subj = subj
            st.session_state.draft_body = body

        final_subj = st.text_input("Subject Line", value=st.session_state.get("draft_subj", ""))
        final_body = st.text_area("Email Body (Edit anytime)", value=st.session_state.get("draft_body", ""), height=200)
        if final_body:
            o365 = "https://office.com?" + f"to={urllib.parse.quote(cust_email)}&subject={urllib.parse.quote(final_subj)}&body={urllib.parse.quote(final_body)}"
            olive = "https://live.com?" + f"to={urllib.parse.quote(cust_email)}&subject={urllib.parse.quote(final_subj)}&body={urllib.parse.quote(final_body)}"
            oc1, oc2 = st.columns(2)
            oc1.link_button("📤 Open in Outlook 365 (Work)", o365, use_container_width=True)
            oc2.link_button("📨 Open in Outlook.com", olive, use_container_width=True)

    with col_text:
        st.markdown("#### 💬 Natural Customer Text Rewriter")
        st.caption("Turns rough notes into a natural text that looks typed by a real person.")
        raw_sms = st.text_area("What do you want to say?", height=120, placeholder="e.g., tell sarah the bronco badlands is gassed up and ask if she still wants to swing by at 430")
        sms_vibe = st.selectbox("Text Style", ["Casual & Friendly", "Short & Direct", "Playbook Be-Back / Value-Add"])
        if st.button("✍️ Rewrite as Natural Text", use_container_width=True) and raw_sms.strip():
            fb_sms = f"Hey! {rep_name} over at Generations Ford. {raw_sms.strip()} Let me know what works best for you."
            st.session_state.sms_result = ask_sales_ai(f"Rewrite these rough notes into a short, natural text message from car salesman {rep_name} at Generations Ford in Hurricane WV. Must look naturally typed by a human on a phone (1-3 short sentences, casual, warm, no buzzwords, no em-dashes). Style: {sms_vibe}. Notes: {raw_sms}. Output ONLY the text message.", fallback_text=fb_sms)
        if st.session_state.get("sms_result"):
            st.text_area("Ready-to-Send Text (Select & Copy)", value=st.session_state.sms_result, height=130)
        st.divider()
        st.markdown("**⚡ Quick One-Tap Playbook Texts**")
        qt = st.selectbox("Pick a quick script:", ["Day 0 Post-Visit", "Be-Back (Visited, Didn't Buy)", "72-Hour Post-Sale & Referral"])
        if qt == "Day 0 Post-Visit":
            st.code(f"Hey [Name], {rep_name} from Generations Ford. Really enjoyed meeting you today. That [Vehicle] is still here and I pulled the numbers we talked about. Any questions pop up after you left? Happy to answer by text.", language=None)
        elif qt == "Be-Back (Visited, Didn't Buy)":
            st.code(f"Hey [Name], {rep_name} from Generations Ford. You spent good time with the [Vehicle] yesterday. Anything I can clarify or adjust on the numbers to make it work for you?", language=None)
        else:
            st.code(f"Hey [Name]! {rep_name} from Generations Ford. Just checking in to make sure everything is going smooth with the new [Vehicle]. Any questions on features or service? Also if you know anyone looking, I'd really appreciate the referral!", language=None)
    st.divider()
    st.subheader("📱 Automotive Social Media Assistant & Compliance Scanner")
    sc1, sc2 = st.columns(2)
    with sc1:
        st.success("### ✅ DO'S (Builds Leads & Trust)")
        st.markdown("""
        * **60-Second Walkaround Videos:** Hook viewers in 3 seconds, show interior, cold start exhaust, and window sticker highlights.
        * **Delivery Day Photos:** Snap a photo with happy buyers next to their new Ford and tag them (with permission).
        * **Highlight WV Relevance:** Mention 4WD, towing, heated seats, and fast local service at I-64 Exit 34.
        * **Reply Naturally in Comments:** Comment *"Just sent you a message!"* instead of pasting links.
        """)
    with sc2:
        st.error("### 🚫 DON'TS (Avoid Bans & FTC Flags)")
        st.markdown("""
        * **NEVER Post Fake Prices ($1) or Incomplete Payments:** Violates FTC rules and triggers FB Marketplace bans.
        * **NEVER Guarantee Credit:** Avoid *"Everyone approved!"*—say *"Flexible financing with multiple WV lenders."*
        * **NEVER Spam Identical Copy:** Rotate wording daily using Tab 3 so Facebook doesn't shadowban your account.
        * **NEVER Show Customer Paperwork/Personal Info** in background photos.
        """)
    st.divider()
    st.markdown("#### 🛡️ Check My Post Before Publishing")
    draft_post = st.text_area("Paste your Facebook / Instagram / TikTok caption here:", placeholder="e.g., 2026 F-150 XLT 4WD! Only $399/mo everyone approved!")
    if st.button("🔍 Scan Post & Improve Hook", use_container_width=True) and draft_post.strip():
        fb_scan = "**Compliance Check:**\n- Ensure any monthly payment includes term, down payment, and WAC disclosure.\n- Swap 'Everyone Approved' for 'Flexible financing options with multiple WV lenders.'\n- End with a clear CTA and your direct cell (`681-775-1041`)."
        st.markdown(ask_sales_ai(f"Review this car salesperson social post for FTC/Meta compliance and engagement. Rep: {rep_name}, Generations Ford, Cell {cell_phone}. Post:\n{draft_post}", fallback_text=fb_scan))

elif active_nav == "\U0001F916 Lenny":
    st.subheader("🤖 Personal AI Sales Coach & Deal Strategist")
    with st.expander("🔥 ROUSH & Shelby Quick-Spec Cheat Sheet (Click to Expand)"):
        rc1, rc2 = st.columns(2)
        with rc1:
            st.markdown("""
            **ROUSH F-150 & Super Duty (WV's Only Authorized Dealer):**
            * **Exclusivity:** No other dealership in West Virginia can sell new factory-authorized ROUSH trucks.
            * **Suspension & Stance:** ROUSH/Fox 2.0 Performance Suspension leveled stance engineered for WV mountain roads.
            * **Exhaust & Sound:** ROUSH active/dual-tip performance exhaust system.
            * **Warranty:** 3-year/36,000-mile limited powertrain warranty alongside Ford's factory coverage.
            """)
        with rc2:
            st.markdown("""
            **Shelby & Performance Selling Angles:**
            * **Collector & Resale Value:** Serialized registry vehicles hold dramatically stronger resale value.
            * **Turnkey Financing:** Finance the entire performance build into one auto loan.
            * **Local Service:** Serviced right here at I-64 Exit 34 by certified Ford techs.
            """)

    if "coach_messages" not in st.session_state:
        st.session_state.coach_messages = [{"role": "assistant", "content": f"Hey {rep_name.split()[0]}! Ready to help you dominate the floor at Generations Ford. Ask me how to handle a tough objection, close a trade-in gap, role-play a call, or pitch a ROUSH truck."}]

    for m in st.session_state.coach_messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    user_q = st.chat_input("Ask your sales coach (e.g., 'Customer says Carvana offered $2k more, what do I say?')")
    if user_q:
        st.session_state.coach_messages.append({"role": "user", "content": user_q})
        with st.chat_message("user"):
            st.markdown(user_q)
        sys_p = f"You are an elite automotive retail sales coach advising {rep_name}, Sales Consultant at Generations Ford in Hurricane, WV (I-64 Exit 34). Generations Ford is WV's ONLY authorized ROUSH dealer. WV has 6% sales tax with full trade-in tax credit. Always use Acknowledge -> Clarify -> Respond -> Advance. Keep answers punchy and word-for-word usable."
        fb_coach = "**Playbook Response (Acknowledge → Clarify → Respond → Advance):**\n1. **Acknowledge:** \"I hear you—and it's smart to check every angle.\"\n2. **Clarify:** \"Is that the only thing holding us back from wrapping this up today?\"\n3. **Respond:** \"Remember, in West Virginia trading in saves you 6% state sales tax on the full trade value—plus we handle the payoff and title right here at Exit 34.\"\n4. **Advance:** \"If I can get our net difference within striking distance so you keep that tax savings, are you ready to take it home today?\""
        reply = ask_sales_ai(user_q, system_instruction=sys_p, fallback_text=fb_coach)
        st.session_state.coach_messages.append({"role": "assistant", "content": reply})
        with st.chat_message("assistant"):
            st.markdown(reply)

elif active_nav == "\U0001F4D8 Objections/Playbook":
    st.subheader("📖 Generations Ford Playbook & Live Call Screen-Share")
    mode = st.radio("Select View:", ["📞 Live Call Objection & Word-Track Mode", "📑 Full Playbook Quick-Reference"], horizontal=True)
    if "Live Call" in mode:
        st.info("💡 **On the phone with a customer?** Click what they just said to pop up your 4-step response.")
        sel_obj = st.selectbox("Customer Objection / Scenario:", list(OBJECTIONS.keys()))
        od = OBJECTIONS[sel_obj]
        st.markdown(f'<div class="call-card"><p><strong>1️⃣ ACKNOWLEDGE:</strong> {od["Acknowledge"]}</p><p><strong>2️⃣ CLARIFY:</strong> {od["Clarify"]}</p><p><strong>3️⃣ RESPOND:</strong> {od["Respond"]}</p><p style="margin-bottom:0;"><strong>4️⃣ ADVANCE:</strong> {od["Advance"]}</p></div>', unsafe_allow_html=True)
        st.markdown("#### 🎯 6 Standard Qualifying Questions")
        st.markdown("""
        1. *What's most important to you in the next vehicle – reliability, capability for work/hunting, fuel economy, or something else?*
        2. *Are you looking new, used, or open to either if the numbers work?*
        3. *Do you have a trade, or will this be an additional vehicle?*
        4. *What's a comfortable monthly payment range for you, or are you more focused on total price?*
        5. *Timeline-wise – are you looking to move in the next few days, or still researching?*
        6. *Any must-have features for West Virginia roads or weather (4WD, ground clearance, towing)?*
        """)
    else:
        p1, p2 = st.columns(2)
        with p1:
            st.markdown("#### 🏔️ West Virginia Talking Points")
            for pt in WV_TALKING_POINTS:
                st.markdown(f"- {pt}")
            st.markdown("#### 🤝 Closing Scripts")
            st.markdown("""
            * **Assumptive:** *"The vehicle is ready to go. Do you want to take it home on your insurance or do you need us to help with that today?"*
            * **Alternative Choice:** *"Would you rather take it with the extended coverage, or keep it simpler and just do the factory warranty for now?"*
            * **Summary Close:** *"So we’ve got the vehicle at the numbers we worked, your trade handled, and delivery can happen today or tomorrow. Does that feel like the right move?"*
            * **Urgency:** *"This one is priced where it is because of current incentives. Once it’s gone, the next comparable unit will likely be higher. Want to lock it in while it’s here?"*
            """)
        with p2:
            st.markdown("#### 💬 Instant Messenger / Chat Replies")
            st.markdown(f"""
            * **Greeting:** *"Hey! Welcome to Generations Ford. I’m working with {rep_name}. Are you looking for a truck, SUV, ROUSH, or something specific today?"*
            * **Price / Payment:** *"I can help get you solid numbers. To give accurate OTD pricing and payment options, it helps to know the vehicle and whether you have a trade. Want {rep_name} to text or call you?"*
            * **Trade-In:** *"We take trades every day—plus in WV your trade saves 6% sales tax. Share year, make, model, and miles and {rep_name} can get you a solid ballpark."*
            """)

elif active_nav == "\U0001F9EE Desking":
    st.subheader("🧮 Generations Ford Desking & Four-Square Pencil")
    st.caption(f"Logged in as: **{rep_name}** • Role: **{CUR_ROLE}**")

    _picked_terms = st.pills("Click Terms to Add/Remove on Worksheet (Pick 1 to 5)", [24, 36, 48, 60, 66, 72, 75, 80, 84], selection_mode="multi", default=[60, 72, 84], key="gf_desk_terms")
    if len(_picked_terms) > 5:
        st.warning("Max 5 term columns shown at once.")
        _picked_terms = _picked_terms[:5]
    desk_terms = sorted(_picked_terms) if _picked_terms else [72]
    def render_gf_worksheet(cust_name, sales_rep, veh_title, msrp_v, sell_v, trade_a, trade_p, gov_v, doc_v, rate_v, wv_cred, tiers_str, notes_txt="", pushed_meta=""):
        tiers = [int(x.strip().replace("$","").replace(",","")) for x in str(tiers_str).split(",") if x.strip().replace("$","").replace(",","").isdigit()] or [5000, 10000, 15000]
        base_down = tiers[0]
        total_tax = max(sell_v - (trade_a if wv_cred else 0), 0) * 0.06
        net_trade = trade_a - trade_p
        amt_fin_base = max(sell_v + total_tax + gov_v + doc_v - net_trade - base_down, 0)
        rows_html = ""
        for idx_d, d_amt in enumerate(tiers):
            af = max(sell_v + total_tax + gov_v + doc_v - net_trade - d_amt, 0)
            cells = ""
            for term in desk_terms:
                mr = (rate_v / 100) / 12
                pmt = (af / term) if mr == 0 else af * (mr * (1 + mr) ** term) / ((1 + mr) ** term - 1)
                low_p, high_p = max(int(pmt - 10), 0), int(pmt + 10)
                hi_bg = "background:#CBD5E1;font-weight:800;" if (idx_d == 0 and term == max(desk_terms)) else "font-weight:700;"
                cells += f'<td style="border:1px solid #64748B;padding:10px;text-align:center;font-size:1.05rem;{hi_bg}">${low_p:,} - ${high_p:,}</td>'
            rows_html += f'<tr><td style="border:1px solid #64748B;padding:10px;text-align:center;font-weight:700;background:#E2E8F0;">${d_amt:,}</td>{cells}</tr>'
        trade_row = f'<tr><td style="border:1px solid #64748B;padding:6px 10px;font-weight:600;">Net Trade Equity</td><td style="border:1px solid #64748B;padding:6px 10px;text-align:right;font-weight:700;">${net_trade:,.2f}</td></tr>' if (trade_a > 0 or trade_p > 0) else ""
        note_banner = f'<div style="background:#FEF3C7;border-left:4px solid #D97706;padding:8px 12px;margin-top:8px;font-size:0.92rem;"><strong>Desk Note:</strong> {notes_txt}</div>' if notes_txt else ""
        sheet_html = f"""<div style="background:#F8FAFC;border:2px solid #334155;border-radius:8px;padding:16px;color:#0F172A;margin-bottom:14px;">
            <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #00274C;padding-bottom:8px;margin-bottom:10px;">
                <div><span style="font-size:1.25rem;font-weight:900;color:#00274C;">GENERATIONS FORD</span> <span style="font-size:0.8rem;color:#475569;">HURRICANE, WV • I-64 EXIT 34</span></div>
                <div style="text-align:right;font-size:0.9rem;"><strong>Customer:</strong> {cust_name} &nbsp;|&nbsp; <strong>Salesperson:</strong> {sales_rep}<br><span style="color:#64748B;font-size:0.8rem;">{pushed_meta}</span></div>
            </div>
            <div style="font-size:1.15rem;font-weight:800;margin-bottom:10px;color:#1E293B;">🚘 {veh_title}</div>
            <div style="display:flex;gap:14px;flex-wrap:wrap;">
                <div style="flex:1.5;min-width:340px;">
                    <table style="width:100%;border-collapse:collapse;background:#FFFFFF;">
                        <thead>
                            <tr style="background:#CBD5E1;color:#0F172A;"><th style="border:1px solid #64748B;padding:10px;">Purchase</th>{"".join([f'<th style="border:1px solid #64748B;padding:10px;">{t} Months</th>' for t in desk_terms])}</tr>
                            <tr style="background:#E2E8F0;font-size:0.82rem;color:#334155;"><th style="border:1px solid #64748B;padding:4px;">$ Down</th>{"".join(['<th style="border:1px solid #64748B;padding:4px;">Est. $/Monthly</th>' for _ in desk_terms])}</tr>
                        </thead><tbody>{rows_html}</tbody>
                    </table>
                </div>
                <div style="flex:1;min-width:240px;">
                    <table style="width:100%;border-collapse:collapse;background:#E2E8F0;font-size:0.95rem;">
                        <tr><td style="border:1px solid #64748B;padding:6px 10px;font-weight:600;">MSRP/Retail</td><td style="border:1px solid #64748B;padding:6px 10px;text-align:right;font-weight:700;">${msrp_v:,.2f}</td></tr>
                        <tr><td style="border:1px solid #64748B;padding:6px 10px;font-weight:600;">Selling Price</td><td style="border:1px solid #64748B;padding:6px 10px;text-align:right;font-weight:700;">${sell_v:,.2f}</td></tr>
                        {trade_row}
                        <tr><td style="border:1px solid #64748B;padding:6px 10px;font-weight:600;">Government Fee</td><td style="border:1px solid #64748B;padding:6px 10px;text-align:right;font-weight:700;">${gov_v:,.2f}</td></tr>
                        <tr><td style="border:1px solid #64748B;padding:6px 10px;font-weight:600;">Proc/Doc Fee</td><td style="border:1px solid #64748B;padding:6px 10px;text-align:right;font-weight:700;">${doc_v:,.2f}</td></tr>
                        <tr><td style="border:1px solid #64748B;padding:6px 10px;font-weight:600;">Total Taxes (6%)</td><td style="border:1px solid #64748B;padding:6px 10px;text-align:right;font-weight:700;">${total_tax:,.2f}</td></tr>
                        <tr><td style="border:1px solid #64748B;padding:6px 10px;font-weight:600;">Cash Down</td><td style="border:1px solid #64748B;padding:6px 10px;text-align:right;font-weight:700;">${base_down:,.2f}</td></tr>
                        <tr style="background:#CBD5E1;"><td style="border:1px solid #64748B;padding:8px 10px;font-weight:800;">Amount Financed</td><td style="border:1px solid #64748B;padding:8px 10px;text-align:right;font-weight:800;">${amt_fin_base:,.2f}</td></tr>
                    </table>
                </div>
            </div>{note_banner}
        </div>"""
        st.markdown("\n".join(line.strip() for line in sheet_html.splitlines() if line.strip()), unsafe_allow_html=True)
    if CUR_ROLE in ("Admin", "Sales Manager", "Finance", "GM") or CUR_USER == "bryce":
        st.success("🔓 **Desk Access Unlocked:** Configure the Four-Square Worksheet below and push it to your salesperson.")
        dc1, dc2, dc3 = st.columns(3)
        with dc1:
            msrp_in = st.number_input("MSRP / Retail ($)", min_value=1000, value=78940, step=500)
            sale_price = st.number_input("Selling Price ($)", min_value=1000, value=78940, step=500)
            down_tiers_in = st.text_input("3 Cash Down Tiers ($)", value="5000, 10000, 15000")
        with dc2:
            trade_allowance = st.number_input("Trade-In Allowance ($)", min_value=0, value=0, step=500)
            trade_payoff = st.number_input("Trade-In Payoff Owed ($)", min_value=0, value=0, step=500)
            apr = st.slider("Estimated APR (%)", min_value=0.0, max_value=24.9, value=6.99, step=0.25)
        with dc3:
            gov_fee_in = st.number_input("Government Fee ($)", min_value=0, value=124, step=10)
            doc_fees = st.number_input("Proc / Doc Fee ($)", min_value=0, value=575, step=25)
            wv_credit = st.checkbox("Apply WV 6% Trade-In Tax Credit", value=True)
        st.markdown("#### 👁️ Live Worksheet Preview")
        render_gf_worksheet("Preview Customer", rep_name, "Vehicle Preview", msrp_in, sale_price, trade_allowance, trade_payoff, gov_fee_in, doc_fees, apr, wv_credit, down_tiers_in)
        st.markdown("#### 📤 Push This Pencil Directly to a Salesperson")
        conn = sqlite3.connect(DB_PATH)
        reps = conn.execute("SELECT username, full_name FROM users ORDER BY full_name").fetchall()
        conn.close()
        rep_map = {f"{fn} (@{un})": (un, fn) for un, fn in reps}
        with st.form("push_pencil_form", clear_on_submit=True):
            pc1, pc2, pc3 = st.columns(3)
            target_rep_lbl = pc1.selectbox("Send to Salesperson *", list(rep_map.keys()))
            p_cust = pc2.text_input("Customer Name *", placeholder="e.g., Mike Johnson")
            p_veh = pc3.text_input("Vehicle / VIN / Stock # *", placeholder="e.g., 2027 Ford Super Duty F-250 SRW")
            p_notes = st.text_input("Desk Notes / Stips (Optional)")
            if st.form_submit_button("🚀 Push Four-Square Pencil to Salesperson", use_container_width=True) and p_cust.strip() and p_veh.strip():
                t_un, t_fn = rep_map[target_rep_lbl]
                first_down = int(str(down_tiers_in).split(",")[0].strip().replace("$","").replace(",","") or 5000)
                conn = sqlite3.connect(DB_PATH)
                conn.execute("DELETE FROM pushed_pencils WHERE target_user=? AND LOWER(TRIM(customer_name)) != LOWER(TRIM(?))", (t_un, p_cust.strip()))
                conn.execute("INSERT INTO pushed_pencils (target_user, pushed_by, customer_name, vehicle, sale_price, trade_allowance, trade_payoff, cash_down, doc_fees, apr, wv_credit, manager_notes, pushed_at, msrp, gov_fee, down_tiers) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                             (t_un, f"{rep_name} ({CUR_ROLE})", p_cust.strip(), p_veh.strip(), sale_price, trade_allowance, trade_payoff, first_down, doc_fees, apr, int(wv_credit), p_notes.strip(), datetime.now().strftime("%b %d, %I:%M %p"), msrp_in, gov_fee_in, down_tiers_in))
                conn.commit()
                conn.close()
                st.success(f"✅ Four-Square Pencil pushed to {target_rep_lbl}!")
    else:
        st.info("🔒 **Sales View:** Desking is restricted to Sales Managers & Finance. Any pencil pushed to you appears live below.")

    st.divider()
    st.markdown("#### 📋 Active Customer Pencil Worksheet (Auto-Updates Every 3 Seconds)")
    @st.fragment(run_every=3)
    def show_pushed_pencils():
        conn = sqlite3.connect(DB_PATH)
        u_names = dict(conn.execute("SELECT username, full_name FROM users").fetchall())
        if CUR_ROLE in ("Admin", "Sales Manager", "Finance", "GM") or CUR_USER == "bryce":
            rows = conn.execute("SELECT id, target_user, pushed_by, customer_name, vehicle, sale_price, trade_allowance, trade_payoff, cash_down, doc_fees, apr, wv_credit, manager_notes, pushed_at, msrp, gov_fee, down_tiers FROM pushed_pencils ORDER BY id DESC LIMIT 50").fetchall()
        else:
            rows = conn.execute("SELECT id, target_user, pushed_by, customer_name, vehicle, sale_price, trade_allowance, trade_payoff, cash_down, doc_fees, apr, wv_credit, manager_notes, pushed_at, msrp, gov_fee, down_tiers FROM pushed_pencils WHERE target_user=? ORDER BY id DESC LIMIT 50", (CUR_USER,)).fetchall()
        conn.close()
        if not rows:
            st.caption("No pencils pushed yet.")
            return
        for r in rows:
            pid, t_user, p_by, c_name, veh, sp, ta, tp, cd, df, rate, wvc, notes, pat, msrp_v, gov_v, dt_str = r
            render_gf_worksheet(c_name, u_names.get(t_user, t_user), veh, msrp_v if (msrp_v and msrp_v > 0) else sp, sp, ta, tp, gov_v if gov_v is not None else 124.0, df, rate, wvc, dt_str if dt_str else f"{int(cd)},{int(cd)+5000},{int(cd)+10000}", notes, f"Pushed by {p_by} • {pat}")
    show_pushed_pencils()

elif active_nav == "\U0001F517 CRM":
    st.subheader("📊 VinSolutions Real-Time Bridge, Lead Scorer & Deal Tracker")

    # 1. Quick-Launch VinSolutions Portal Bar
    vl1, vl2, vl3 = st.columns(3)
    vl1.link_button("🚀 Open VinSolutions CRM", "https://vinsolutions.com", use_container_width=True)
    vl2.link_button("📋 VinSolutions Connect Login", "https://vinsolutions.com", use_container_width=True)
    vl3.link_button("🌐 Generations Ford Website", "https://generationsford.com", use_container_width=True)

    st.divider()

    # 2. 1-Click Sync from Manager/Finance Pushed Pencils -> CRM Note & Pipeline
    conn = sqlite3.connect(DB_PATH)
    recent_pencils = conn.execute("SELECT id, pushed_by, customer_name, vehicle, sale_price, trade_allowance, trade_payoff, cash_down, doc_fees, apr, wv_credit, manager_notes, pushed_at FROM pushed_pencils WHERE target_user=? ORDER BY id DESC LIMIT 5", (CUR_USER,)).fetchall()
    conn.close()

    if recent_pencils:
        with st.expander("⚡ 1-Click Sync Pushed Desk Pencil -> VinSolutions Note & Pipeline", expanded=True):
            p_opts = {f"{r[2]} — {r[3]} (Pushed {r[12]})": r for r in recent_pencils}
            sel_p_lbl = st.selectbox("Select Pushed Pencil:", list(p_opts.keys()), key="vs_sync_pick")
            pr = p_opts[sel_p_lbl]
            wv_t = max(pr[4] - (pr[5] if pr[10] else 0), 0) * 0.06
            amt_f = max(pr[4] + wv_t + pr[8] - (pr[5] - pr[6]) - pr[7], 0)
            mr = (pr[9] / 100) / 12
            pmt72 = (amt_f / 72) if mr == 0 else amt_f * (mr * (1 + mr) ** 72) / ((1 + mr) ** 72 - 1)
            vs_desk_note = f"[{datetime.now().strftime('%m/%d/%Y %I:%M %p')} - {rep_name}] DESK PENCIL PRESENTED ({pr[1]}): {pr[3]} | Price: ${pr[4]:,.0f} | Trade: ${pr[5]:,.0f} (Payoff: ${pr[6]:,.0f}) | Cash Down: ${pr[7]:,.0f} | Est 72mo: ${pmt72:,.2f}/mo | Notes: {pr[11] or 'None'} | NEXT STEP: Follow up on pencil."
            st.code(vs_desk_note, language=None)
            if st.button("➕ Log Customer to My Pipeline Board", key="sync_to_pipe"):
                conn = sqlite3.connect(DB_PATH)
                conn.execute("INSERT INTO leads (name, phone, email, vehicle, source, score, priority, status, next_action, notes, gross, created_at, owner_user) VALUES (?, '', '', ?, 'Desk Pencil', 85, 'HOT (<5m)', 'appointment', 'Follow up on desk pencil today', ?, 0, ?, ?)",
                             (pr[2], pr[3], vs_desk_note, datetime.now().strftime("%Y-%m-%d %H:%M"), CUR_USER))
                conn.commit()
                conn.close()
                st.success(f"Added {pr[2]} to your active pipeline!")
                st.rerun()

    vc1, vc2 = st.columns(2)
    with vc1:
        st.markdown("#### ➕ Log Lead / Deal (Playbook 0–100 Scorer)")
        with st.form("lead_form", clear_on_submit=True):
            l_name = st.text_input("Customer Name *")
            l_phone = st.text_input("Phone Number")
            l_email = st.text_input("Email")
            l_veh = st.text_input("Vehicle (e.g., 2026 F-150 XLT)")
            l_source = st.selectbox("Lead Source", ("Walk-In / Lot Up", "Phone Up", "Website Lead", "Facebook Marketplace", "Referral"))
            l_signals = st.multiselect("High-Intent Signals", (
                "Asked for OTD / Payment / Price (+15)",
                "Has a Trade-In (+10)",
                "Wants Appointment Today / This Week (+20)",
                "4WD / Truck / ROUSH Match (+10)",
                "Full Contact Info Provided (+10)"
            ))
            l_status = st.selectbox("Pipeline Stage", ("new", "contacted", "appointment", "sold", "nurture", "lost"))
            l_next = st.text_input("Mandatory Next Action & Date", value="Call/Text tomorrow 10am")
            l_gross = st.number_input("Deal Gross ($ - if sold)", min_value=0, value=0, step=100)
            l_notes = st.text_area("Notes")
            if st.form_submit_button("Save to Pipeline", use_container_width=True) and l_name.strip():
                score = min(40 + sum(int(re.search(r"\+(\d+)", s).group(1)) for s in l_signals), 100)
                prio = "HOT (<5m)" if score >= 75 else ("WARM (30m)" if score >= 55 else ("COOL" if score >= 35 else "COLD"))
                conn = sqlite3.connect(DB_PATH)
                conn.execute("INSERT INTO leads (name, phone, email, vehicle, source, score, priority, status, next_action, notes, gross, created_at, owner_user) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                             (l_name.strip(), l_phone, l_email, l_veh, l_source, score, prio, l_status, l_next, l_notes, l_gross, datetime.now().strftime("%Y-%m-%d %H:%M"), CUR_USER))
                conn.commit()
                conn.close()
                st.success(f"Logged {l_name} — Score: {score}/100 ({prio})")
                st.rerun()

    with vc2:
        st.markdown("#### 📋 1-Click VinSolutions CRM Note Formatter")
        shorthand = st.text_input("Type quick call/visit shorthand:", placeholder="e.g., Spoke w/ Mark on 26 F150, trading 19 Tacoma, coming Sat 11am")
        if shorthand:
            st.code(f"[{datetime.now().strftime('%m/%d/%Y %I:%M %p')} - {rep_name}] SUMMARY: {shorthand.strip()} | NEXT STEP: Confirm appointment & pull trade appraisal.", language=None)
        st.divider()
        st.markdown("#### 🔥 My Active Pipeline & Sold Board")
        conn = sqlite3.connect(DB_PATH)
        df_leads = pd.read_sql_query("SELECT id, name, phone, vehicle, score, priority, status, next_action, gross FROM leads WHERE owner_user=? ORDER BY id DESC", conn, params=(CUR_USER,))
        conn.close()
        if len(df_leads) > 0:
            st.dataframe(df_leads, use_container_width=True, hide_index=True)
            u1, u2, u3 = st.columns(3)
            sel_id = u1.number_input("Lead ID", min_value=int(df_leads["id"].min()), max_value=int(df_leads["id"].max()), value=int(df_leads["id"].max()))
            new_st = u2.selectbox("New Stage", ("new", "contacted", "appointment", "sold", "nurture", "lost"), key="upd_st")
            if u3.button("Update", use_container_width=True):
                conn = sqlite3.connect(DB_PATH)
                conn.execute("UPDATE leads SET status=? WHERE id=? AND owner_user=?", (new_st, sel_id, CUR_USER))
                conn.commit()
                conn.close()
                st.rerun()
        else:
            st.info("No leads logged yet—add your first prospect or sync a pushed pencil!")
        with st.expander("📂 Import & Auto-Score VinSolutions CSV Export"):
            up_csv = st.file_uploader("Upload VinSolutions Task/Lead CSV", type=("csv",))
            if up_csv is not None:
                csv_df = pd.read_csv(up_csv)
                st.success(f"Loaded {len(csv_df)} records from VinSolutions!")
                st.dataframe(csv_df.head(30), use_container_width=True)

elif active_nav == "\U0001F4AC Chat":
    st.subheader("💬 Generations Ford Showroom Group Chat & Private DMs (Live)")
    st.caption("⚡ Live mode active — new floor messages and private DMs appear automatically every 3 seconds.")

    @st.fragment(run_every=3)
    def live_chat_panels():
        ch1, ch2 = st.columns(2)
        conn = sqlite3.connect(DB_PATH)
        all_users = conn.execute("SELECT username, full_name FROM users ORDER BY full_name").fetchall()
        grp_msgs = conn.execute("SELECT m.sender_name, m.body, m.sent_at, COALESCE(u.ford_avatar, '🚘 Ford') FROM messages m LEFT JOIN users u ON m.sender_user = u.username WHERE m.recipient_user='ALL' ORDER BY m.id DESC LIMIT 30").fetchall()
        latest_msg = conn.execute("SELECT id, sender_user, sender_name, recipient_user, body FROM messages WHERE recipient_user='ALL' OR recipient_user=? ORDER BY id DESC LIMIT 1", (CUR_USER,)).fetchone()
        if latest_msg:
            _mid, _su, _sn, _ru, _mb = latest_msg
            _prev = st.session_state.get("gf_last_msg_id")
            st.session_state["gf_last_msg_id"] = _mid
            if _prev is not None and _mid > _prev and _su != CUR_USER:
                _tag = "Showroom Floor" if _ru == "ALL" else "Private DM"
                _txt = (_mb[:75] + "...") if len(_mb) > 75 else _mb
                st.toast(f"💬 {_sn} ({_tag}): {_txt}")
        conn.close()

        with ch1:
            st.markdown("#### 📢 Showroom Floor Group Chat")
            with st.container(height=360, border=True):
                for s_name, b_txt, s_time, s_av in reversed(grp_msgs):
                    st.markdown(f"{avatar_html(s_av, 34)} **{s_name}** `({s_time})`: {b_txt}", unsafe_allow_html=True)
            with st.form("grp_chat_form", clear_on_submit=True):
                g_msg = st.text_input("Message the showroom floor...")
                if st.form_submit_button("Send to Floor", use_container_width=True) and g_msg.strip():
                    conn = sqlite3.connect(DB_PATH)
                    conn.execute("INSERT INTO messages (sender_user, sender_name, recipient_user, body, sent_at) VALUES (?, ?, 'ALL', ?, ?)", (CUR_USER, rep_name, g_msg.strip(), datetime.now().strftime("%b %d, %I:%M %p")))
                    conn.commit()
                    conn.close()
                    st.rerun()

        with ch2:
            st.markdown("#### 🔒 Private 1-on-1 Direct Messages")
            coworkers = {f"{fn} (@{un})": un for un, fn in all_users if un != CUR_USER}
            if not coworkers:
                st.info("Once coworkers register with code **FORD34**, their names appear here for private DMs!")
            else:
                sel_label = st.selectbox("Select Coworker:", list(coworkers.keys()), key="dm_target_sel")
                target_u = coworkers[sel_label]
                conn = sqlite3.connect(DB_PATH)
                dm_msgs = conn.execute("SELECT m.sender_name, m.body, m.sent_at, COALESCE(u.ford_avatar, '🚘 Ford') FROM messages m LEFT JOIN users u ON m.sender_user = u.username WHERE (m.sender_user=? AND m.recipient_user=?) OR (m.sender_user=? AND m.recipient_user=?) ORDER BY m.id DESC LIMIT 30", (CUR_USER, target_u, target_u, CUR_USER)).fetchall()
                conn.close()
                with st.container(height=300, border=True):
                    if not dm_msgs:
                        st.caption("No private messages yet—say hey below!")
                    for s_name, b_txt, s_time, s_av in reversed(dm_msgs):
                        st.markdown(f"{avatar_html(s_av, 34)} **{s_name}** `({s_time})`: {b_txt}", unsafe_allow_html=True)
                with st.form("dm_chat_form", clear_on_submit=True):
                    dm_txt = st.text_input("Private message...")
                    if st.form_submit_button("Send Private DM", use_container_width=True) and dm_txt.strip():
                        conn = sqlite3.connect(DB_PATH)
                        conn.execute("INSERT INTO messages (sender_user, sender_name, recipient_user, body, sent_at) VALUES (?, ?, ?, ?, ?)", (CUR_USER, rep_name, target_u, dm_txt.strip(), datetime.now().strftime("%b %d, %I:%M %p")))
                        conn.commit()
                        conn.close()
                        st.rerun()

    live_chat_panels()

elif active_nav == "\U0001F4CA Salesboard":
    from scoreboard import render_team_scoreboard
    render_team_scoreboard(DB_PATH, CUR_USER, CUR_ROLE)


elif active_nav == "\u26CF\uFE0F Deal Miner" and CUR_USER == "bryce":
    import importlib, deal_miner
    importlib.reload(deal_miner)
    deal_miner.render_deal_miner(DB_PATH, CUR_USER, fetch_generations_inventory)
