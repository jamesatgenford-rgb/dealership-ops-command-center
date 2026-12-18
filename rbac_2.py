import os

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
t = open(p).read()
idx8 = t.find("with tabs[7]:")
idx9 = t.find("with tabs[8]:")

new_tab8 = '''with tabs[7]:
    st.subheader("🧮 Desking & WV 6% Trade-In Pencil")
    st.caption(f"Logged in as: **{rep_name}** • Role: **{CUR_ROLE}**")
    if CUR_ROLE in ("Admin", "Sales Manager", "Finance"):
        st.success("🔓 **Desk Access Unlocked:** Build a pencil below and push it directly to any salesperson.")
        dc1, dc2 = st.columns(2)
        with dc1:
            sale_price = st.number_input("Vehicle Selling Price ($)", min_value=1000, value=48500, step=500)
            trade_allowance = st.number_input("Trade-In Allowance ($)", min_value=0, value=14000, step=500)
            trade_payoff = st.number_input("Trade-In Payoff Owed ($)", min_value=0, value=6000, step=500)
            cash_down = st.number_input("Customer Cash Down ($)", min_value=0, value=2500, step=500)
            doc_fees = st.number_input("WV Doc, Title & Lien Fees ($)", min_value=0, value=575, step=25)
            apr = st.slider("Estimated APR (%)", min_value=0.0, max_value=24.9, value=6.99, step=0.25)
            wv_credit = st.checkbox("Apply WV 6% Trade-In Sales Tax Credit", value=True)
        with dc2:
            taxable = max(sale_price - (trade_allowance if wv_credit else 0), 0)
            wv_tax = taxable * 0.06
            tax_saved = (trade_allowance * 0.06) if wv_credit else 0
            amt_fin = max(sale_price + wv_tax + doc_fees - (trade_allowance - trade_payoff) - cash_down, 0)
            m1, m2, m3 = st.columns(3)
            m1.metric("WV Sales Tax (6%)", f"${wv_tax:,.2f}")
            m2.metric("Tax Saved via Trade", f"${tax_saved:,.2f}")
            m3.metric("Total Amount Financed", f"${amt_fin:,.2f}")
            pay_rows = []
            for term in (48, 60, 72, 84):
                r = (apr / 100) / 12
                pmt = (amt_fin / term) if r == 0 else amt_fin * (r * (1 + r) ** term) / ((1 + r) ** term - 1)
                pay_rows.append({"Term": f"{term} Months", "Estimated Payment": f"${pmt:,.2f} / mo"})
            st.table(pd.DataFrame(pay_rows))
        st.divider()
        st.markdown("#### 📤 Push This Pencil Directly to a Salesperson")
        conn = sqlite3.connect(DB_PATH)
        reps = conn.execute("SELECT username, full_name FROM users ORDER BY full_name").fetchall()
        conn.close()
        rep_map = {f"{fn} (@{un})": un for un, fn in reps}
        with st.form("push_pencil_form", clear_on_submit=True):
            pc1, pc2, pc3 = st.columns(3)
            target_rep = pc1.selectbox("Send to Salesperson *", list(rep_map.keys()))
            p_cust = pc2.text_input("Customer Name *", placeholder="e.g., Mike Johnson")
            p_veh = pc3.text_input("Vehicle / Stock # *", placeholder="e.g., 2026 F-150 XLT")
            p_notes = st.text_input("Desk Notes / Stips (Optional)")
            if st.form_submit_button("🚀 Push Pencil to Salesperson", use_container_width=True) and p_cust.strip() and p_veh.strip():
                conn = sqlite3.connect(DB_PATH)
                conn.execute("INSERT INTO pushed_pencils (target_user, pushed_by, customer_name, vehicle, sale_price, trade_allowance, trade_payoff, cash_down, doc_fees, apr, wv_credit, manager_notes, pushed_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                             (rep_map[target_rep], f"{rep_name} ({CUR_ROLE})", p_cust.strip(), p_veh.strip(), sale_price, trade_allowance, trade_payoff, cash_down, doc_fees, apr, int(wv_credit), p_notes.strip(), datetime.now().strftime("%b %d, %I:%M %p")))
                conn.commit()
                conn.close()
                st.success(f"✅ Pencil pushed to {target_rep}!")
    else:
        st.info("🔒 **Sales View:** Desking is restricted to Sales Managers & Finance. Any pencil pushed to you appears live below.")

    st.divider()
    st.markdown("#### 📋 Active Pushed Pencils (Auto-Updates Every 3 Seconds)")
    @st.fragment(run_every=3)
    def show_pushed_pencils():
        conn = sqlite3.connect(DB_PATH)
        if CUR_ROLE in ("Admin", "Sales Manager", "Finance"):
            rows = conn.execute("SELECT id, target_user, pushed_by, customer_name, vehicle, sale_price, trade_allowance, trade_payoff, cash_down, doc_fees, apr, wv_credit, manager_notes, pushed_at FROM pushed_pencils ORDER BY id DESC LIMIT 15").fetchall()
        else:
            rows = conn.execute("SELECT id, target_user, pushed_by, customer_name, vehicle, sale_price, trade_allowance, trade_payoff, cash_down, doc_fees, apr, wv_credit, manager_notes, pushed_at FROM pushed_pencils WHERE target_user=? ORDER BY id DESC LIMIT 15", (CUR_USER,)).fetchall()
        conn.close()
        if not rows:
            st.caption("No pencils pushed yet.")
            return
        for r in rows:
            pid, t_user, p_by, c_name, veh, sp, ta, tp, cd, df, rate, wvc, notes, pat = r
            wv_tax = max(sp - (ta if wvc else 0), 0) * 0.06
            amt_fin = max(sp + wv_tax + df - (ta - tp) - cd, 0)
            with st.container(border=True):
                st.markdown(f"### 🚘 {c_name} — {veh}")
                st.caption(f"Pushed by **{p_by}** • Assigned to **@{t_user}** • `{pat}`")
                if notes:
                    st.warning(f"📝 **Desk Note:** {notes}")
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Selling Price", f"${sp:,.0f}")
                c2.metric("Trade Allowance", f"${ta:,.0f}")
                c3.metric("Cash Down", f"${cd:,.0f}")
                c4.metric("Amount Financed", f"${amt_fin:,.2f}")
                p_cols = st.columns(4)
                for idx_t, term in enumerate((48, 60, 72, 84)):
                    mr = (rate / 100) / 12
                    pmt = (amt_fin / term) if mr == 0 else amt_fin * (mr * (1 + mr) ** term) / ((1 + mr) ** term - 1)
                    p_cols[idx_t].metric(f"{term} Mos", f"${pmt:,.2f}/mo")
    show_pushed_pencils()

'''
if idx8 != -1 and idx9 != -1:
    open(p, "w").write(t[:idx8] + new_tab8 + t[idx9:])
    print("✅ RBAC BLOCK 2 OK — LAUNCHING!")
