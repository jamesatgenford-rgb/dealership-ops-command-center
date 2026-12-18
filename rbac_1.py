import sqlite3, os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generations_data.db")
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()
cols = [r[1] for r in c.execute("PRAGMA table_info(users)").fetchall()]
if "role" not in cols:
    c.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'Sales'")
c.execute("UPDATE users SET role='Admin' WHERE username='bryce'")
c.execute("""CREATE TABLE IF NOT EXISTS pushed_pencils (
    id INTEGER PRIMARY KEY AUTOINCREMENT, target_user TEXT, pushed_by TEXT,
    customer_name TEXT, vehicle TEXT, sale_price REAL, trade_allowance REAL,
    trade_payoff REAL, cash_down REAL, doc_fees REAL, apr REAL,
    wv_credit INTEGER, manager_notes TEXT, pushed_at TEXT)""")
conn.commit()
conn.close()

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
t = open(p).read()
t = t.replace('if r_code.strip().upper() != "FORD34":\n                    st.error("Incorrect Dealership Access Code.")',
              'code_up = r_code.strip().upper()\n                if code_up not in ("FORD34", "MGR34"):\n                    st.error("Incorrect Dealership Access Code.")', 1)
t = t.replace("""conn.execute("INSERT INTO users VALUES (?, ?, ?, 'Sales Consultant', ?, '304-562-3315', ?, 15, '', ?)",
                                     (r_user, hash_pw(r_pw), r_name.strip(), r_cell.strip(), r_email.strip(), _dt.now().strftime("%Y-%m-%d %H:%M")))""",
              """assigned_role = "Sales Manager" if code_up == "MGR34" else "Sales"
                        assigned_title = "Sales Manager" if code_up == "MGR34" else "Sales Consultant"
                        conn.execute("INSERT INTO users (username, password_hash, full_name, title, cell_phone, work_phone, email, unit_goal, gemini_api_key, created_at, role) VALUES (?, ?, ?, ?, ?, '304-562-3315', ?, 15, '', ?, ?)",
                                     (r_user, hash_pw(r_pw), r_name.strip(), assigned_title, r_cell.strip(), r_email.strip(), _dt.now().strftime("%Y-%m-%d %H:%M"), assigned_role))""", 1)
t = t.replace("CUR_USER = st.session_state.auth_user", """CUR_USER = st.session_state.auth_user
def get_cur_role():
    conn = sqlite3.connect(DB_PATH)
    r = conn.execute("SELECT role FROM users WHERE username=?", (CUR_USER,)).fetchone()
    conn.close()
    return r[0] if (r and r[0]) else ("Admin" if CUR_USER == "bryce" else "Sales")
CUR_ROLE = get_cur_role()""")
admin_box = """    if CUR_ROLE == "Admin":
        with st.expander("👑 Creator Admin: Manage Team Roles"):
            conn = sqlite3.connect(DB_PATH)
            u_rows = conn.execute("SELECT username, full_name, role FROM users ORDER BY full_name").fetchall()
            conn.close()
            u_map = {f"{fn} (@{un}) [{rl}]": un for un, fn, rl in u_rows}
            pick_u = st.selectbox("Select Employee", list(u_map.keys()), key="adm_u")
            pick_r = st.selectbox("Assign Role", ["Sales", "Sales Manager", "Finance", "Admin"], key="adm_r")
            if st.button("Update Role", use_container_width=True):
                conn = sqlite3.connect(DB_PATH)
                conn.execute("UPDATE users SET role=?, title=? WHERE username=?", (pick_r, pick_r if pick_r != "Admin" else "Sales Consultant / Creator", u_map[pick_u]))
                conn.commit()
                conn.close()
                st.success("Role updated!")
                st.rerun()
    if st.button("🚪 Sign Out"""
t = t.replace('    if st.button("🚪 Sign Out', admin_box, 1)
open(p, "w").write(t)
print("✅ RBAC BLOCK 1 OK")
