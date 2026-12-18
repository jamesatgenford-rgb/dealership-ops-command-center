"""Generate a sanitized demo SQLite CRM database for portfolio reviewers."""
import os
import sqlite3
from datetime import datetime

DEMO_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "demo_crm.db")

SAMPLE_LEADS = [
    ("Private Seller (FB)", "2022 Ford F-250 Super Duty Lariat [Charleston, WV]", "FB Private (Huntington / WV / KY)", 96, "Hot", "MESSAGE ASAP - Under-Book Private Seller!", "PRIVATE SELLER (HOT): Ask $41,500 vs Est. Book $47,800 ($6,300 spread).", 6300.0),
    ("Private Seller (Cars.com)", "2021 Ford Mustang GT Premium (38,400 mi)", "Cars.com Private (<=200 mi)", 91, "Hot", "MESSAGE ASAP - Under-Book Private Seller!", "PRIVATE SELLER (HOT): Ask $28,900 vs Est. Book $32,400 ($3,500 spread).", 3500.0),
    ("Private Seller (FB)", "2020 Toyota Tacoma TRD Off-Road [Columbus, OH]", "FB Private (Columbus / OH / PA Border)", 79, "Warm", "Follow Up Today - Good Spread", "PRIVATE SELLER (WARM): Ask $27,500 vs Est. Book $29,100 ($1,600 spread).", 1600.0),
    ("Private Seller (FB)", "2019 Ford F-150 XLT 4x4 [Lexington, KY]", "FB Private (Huntington / WV / KY)", 58, "Cold", "Private Seller Trade-In Outreach", "PRIVATE SELLER (COLD): Ask $24,200 vs Est. Book $24,700 ($500 spread).", 500.0),
]

def seed_demo_database(db_path: str = DEMO_DB) -> str:
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, phone TEXT, email TEXT, vehicle TEXT,
            source TEXT, score INTEGER, priority TEXT, status TEXT,
            next_action TEXT, notes TEXT, gross REAL,
            created_at TEXT, owner_user TEXT
        )
        """
    )
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    for name, veh, src, sc, prio, act, notes, gross in SAMPLE_LEADS:
        conn.execute(
            """
            INSERT INTO leads (name, phone, email, vehicle, source, score, priority, status, next_action, notes, gross, created_at, owner_user)
            VALUES (?, 'See Listing', '', ?, ?, ?, ?, 'new', ?, ?, ?, ?, 'demo_user')
            """,
            (name, veh, src, sc, prio, act, notes, gross, now_str),
        )
    conn.commit()
    conn.close()
    return db_path

if __name__ == "__main__":
    out = seed_demo_database()
    print(f"Seeded sanitized demo CRM database at: {out}")
