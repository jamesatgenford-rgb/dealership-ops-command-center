import hashlib
import html
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Dict, List, Optional

MANAGER_ROLES = ("Admin", "Sales Manager", "Finance", "GM")

WV_DEAL_JACKET_SECTIONS: Dict[str, List[str]] = {
    "1. Core Sales & Pricing (WV Code 17A-6-17)": [
        "Signed Buyer's Order / Sales Instrument",
        "We Owe / Due Bill Signed",
        "Desk Pencil / Quote History Attached",
    ],
    "2. WV DMV Titling & Registration": [
        "Form DMV-1-TR (Title & Registration App)",
        "Form DMV-43 (Odometer Disclosure)",
        "Title / MSO Front & Back Copy",
        "Temporary Plate Record Logged (3-Yr Retention)",
        "6% WV Privilege Tax & Lien Fee Receipt",
    ],
    "3. Financing & Lender Stipulations": [
        "Signed Credit Application (Buyer / Co-Buyer)",
        "Retail Installment Sales Contract (RISC) / Lease",
        "Approval Callback & Funding Stipulations",
        "Privacy & Risk-Based Pricing Notices",
    ],
    "4. Buyer ID, Insurance & Compliance": [
        "Valid Government-Issued Driver's License Copy",
        "Active Proof of Auto Insurance / Binder",
        "OFAC & Red Flags Identity Verification",
    ],
    "5. Mandatory Disclosures & F&I Add-Ons": [
        "FTC Buyers Guide / WV 3-Day Cancellation Notice",
        "F&I Contracts / Waivers (GAP, VSC, Tire & Wheel)",
        "CARFAX / AutoCheck & WV Safety Inspection",
    ],
    "6. Trade-In Title & Payoff Packet": [
        "Signed Trade-In Title & Secure Power of Attorney",
        "Written 10-Day Payoff Quote & Authorization",
        "Signed Trade-In Appraisal Sheet",
    ],
}

def mask_ssn(raw_ssn: str) -> tuple[str, str]:
    digits = "".join(ch for ch in str(raw_ssn or "") if ch.isdigit())
    if not digits:
        return "", ""
    last4 = digits[-4:]
    masked = f"***-**-{last4}"
    digest = hashlib.sha256(digits.encode("utf-8")).hexdigest()[:16]
    return masked, digest

def build_printable_deal_jacket_html(jk: Dict[str, Any], we_owe: List[Dict[str, Any]], notes: List[Dict[str, Any]], checklist: Dict[str, bool]) -> str:
    esc = lambda v: html.escape(str(v or ""))
    net_trade = float(jk.get("trade_acv") or 0) - float(jk.get("trade_payoff") or 0)
    phones = " / ".join(p for p in (jk.get("phone"), jk.get("phone_alt")) if str(p or "").strip()) or "None"
    wo_rows = "".join(f"<li>[{'DONE' if i.get('completed') else 'OPEN'}] {esc(i.get('description'))} (Approved by {esc(i.get('approved_by'))})</li>" for i in we_owe) or "<li>None</li>"
    note_rows = "".join(f"<li><strong>[{esc(n.get('channel'))}]</strong> {esc(n.get('created_at'))} - {esc(n.get('author'))}: {esc(n.get('body'))}</li>" for n in notes[:12]) or "<li>No notes recorded.</li>"
    sec_blocks = ""
    for sec_title, items in WV_DEAL_JACKET_SECTIONS.items():
        li_html = "".join(f"<li>[{'X' if checklist.get(it) else ' '}] {esc(it)}</li>" for it in items)
        sec_blocks += f"<div style='margin-bottom:6px;'><strong>{esc(sec_title)}</strong><ul style='margin:2px 0 0 18px;'>{li_html}</ul></div>"
    return (
        "<div style='background:#FFFFFF;color:#0F172A;padding:22px;border:2px solid #0F172A;border-radius:8px;font-family:Arial,sans-serif;'>"
        "<div style='display:flex;justify-content:space-between;border-bottom:2px solid #00274C;padding-bottom:8px;margin-bottom:12px;'>"
        "<div><strong style='font-size:20px;color:#00274C;'>GENERATIONS FORD - WEST VIRGINIA DEAL JACKET</strong><br><span style='font-size:12px;color:#475569;'>201 Orchard Park Rd - Hurricane, WV 25526 - WV Code 17A-6-17 (3-Year Record Retention)</span></div>"
        f"<div style='text-align:right;font-size:13px;'><strong>Deal #{esc(jk.get('id'))}</strong><br>Sales Rep: @{esc(jk.get('owner_user'))} | Stage: {esc(jk.get('status')).upper()}</div>"
        "</div>"
        "<table style='width:100%;border-collapse:collapse;margin-bottom:10px;font-size:12.5px;'>"
        f"<tr><td style='border:1px solid #94A3B8;padding:6px;'><strong>Buyer:</strong> {esc(jk.get('name'))}</td><td style='border:1px solid #94A3B8;padding:6px;'><strong>Phone(s):</strong> {esc(phones)}</td><td style='border:1px solid #94A3B8;padding:6px;'><strong>Email:</strong> {esc(jk.get('email') or '-')}</td></tr>"
        f"<tr><td style='border:1px solid #94A3B8;padding:6px;'><strong>Vehicle:</strong> {esc(jk.get('vehicle') or 'TBD')}</td><td style='border:1px solid #94A3B8;padding:6px;'><strong>Stock #:</strong> {esc(jk.get('stock_number') or 'TBD')}</td><td style='border:1px solid #94A3B8;padding:6px;'><strong>VIN / Temp Tag:</strong> {esc(jk.get('vin') or 'TBD')} / {esc(jk.get('temp_plate') or 'Pending')}</td></tr>"
        f"<tr><td style='border:1px solid #94A3B8;padding:6px;'><strong>Trade:</strong> {esc(jk.get('trade_vehicle') or 'None')}</td><td style='border:1px solid #94A3B8;padding:6px;'><strong>Trade VIN / Miles:</strong> {esc(jk.get('trade_vin') or '-')} / {esc(jk.get('trade_miles') or 0)} mi</td><td style='border:1px solid #94A3B8;padding:6px;'><strong>ACV / Payoff / Net:</strong> ${float(jk.get('trade_acv') or 0):,.2f} / ${float(jk.get('trade_payoff') or 0):,.2f} / <strong>${net_trade:,.2f}</strong></td></tr>"
        f"<tr><td style='border:1px solid #94A3B8;padding:6px;'><strong>DOB / SSN:</strong> {esc(jk.get('dob') or '-')} / {esc(jk.get('ssn_masked') or '-')}</td><td style='border:1px solid #94A3B8;padding:6px;'><strong>DL # / Insurance:</strong> {esc(jk.get('drivers_license') or '-')} / {esc(jk.get('insurance_carrier') or '-')}</td><td style='border:1px solid #94A3B8;padding:6px;'><strong>Employer / Income:</strong> {esc(jk.get('employer') or '-')} (${float(jk.get('monthly_income') or 0):,.2f}/mo)</td></tr>"
        "</table>"
        f"<div style='margin-bottom:10px;font-size:12px;columns:2;'>{sec_blocks}</div>"
        f"<div style='margin-bottom:10px;font-size:12.5px;'><strong>WE OWE / DUE BILL ITEMS:</strong><ul style='margin:4px 0 0 18px;'>{wo_rows}</ul></div>"
        f"<div style='font-size:12.5px;'><strong>CUSTOMER ACTIVITY &amp; DESK NOTES:</strong><ul style='margin:4px 0 0 18px;'>{note_rows}</ul></div>"
        "</div>"
    )

class DealJacketRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._ensure_schema()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS leads (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, phone TEXT, email TEXT, vehicle TEXT, source TEXT, score INTEGER, priority TEXT, status TEXT, next_action TEXT, notes TEXT, gross REAL, created_at TEXT, owner_user TEXT)")
            conn.execute("CREATE TABLE IF NOT EXISTS deal_jackets (lead_id INTEGER PRIMARY KEY, phone_alt TEXT DEFAULT '', stock_number TEXT DEFAULT '', vin TEXT DEFAULT '', temp_plate TEXT DEFAULT '', needs_called INTEGER DEFAULT 1, bad_lead INTEGER DEFAULT 0, bad_lead_reason TEXT DEFAULT '', trade_vehicle TEXT DEFAULT '', trade_vin TEXT DEFAULT '', trade_miles INTEGER DEFAULT 0, trade_acv REAL DEFAULT 0, trade_payoff REAL DEFAULT 0, trade_lienholder TEXT DEFAULT '', trade_notes TEXT DEFAULT '', dob TEXT DEFAULT '', ssn_masked TEXT DEFAULT '', ssn_hash TEXT DEFAULT '', drivers_license TEXT DEFAULT '', insurance_carrier TEXT DEFAULT '', employer TEXT DEFAULT '', monthly_income REAL DEFAULT 0, housing_payment REAL DEFAULT 0, co_buyer_name TEXT DEFAULT '', updated_at TEXT DEFAULT '')")
            conn.execute("CREATE TABLE IF NOT EXISTS deal_notes (id INTEGER PRIMARY KEY AUTOINCREMENT, lead_id INTEGER NOT NULL, channel TEXT NOT NULL, author TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL)")
            conn.execute("CREATE TABLE IF NOT EXISTS we_owe_items (id INTEGER PRIMARY KEY AUTOINCREMENT, lead_id INTEGER NOT NULL, description TEXT NOT NULL, approved_by TEXT DEFAULT '', completed INTEGER DEFAULT 0, created_at TEXT DEFAULT '')")
            conn.execute("CREATE TABLE IF NOT EXISTS deal_checklist (lead_id INTEGER NOT NULL, item_name TEXT NOT NULL, completed INTEGER DEFAULT 0, updated_by TEXT DEFAULT '', updated_at TEXT DEFAULT '', PRIMARY KEY (lead_id, item_name))")

    def create_lead_with_jacket(self, name: str, phone: str, email: str, vehicle: str, source: str, score: int, priority: str, status: str, next_action: str, owner_user: str, author: str, phone_alt: str = "", stock_number: str = "", initial_note: str = "", gross: float = 0.0) -> int:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        with self._connect() as conn:
            cur = conn.execute("INSERT INTO leads (name, phone, email, vehicle, source, score, priority, status, next_action, notes, gross, created_at, owner_user) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (name.strip(), phone.strip(), email.strip(), vehicle.strip(), source, score, priority, status, next_action.strip(), initial_note.strip(), gross, now, owner_user))
            lead_id = int(cur.lastrowid)
            conn.execute("INSERT OR IGNORE INTO deal_jackets (lead_id, phone_alt, stock_number, needs_called, updated_at) VALUES (?, ?, ?, 1, ?)", (lead_id, phone_alt.strip(), stock_number.strip(), now))
            if initial_note.strip():
                conn.execute("INSERT INTO deal_notes (lead_id, channel, author, body, created_at) VALUES (?, 'Customer File', ?, ?, ?)", (lead_id, author, initial_note.strip(), now))
            return lead_id

    def ensure_jacket(self, lead_id: int) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        with self._connect() as conn:
            conn.execute("INSERT OR IGNORE INTO deal_jackets (lead_id, updated_at) VALUES (?, ?)", (lead_id, now))

    def list_leads(self, owner_user: str, include_all: bool = False) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            base_sql = "SELECT l.*, COALESCE(j.phone_alt, '') AS phone_alt, COALESCE(j.stock_number, '') AS stock_number, COALESCE(j.needs_called, 0) AS needs_called, COALESCE(j.bad_lead, 0) AS bad_lead, COALESCE(j.bad_lead_reason, '') AS bad_lead_reason FROM leads l LEFT JOIN deal_jackets j ON j.lead_id = l.id "
            rows = conn.execute(base_sql + ("ORDER BY COALESCE(j.needs_called, 0) DESC, l.id DESC" if include_all else "WHERE l.owner_user = ? ORDER BY COALESCE(j.needs_called, 0) DESC, l.id DESC"), () if include_all else (owner_user,)).fetchall()
            return [dict(r) for r in rows]

    def get_jacket(self, lead_id: int, viewer_user: str = "", allow_all: bool = True) -> Optional[Dict[str, Any]]:
        self.ensure_jacket(lead_id)
        with self._connect() as conn:
            row = conn.execute("SELECT l.*, j.phone_alt, j.stock_number, j.vin, j.temp_plate, j.needs_called, j.bad_lead, j.bad_lead_reason, j.trade_vehicle, j.trade_vin, j.trade_miles, j.trade_acv, j.trade_payoff, j.trade_lienholder, j.trade_notes, j.dob, j.ssn_masked, j.drivers_license, j.insurance_carrier, j.employer, j.monthly_income, j.housing_payment, j.co_buyer_name, j.updated_at FROM leads l JOIN deal_jackets j ON j.lead_id = l.id WHERE l.id = ?", (lead_id,)).fetchone()
            if not row:
                return None
            data = dict(row)
            return None if (not allow_all and viewer_user and data.get("owner_user") != viewer_user) else data
    def update_contact_info(self, lead_id: int, name: str, phone: str, phone_alt: str, email: str) -> None:
        self.ensure_jacket(lead_id)
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        with self._connect() as conn:
            conn.execute("UPDATE leads SET name = ?, phone = ?, email = ? WHERE id = ?", (name.strip(), phone.strip(), email.strip(), lead_id))
            conn.execute("UPDATE deal_jackets SET phone_alt = ?, updated_at = ? WHERE lead_id = ?", (phone_alt.strip(), now, lead_id))

    def update_jacket(self, lead_id: int, fields: Dict[str, Any], raw_ssn: str = "") -> None:
        self.ensure_jacket(lead_id)
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        allowed = {"phone_alt", "stock_number", "vin", "temp_plate", "needs_called", "trade_vehicle", "trade_vin", "trade_miles", "trade_acv", "trade_payoff", "trade_lienholder", "trade_notes", "dob", "drivers_license", "insurance_carrier", "employer", "monthly_income", "housing_payment", "co_buyer_name"}
        clean = {k: v for k, v in fields.items() if k in allowed}
        if raw_ssn.strip():
            masked, digest = mask_ssn(raw_ssn)
            if masked:
                clean["ssn_masked"], clean["ssn_hash"] = masked, digest
        clean["updated_at"] = now
        set_clause = ", ".join(f"{k} = ?" for k in clean)
        with self._connect() as conn:
            conn.execute(f"UPDATE deal_jackets SET {set_clause} WHERE lead_id = ?", list(clean.values()) + [lead_id])

    def log_call(self, lead_id: int, author: str, dialed_number: str, outcome: str, call_notes: str) -> None:
        self.ensure_jacket(lead_id)
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        summary = f"Called {dialed_number} | Outcome: {outcome} | Notes: {call_notes.strip() or 'No additional notes'}"
        with self._connect() as conn:
            conn.execute("INSERT INTO deal_notes (lead_id, channel, author, body, created_at) VALUES (?, 'Call', ?, ?, ?)", (lead_id, author, summary, now))
            conn.execute("UPDATE deal_jackets SET needs_called = 0, updated_at = ? WHERE lead_id = ?", (now, lead_id))

    def add_note(self, lead_id: int, channel: str, author: str, body: str) -> None:
        if body.strip():
            self.ensure_jacket(lead_id)
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            with self._connect() as conn:
                conn.execute("INSERT INTO deal_notes (lead_id, channel, author, body, created_at) VALUES (?, ?, ?, ?, ?)", (lead_id, channel, author, body.strip(), now))

    def get_notes(self, lead_id: int) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM deal_notes WHERE lead_id = ? ORDER BY id DESC", (lead_id,)).fetchall()]

    def transfer_lead(self, lead_id: int, new_owner_user: str, transferred_by: str) -> None:
        self.ensure_jacket(lead_id)
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        with self._connect() as conn:
            conn.execute("UPDATE leads SET owner_user = ? WHERE id = ?", (new_owner_user, lead_id))
            conn.execute("UPDATE deal_jackets SET needs_called = 1, updated_at = ? WHERE lead_id = ?", (now, lead_id))
            conn.execute("INSERT INTO deal_notes (lead_id, channel, author, body, created_at) VALUES (?, 'Transfer', ?, ?, ?)", (lead_id, transferred_by, f"Lead transferred to @{new_owner_user} (Needs Called alert activated).", now))

    def set_bad_lead(self, lead_id: int, is_bad: bool, reason: str, actor: str) -> None:
        self.ensure_jacket(lead_id)
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        with self._connect() as conn:
            conn.execute("UPDATE deal_jackets SET bad_lead = ?, bad_lead_reason = ?, needs_called = ?, updated_at = ? WHERE lead_id = ?", (1 if is_bad else 0, reason.strip(), 0 if is_bad else 1, now, lead_id))
            if is_bad:
                conn.execute("UPDATE leads SET status = 'lost' WHERE id = ?", (lead_id,))
            msg = f"Marked BAD LEAD: {reason.strip() or 'No reason specified'}" if is_bad else "Restored from Bad Lead status"
            conn.execute("INSERT INTO deal_notes (lead_id, channel, author, body, created_at) VALUES (?, 'Manager', ?, ?, ?)", (lead_id, actor, msg, now))


    def delete_customer_forever(self, lead_id: int) -> None:
        with self._connect() as conn:
            for tbl in ("deal_checklist", "we_owe_items", "deal_notes", "deal_jackets"):
                conn.execute(f"DELETE FROM {tbl} WHERE lead_id = ?", (lead_id,))
            conn.execute("DELETE FROM leads WHERE id = ?", (lead_id,))

    def add_we_owe(self, lead_id: int, description: str, approved_by: str) -> None:
        if description.strip():
            self.ensure_jacket(lead_id)
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            with self._connect() as conn:
                conn.execute("INSERT INTO we_owe_items (lead_id, description, approved_by, completed, created_at) VALUES (?, ?, ?, 0, ?)", (lead_id, description.strip(), approved_by, now))

    def toggle_we_owe(self, item_id: int, completed: bool) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE we_owe_items SET completed = ? WHERE id = ?", (1 if completed else 0, item_id))

    def list_we_owe(self, lead_id: int) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM we_owe_items WHERE lead_id = ? ORDER BY id ASC", (lead_id,)).fetchall()]

    def set_checklist_item(self, lead_id: int, item_name: str, completed: bool, actor: str) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        with self._connect() as conn:
            conn.execute("INSERT INTO deal_checklist (lead_id, item_name, completed, updated_by, updated_at) VALUES (?, ?, ?, ?, ?) ON CONFLICT(lead_id, item_name) DO UPDATE SET completed=excluded.completed, updated_by=excluded.updated_by, updated_at=excluded.updated_at", (lead_id, item_name, 1 if completed else 0, actor, now))

    def get_checklist(self, lead_id: int) -> Dict[str, bool]:
        with self._connect() as conn:
            return {r["item_name"]: bool(r["completed"]) for r in conn.execute("SELECT item_name, completed FROM deal_checklist WHERE lead_id = ?", (lead_id,)).fetchall()}

EXTRA_JACKET_COLS = {
    "address_1": "TEXT DEFAULT ''", "time_at_addr_1": "TEXT DEFAULT ''",
    "address_2": "TEXT DEFAULT ''", "time_at_addr_2": "TEXT DEFAULT ''",
    "job_length_1": "TEXT DEFAULT ''",
    "employer_2": "TEXT DEFAULT ''", "job_length_2": "TEXT DEFAULT ''",
    "pay_frequency": "TEXT DEFAULT 'Monthly'", "other_income": "REAL DEFAULT 0",
    "insurance_policy": "TEXT DEFAULT ''",
    "cosigner_lead_id": "INTEGER DEFAULT 0", "cosigner_phone": "TEXT DEFAULT ''", "cosigner_dob": "TEXT DEFAULT ''", "cosigner_ssn_masked": "TEXT DEFAULT ''",
}

def ensure_extended_jacket_columns(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    existing = {r[1] for r in conn.execute("PRAGMA table_info(deal_jackets)").fetchall()}
    for col, ddl in EXTRA_JACKET_COLS.items():
        if col not in existing:
            conn.execute(f"ALTER TABLE deal_jackets ADD COLUMN {col} {ddl}")
    conn.commit()
    conn.close()

def save_extended_credit_and_deal(db_path: str, lead_id: int, fields: Dict[str, Any], raw_ssn: str = "", raw_co_ssn: str = "") -> None:
    ensure_extended_jacket_columns(db_path)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    clean = dict(fields)
    if raw_ssn.strip():
        m, _ = mask_ssn(raw_ssn)
        if m:
            clean["ssn_masked"] = m
    if raw_co_ssn.strip():
        cm, _ = mask_ssn(raw_co_ssn)
        if cm:
            clean["cosigner_ssn_masked"] = cm
    clean["updated_at"] = now
    set_clause = ", ".join(f"{k} = ?" for k in clean)
    conn = sqlite3.connect(db_path)
    conn.execute(f"UPDATE deal_jackets SET {set_clause} WHERE lead_id = ?", list(clean.values()) + [lead_id])
    conn.commit()
    conn.close()

FULL_APP_COLS = {
    "addr1_street": "TEXT DEFAULT ''", "addr1_city": "TEXT DEFAULT ''", "addr1_state": "TEXT DEFAULT 'WV'", "addr1_zip": "TEXT DEFAULT ''",
    "addr1_status": "TEXT DEFAULT 'Own / Mortgage'", "addr1_yrs": "INTEGER DEFAULT 0", "addr1_mos": "INTEGER DEFAULT 0",
    "addr2_street": "TEXT DEFAULT ''", "addr2_city": "TEXT DEFAULT ''", "addr2_state": "TEXT DEFAULT 'WV'", "addr2_zip": "TEXT DEFAULT ''",
    "addr2_status": "TEXT DEFAULT 'Rent'", "addr2_payment": "REAL DEFAULT 0", "addr2_yrs": "INTEGER DEFAULT 0", "addr2_mos": "INTEGER DEFAULT 0",
    "emp1_title": "TEXT DEFAULT ''", "emp1_street": "TEXT DEFAULT ''", "emp1_city": "TEXT DEFAULT ''", "emp1_state": "TEXT DEFAULT 'WV'", "emp1_zip": "TEXT DEFAULT ''",
    "emp1_phone": "TEXT DEFAULT ''", "emp1_yrs": "INTEGER DEFAULT 0", "emp1_mos": "INTEGER DEFAULT 0",
    "emp2_street": "TEXT DEFAULT ''", "emp2_city": "TEXT DEFAULT ''", "emp2_state": "TEXT DEFAULT 'WV'", "emp2_zip": "TEXT DEFAULT ''",
    "emp2_phone": "TEXT DEFAULT ''", "emp2_yrs": "INTEGER DEFAULT 0", "emp2_mos": "INTEGER DEFAULT 0", "emp2_income": "REAL DEFAULT 0", "emp2_freq": "TEXT DEFAULT 'Monthly'",
    "ins_phone": "TEXT DEFAULT ''", "ins_state": "TEXT DEFAULT 'WV'", "ins_comp_ded": "TEXT DEFAULT '$500'", "ins_coll_ded": "TEXT DEFAULT '$500'",
    "has_cosigner": "INTEGER DEFAULT 0",
}

def sync_full_app_schema(db_path: str) -> None:
    ensure_extended_jacket_columns(db_path)
    conn = sqlite3.connect(db_path)
    existing = {r[1] for r in conn.execute("PRAGMA table_info(deal_jackets)").fetchall()}
    for col, ddl in FULL_APP_COLS.items():
        if col not in existing:
            conn.execute(f"ALTER TABLE deal_jackets ADD COLUMN {col} {ddl}")
    conn.commit()
    conn.close()

def format_credit_summary_for_print(jk: Dict[str, Any]) -> str:
    e = lambda v: html.escape(str(v or "-"))
    a1 = f"{e(jk.get('addr1_street'))}, {e(jk.get('addr1_city'))}, {e(jk.get('addr1_state'))} {e(jk.get('addr1_zip'))} | {e(jk.get('addr1_status'))} (${float(jk.get('housing_payment') or 0):,.2f}/mo) | {jk.get('addr1_yrs') or 0}y {jk.get('addr1_mos') or 0}m"
    a2 = f"{e(jk.get('addr2_street'))}, {e(jk.get('addr2_city'))}, {e(jk.get('addr2_state'))} {e(jk.get('addr2_zip'))} | {e(jk.get('addr2_status'))} (${float(jk.get('addr2_payment') or 0):,.2f}/mo) | {jk.get('addr2_yrs') or 0}y {jk.get('addr2_mos') or 0}m"
    j1 = f"{e(jk.get('employer'))} ({e(jk.get('emp1_title'))}) | {e(jk.get('emp1_street'))}, {e(jk.get('emp1_city'))}, {e(jk.get('emp1_state'))} {e(jk.get('emp1_zip'))} | Ph: {e(jk.get('emp1_phone'))} | {jk.get('emp1_yrs') or 0}y {jk.get('emp1_mos') or 0}m | ${float(jk.get('monthly_income') or 0):,.2f} ({e(jk.get('pay_frequency'))})"
    j2 = f"{e(jk.get('employer_2'))} | {e(jk.get('emp2_street'))}, {e(jk.get('emp2_city'))}, {e(jk.get('emp2_state'))} {e(jk.get('emp2_zip'))} | Ph: {e(jk.get('emp2_phone'))} | {jk.get('emp2_yrs') or 0}y {jk.get('emp2_mos') or 0}m | ${float(jk.get('emp2_income') or 0):,.2f} ({e(jk.get('emp2_freq'))})"
    ins = f"{e(jk.get('insurance_carrier'))} | Ph: {e(jk.get('ins_phone'))} | Pol: {e(jk.get('insurance_policy'))} | State: {e(jk.get('ins_state'))} | Comp Ded: {e(jk.get('ins_comp_ded'))} | Coll Ded: {e(jk.get('ins_coll_ded'))}"
    co = f"YES - {e(jk.get('co_buyer_name'))} (Lead #{jk.get('cosigner_lead_id') or 'Manual'} | Ph: {e(jk.get('cosigner_phone'))} | DOB: {e(jk.get('cosigner_dob'))} | SSN: {e(jk.get('cosigner_ssn_masked'))})" if jk.get("has_cosigner") else "No Co-Signer"
    return (
        "<div style='background:#FFF;color:#0F172A;padding:14px 22px;border:2px solid #0F172A;border-top:none;border-radius:0 0 8px 8px;font-family:Arial,sans-serif;font-size:12px;line-height:1.55;'>"
        f"<div><strong>1. ADDRESS 1:</strong> {a1}</div>"
        f"<div><strong>2. PREVIOUS ADDRESS 2 (&lt;3 Yrs):</strong> {a2}</div>"
        f"<div><strong>3. CURRENT EMPLOYER &amp; INCOME:</strong> {j1}</div>"
        f"<div><strong>4. PREVIOUS EMPLOYER 2 (&lt;2 Yrs):</strong> {j2}</div>"
        f"<div><strong>5. AUTO INSURANCE:</strong> {ins}</div>"
        f"<div><strong>6. CO-SIGNER:</strong> {co}</div>"
        "</div>"
    )
