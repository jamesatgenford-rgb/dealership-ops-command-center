import os

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
t = open(p).read()

old_gs = """def get_setting(key):
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return row[0] if row else ""

def set_setting(key, value):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()"""

new_gs = """def get_setting(key):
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
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()"""

t = t.replace(old_gs, new_gs, 1)
t = t.replace("SELECT COUNT(*), COALESCE(SUM(gross), 0) FROM leads WHERE status='sold'", "SELECT COUNT(*), COALESCE(SUM(gross), 0) FROM leads WHERE status='sold' AND owner_user=CUR_USER")
t = t.replace('pd.read_sql_query("SELECT * FROM checklist", conn)', 'pd.read_sql_query("SELECT * FROM checklist WHERE owner_user=?", conn, params=(CUR_USER,))')
t = t.replace('conn.execute("UPDATE checklist SET done=0")', 'conn.execute("UPDATE checklist SET done=0 WHERE owner_user=?", (CUR_USER,))')
t = t.replace('conn.execute("UPDATE checklist SET done=1")', 'conn.execute("UPDATE checklist SET done=1 WHERE owner_user=?", (CUR_USER,))')
t = t.replace('INSERT INTO checklist (category, task, done) VALUES (?, ?, 0)', 'INSERT INTO checklist (category, task, done, owner_user) VALUES (?, ?, 0, "' + '" + CUR_USER + "' + '")')
t = t.replace('pd.read_sql_query("SELECT id, name, phone, vehicle, score, priority, status, next_action, gross FROM leads ORDER BY id DESC", conn)', 'pd.read_sql_query("SELECT id, name, phone, vehicle, score, priority, status, next_action, gross FROM leads WHERE owner_user=? ORDER BY id DESC", conn, params=(CUR_USER,))')
t = t.replace('INSERT INTO leads (name, phone, email, vehicle, source, score, priority, status, next_action, notes, gross, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', 'INSERT INTO leads (name, phone, email, vehicle, source, score, priority, status, next_action, notes, gross, created_at, owner_user) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "' + '" + CUR_USER + "' + '")')
t = t.replace('with st.expander("⚙️ Rep Profile & Free AI Key"):', 'if st.button("🚪 Sign Out (" + CUR_USER + ")", use_container_width=True):\n        st.session_state.auth_user = None\n        st.rerun()\n    with st.expander("⚙️ Rep Profile & Free AI Key"):')
t = t.replace('"📊 9. VinSolutions CRM"])', '"📊 9. VinSolutions CRM", "💬 10. Team Chat & DMs"])')

chat_tab = """
with tabs[9]:
    st.subheader("💬 Generations Ford Showroom Group Chat & Private DMs")
    ch1, ch2 = st.columns(2)
    conn = sqlite3.connect(DB_PATH)
    all_users = conn.execute("SELECT username, full_name FROM users ORDER BY full_name").fetchall()
    conn.close()
    with ch1:
        st.markdown("#### 📢 Showroom Floor Group Chat")
        if st.button("🔄 Refresh Messages", key="ref_grp"):
            st.rerun()
        conn = sqlite3.connect(DB_PATH)
        grp_msgs = conn.execute("SELECT sender_name, body, sent_at FROM messages WHERE recipient_user='ALL' ORDER BY id DESC LIMIT 30").fetchall()
        conn.close()
        with st.container(height=360, border=True):
            for s_name, b_txt, s_time in reversed(grp_msgs):
                st.markdown(f"**{s_name}** `{s_time}`: {b_txt}")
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
            sel_label = st.selectbox("Select Coworker:", list(coworkers.keys()))
            target_u = coworkers[sel_label]
            conn = sqlite3.connect(DB_PATH)
            dm_msgs = conn.execute("SELECT sender_name, body, sent_at FROM messages WHERE (sender_user=? AND recipient_user=?) OR (sender_user=? AND recipient_user=?) ORDER BY id DESC LIMIT 30", (CUR_USER, target_u, target_u, CUR_USER)).fetchall()
            conn.close()
            with st.container(height=300, border=True):
                for s_name, b_txt, s_time in reversed(dm_msgs):
                    st.markdown(f"**{s_name}** `{s_time}`: {b_txt}")
            with st.form("dm_chat_form", clear_on_submit=True):
                dm_txt = st.text_input("Private message...")
                if st.form_submit_button("Send Private DM", use_container_width=True) and dm_txt.strip():
                    conn = sqlite3.connect(DB_PATH)
                    conn.execute("INSERT INTO messages (sender_user, sender_name, recipient_user, body, sent_at) VALUES (?, ?, ?, ?, ?)", (CUR_USER, rep_name, target_u, dm_txt.strip(), datetime.now().strftime("%b %d, %I:%M %p")))
                    conn.commit()
                    conn.close()
                    st.rerun()
"""
open(p, "w").write(t + "\n" + chat_tab)
print("PART B OK")
