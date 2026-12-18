import os, sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generations_data.db")
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()
cols = [r[1] for r in c.execute("PRAGMA table_info(pushed_pencils)").fetchall()]
for col_name, col_def in [("msrp", "REAL DEFAULT 0"), ("gov_fee", "REAL DEFAULT 124.0"), ("down_tiers", "TEXT DEFAULT '5000,10000,15000'")]:
    if col_name not in cols:
        c.execute(f"ALTER TABLE pushed_pencils ADD COLUMN {col_name} {col_def}")
conn.commit()
conn.close()

code = '''with tabs[7]:
    st.subheader("🧮 Generations Ford Desking & Four-Square Pencil")
    st.caption(f"Logged in as: **{rep_name}** • Role: **{CUR_ROLE}**")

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
            for term in (60, 72, 84):
                mr = (rate_v / 100) / 12
                pmt = (af / term) if mr == 0 else af * (mr * (1 + mr) ** term) / ((1 + mr) ** term - 1)
                low_p, high_p = max(int(pmt - 10), 0), int(pmt + 10)
                hi_bg = "background:#CBD5E1;font-weight:800;" if (idx_d == 0 and term == 84) else "font-weight:700;"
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
                            <tr style="background:#CBD5E1;color:#0F172A;"><th style="border:1px solid #64748B;padding:10px;">Purchase</th><th style="border:1px solid #64748B;padding:10px;">60 Months</th><th style="border:1px solid #64748B;padding:10px;">72 Months</th><th style="border:1px solid #64748B;padding:10px;">84 Months</th></tr>
                            <tr style="background:#E2E8F0;font-size:0.82rem;color:#334155;"><th style="border:1px solid #64748B;padding:4px;">$ Down</th><th style="border:1px solid #64748B;padding:4px;">Est. $/Monthly</th><th style="border:1px solid #64748B;padding:4px;">Est. $/Monthly</th><th style="border:1px solid #64748B;padding:4px;">Est. $/Monthly</th></tr>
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
        st.markdown(sheet_html, unsafe_allow_html=True)
'''
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "new_tab8.txt"), "w").write(code)
print("✅ FS BLOCK 1 OK")
