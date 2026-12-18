import os

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
t = open(p).read()

auth_block = """init_db()
from team_db import init_team_db, hash_pw, seed_user_checklist
init_team_db()

if "auth_user" not in st.session_state:
    st.session_state.auth_user = None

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
                if r_code.strip().upper() != "FORD34":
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
                        conn.execute("INSERT INTO users VALUES (?, ?, ?, 'Sales Consultant', ?, '304-562-3315', ?, 15, '', ?)",
                                     (r_user, hash_pw(r_pw), r_name.strip(), r_cell.strip(), r_email.strip(), _dt.now().strftime("%Y-%m-%d %H:%M")))
                        conn.commit()
                        st.session_state.auth_user = r_user
                        seed_user_checklist(r_user)
                        st.success("Account created!")
                        st.rerun()
                    conn.close()
    st.stop()

CUR_USER = st.session_state.auth_user
"""
t = t.replace("init_db()", auth_block, 1)
open(p, "w").write(t)
print("PART A OK")
