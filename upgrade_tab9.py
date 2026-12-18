import os

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
t = open(p).read()

idx9 = t.find("with tabs[8]:")
idx10 = t.find("with tabs[9]:")

new_tab9 = '''with tabs[8]:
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

'''

if idx9 != -1 and idx10 != -1:
    open(p, "w").write(t[:idx9] + new_tab9 + t[idx10:])
    print("✅ TAB 9 VINSOLUTIONS BRIDGE READY!")
