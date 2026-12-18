import sqlite3, datetime
import pandas as pd
import streamlit as st

def _sync_scoreboard_with_users(conn):
    cols = [c[1] for c in conn.execute("PRAGMA table_info(team_scoreboard)").fetchall()]
    if not cols or "username" not in cols:
        old = []
        if cols:
            old = conn.execute("SELECT sort_order, rep_name, goal, new_units, used_units FROM team_scoreboard ORDER BY sort_order ASC, id ASC").fetchall()
            conn.execute("DROP TABLE team_scoreboard")
        conn.execute("CREATE TABLE team_scoreboard (id INTEGER PRIMARY KEY AUTOINCREMENT, sort_order INTEGER, username TEXT, rep_name TEXT, goal REAL DEFAULT 15.0, new_units REAL DEFAULT 0.0, used_units REAL DEFAULT 0.0)")
        for idx, r in enumerate(old):
            conn.execute("INSERT INTO team_scoreboard (sort_order, username, rep_name, goal, new_units, used_units) VALUES (?, ?, ?, ?, ?, ?)", (idx, "", r[1], float(r[2] or 15.0), float(r[3] or 0.0), float(r[4] or 0.0)))
        conn.commit()

    # Pull active employees from users table
    try:
        u_rows = conn.execute("SELECT username, full_name, role, unit_goal FROM users ORDER BY full_name ASC").fetchall()
    except Exception:
        u_rows = []

    if u_rows:
        active_map = {str(u).strip().lower(): (str(fn).strip(), float(str(ug or 15.0).strip() or 15.0)) for u, fn, _, ug in u_rows}
        existing = conn.execute("SELECT id, username, rep_name FROM team_scoreboard").fetchall()
        existing_by_user = {str(u).strip().lower(): r_id for r_id, u, _ in existing if str(u or "").strip()}
        existing_by_name = {str(nm).strip().lower(): r_id for r_id, _, nm in existing if str(nm or "").strip()}

        # Remove rows tied to terminated users no longer in users table
        for r_id, u, _ in existing:
            u_clean = str(u or "").strip().lower()
            if u_clean and u_clean not in active_map:
                conn.execute("DELETE FROM team_scoreboard WHERE id=?", (r_id,))

        # Auto-add new hires from users table (and link unlinked rows with matching name)
        max_ord = conn.execute("SELECT COALESCE(MAX(sort_order), -1) FROM team_scoreboard").fetchone()[0]
        for u_clean, (full_nm, u_goal) in active_map.items():
            if u_clean in existing_by_user:
                conn.execute("UPDATE team_scoreboard SET goal=?, rep_name=COALESCE(NULLIF(TRIM(rep_name), ''), ?) WHERE id=?", (u_goal, full_nm, existing_by_user[u_clean]))
            elif full_nm.lower() in existing_by_name:
                conn.execute("UPDATE team_scoreboard SET username=?, goal=? WHERE id=?", (u_clean, u_goal, existing_by_name[full_nm.lower()]))
            else:
                max_ord += 1
                conn.execute("INSERT INTO team_scoreboard (sort_order, username, rep_name, goal, new_units, used_units) VALUES (?, ?, ?, ?, 0.0, 0.0)", (max_ord, u_clean, full_nm, u_goal))
        conn.commit()

def _save_df(conn, df_in):
    existing_by_name = {str(nm).strip().lower(): str(u or "").strip() for nm, u in conn.execute("SELECT rep_name, username FROM team_scoreboard").fetchall()}
    user_by_full = {str(fn).strip().lower(): str(u or "").strip() for fn, u in conn.execute("SELECT full_name, username FROM users").fetchall()}
    clean_df = df_in.dropna(subset=["Name"])
    conn.execute("DELETE FROM team_scoreboard")
    for idx, r in clean_df.iterrows():
        nm = str(r["Name"]).strip()
        if not nm:
            continue
        g_val = pd.to_numeric(r["Goal"], errors="coerce")
        n_val = pd.to_numeric(r["New"], errors="coerce")
        u_val = pd.to_numeric(r["Used"], errors="coerce")
        g = 15.0 if pd.isna(g_val) else float(g_val)
        n = 0.0 if pd.isna(n_val) else float(n_val)
        u = 0.0 if pd.isna(u_val) else float(u_val)
        raw_u = str(r["username"]).strip() if "username" in r and pd.notna(r["username"]) else ""
        uname = raw_u or existing_by_name.get(nm.lower(), "") or user_by_full.get(nm.lower(), "")
        conn.execute("INSERT INTO team_scoreboard (sort_order, username, rep_name, goal, new_units, used_units) VALUES (?, ?, ?, ?, ?, ?)", (int(idx), uname, nm, g, n, u))
        if uname:
            g_str = f"{g:g}"
            conn.execute("UPDATE users SET unit_goal=? WHERE LOWER(username)=LOWER(?)", (g_str, uname))
    conn.commit()

def render_team_scoreboard(db_path, cur_user, cur_role):
    conn = sqlite3.connect(db_path)
    _sync_scoreboard_with_users(conn)

    allowed = {"admin", "gm", "sales manager", "finance", "manager"}
    can_edit = (str(cur_role or "").strip().lower() in allowed) or (str(cur_user or "").strip().lower() == "bryce")

    month_lbl = datetime.datetime.now().strftime("%B %Y")
    st.subheader(f"📊 Generations Ford — Team Sales Scoreboard ({month_lbl})")

    rows = conn.execute("SELECT username, rep_name, goal, new_units, used_units FROM team_scoreboard ORDER BY sort_order ASC, id ASC").fetchall()
    df = pd.DataFrame(rows, columns=["username", "Name", "Goal", "New", "Used"]) if rows else pd.DataFrame(columns=["username", "Name", "Goal", "New", "Used"])
    df["username"] = df["username"].fillna("").astype(str)
    df["Goal"] = pd.to_numeric(df["Goal"], errors="coerce").fillna(15.0).astype(float)
    df["New"] = pd.to_numeric(df["New"], errors="coerce").fillna(0.0).astype(float)
    df["Used"] = pd.to_numeric(df["Used"], errors="coerce").fillna(0.0).astype(float)

    if can_edit:
        st.caption("✏️ **Auto-Synced with Team Roster & Auto-Saved:** Edit any name to a nickname, or update Goal / New / Used (including 0.5 half-points)—everything stays linked to each salesperson automatically.")
        edited = st.data_editor(
            df[["username", "Name", "Goal", "New", "Used"]],
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "username": None,
                "Name": st.column_config.TextColumn("Salesperson / Nickname", required=True, width="medium"),
                "Goal": st.column_config.NumberColumn("Monthly Goal", min_value=0.0, max_value=100.0, step=0.5, default=15.0, format="%.1f"),
                "New": st.column_config.NumberColumn("New", min_value=0.0, max_value=100.0, step=0.5, default=0.0, format="%.1f"),
                "Used": st.column_config.NumberColumn("Used", min_value=0.0, max_value=100.0, step=0.5, default=0.0, format="%.1f"),
            },
            key=f"sb_editor_{len(df)}_{df['Goal'].sum()}_{df['New'].sum()}_{df['Used'].sum()}"
        )
        if not edited.reset_index(drop=True).equals(df[["username", "Name", "Goal", "New", "Used"]].reset_index(drop=True)):
            _save_df(conn, edited)
            st.rerun()

        c_save, c_rst = st.columns([2, 1])
        if c_save.button("💾 Save Scoreboard", type="primary", use_container_width=True):
            _save_df(conn, edited)
            st.success("Goals & Sales saved!")
            st.rerun()
        if c_rst.button("🔄 New Month Reset (Zero New/Used)", use_container_width=True):
            conn.execute("UPDATE team_scoreboard SET new_units=0.0, used_units=0.0")
            conn.commit()
            st.rerun()

        calc_df = edited.dropna(subset=["Name"]).copy()
    else:
        st.caption("👀 Live Showroom Pacing Board (Editable by Admin, Sales Manager & Finance)")
        calc_df = df.copy()

    calc_df["Goal"] = pd.to_numeric(calc_df["Goal"], errors="coerce").fillna(15.0).astype(float)
    calc_df["New"] = pd.to_numeric(calc_df["New"], errors="coerce").fillna(0.0).astype(float)
    calc_df["Used"] = pd.to_numeric(calc_df["Used"], errors="coerce").fillna(0.0).astype(float)
    calc_df["Total"] = calc_df["New"] + calc_df["Used"]
    calc_df["% to Goal"] = calc_df.apply(lambda r: f"{(r['Total'] / r['Goal'] * 100):.0f}%" if r["Goal"] > 0 else "0%", axis=1)

    tot_g = float(calc_df["Goal"].sum()) if len(calc_df) else 0.0
    tot_n = float(calc_df["New"].sum()) if len(calc_df) else 0.0
    tot_u = float(calc_df["Used"].sum()) if len(calc_df) else 0.0
    tot_all = tot_n + tot_u
    tot_pct = f"{(tot_all / tot_g * 100):.0f}%" if tot_g > 0 else "0%"

    st.markdown("### 🏆 Live Standings & Store Totals")
    totals_row = pd.DataFrame([{"Name": "STORE TOTALS", "Goal": tot_g, "New": tot_n, "Used": tot_u, "Total": tot_all, "% to Goal": tot_pct}])
    board_df = pd.concat([calc_df[["Name", "Goal", "New", "Used", "Total", "% to Goal"]], totals_row], ignore_index=True)
    st.dataframe(board_df, use_container_width=True, hide_index=True)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Store Goal", f"{tot_g:g} cars")
    m2.metric("Total New", f"{tot_n:g} cars")
    m3.metric("Total Used", f"{tot_u:g} cars")
    m4.metric("Grand Total Sold", f"{tot_all:g} cars ({tot_pct})")

    conn.close()
