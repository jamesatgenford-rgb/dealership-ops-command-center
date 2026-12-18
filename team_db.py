import sqlite3, hashlib, os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generations_data.db")

def hash_pw(pw):
    return hashlib.sha256(("GF_SALT_2026_" + pw.strip()).encode()).hexdigest()

def init_team_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password_hash TEXT, full_name TEXT, title TEXT DEFAULT 'Sales Consultant', cell_phone TEXT DEFAULT '', work_phone TEXT DEFAULT '304-562-3315', email TEXT DEFAULT '', unit_goal INTEGER DEFAULT 15, gemini_api_key TEXT DEFAULT '', created_at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, sender_user TEXT, sender_name TEXT, recipient_user TEXT, body TEXT, sent_at TEXT)")
    for tbl in ("checklist", "leads"):
        cols = [r[1] for r in c.execute(f"PRAGMA table_info({tbl})").fetchall()]
        if "owner_user" not in cols:
            c.execute(f"ALTER TABLE {tbl} ADD COLUMN owner_user TEXT DEFAULT 'bryce'")
    if c.execute("SELECT COUNT(*) FROM users WHERE username='bryce'").fetchone()[0] == 0:
        row = c.execute("SELECT value FROM settings WHERE key='gemini_api_key'").fetchone()
        saved_key = row[0] if row else ""
        c.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                  ("bryce", hash_pw("Ford2026!"), "Bryce Terry", "Sales Consultant", "681-775-1041", "304-562-3315", "jterry@generationsford.com", 15, saved_key, datetime.now().strftime("%Y-%m-%d %H:%M")))
    if c.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 0:
        c.execute("INSERT INTO messages (sender_user, sender_name, recipient_user, body, sent_at) VALUES (?, ?, ?, ?, ?)",
                  ("bryce", "Bryce Terry", "ALL", "Welcome to the Generations Ford Showroom Chat! Use this channel for lot updates, key checks, and trade help—or switch to Private DM to message a rep 1-on-1.", datetime.now().strftime("%b %d, %I:%M %p")))
    conn.commit()
    conn.close()

def seed_user_checklist(username):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if c.execute("SELECT COUNT(*) FROM checklist WHERE owner_user=?", (username,)).fetchone()[0] == 0:
        tasks = [
            ("Morning Playbook Drill (10-15 Min)", "Role-play 1 objection out loud: Acknowledge -> Clarify -> Respond -> Advance (3 min)", 0, username),
            ("Morning Playbook Drill (10-15 Min)", "Write 1 personalized closing script for an active deal on your board", 0, username),
            ("Morning Playbook Drill (10-15 Min)", "Pick 1 WV talking point (ROUSH exclusivity, I-64 Exit 34 service, 4WD) to use today", 0, username),
            ("Morning Playbook Drill (10-15 Min)", "Review all due VinSolutions follow-ups and prep value-add call/text openers", 0, username),
            ("Daily Floor & Marketing Non-Negotiables", "Post today's 2 featured vehicles (New/Used/ROUSH/Shelby) on Facebook Marketplace", 0, username),
            ("Daily Floor & Marketing Non-Negotiables", "Walk the new & pre-owned lot (check fresh trades, ROUSH units, and key tags)", 0, username),
            ("Daily Floor & Marketing Non-Negotiables", "Call every HOT lead within 5 minutes of arrival", 0, username),
            ("Daily Floor & Marketing Non-Negotiables", "Complete mandatory 72-hour post-sale CSI & referral check-in calls", 0, username),
            ("End-of-Day Lockout", "Log every up/lead in VinSolutions with a scheduled next-action date (zero orphan leads)", 0, username)
        ]
        c.executemany("INSERT INTO checklist (category, task, done, owner_user) VALUES (?, ?, ?, ?)", tasks)
        conn.commit()
    conn.close()
