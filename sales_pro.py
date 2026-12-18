import io, sqlite3, datetime
import streamlit as st

def render_sales_pro_suite(db_path, cur_user, rep_name, cell_phone, work_phone):
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS sales_leads (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_user TEXT, cust_name TEXT, cust_phone TEXT, vehicle TEXT, source TEXT, status TEXT, est_comm REAL DEFAULT 0, notes TEXT, updated_at TEXT)")
    conn.commit()
    st.subheader("🚀 Salesman Floor Toolkit — Pipeline, Human Texts & Quick OTD")
    mp = datetime.datetime.now().strftime("%Y-%m")
    rows = conn.execute("SELECT id, cust_name, cust_phone, vehicle, source, status, est_comm, notes, updated_at FROM sales_leads WHERE owner_user=? ORDER BY id DESC", (cur_user,)).fetchall()
    sold = [r for r in rows if r[5] == "Sold / Delivered" and (r[8] or "").startswith(mp)]
    act = [r for r in rows if r[5] not in ("Sold / Delivered", "Lost / Dead")]
    appts = [r for r in rows if r[5] == "Appointment Set"]
    comm = sum(float(r[6] or 0) for r in sold)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Sold This Month", f"{len(sold)} units")
    m2.metric("Month Comm. Logged", f"${comm:,.0f}")
    m3.metric("Active Prospects", f"{len(act)}")
    m4.metric("Appointments Set", f"{len(appts)}")
    st.divider()
    t_pipe, t_sms, t_otd, t_card = st.tabs(["📋 Lead Pipeline & Sold Log", "💬 Person-to-Person Texts", "🧮 Fast WV OTD Text Quote", "📲 Digital Business Card"])
    with t_pipe:
        with st.form("add_lead_form", clear_on_submit=True):
            c1, c2, c3 = st.columns([1.4, 1.2, 1.6])
            l_name = c1.text_input("Customer Name", placeholder="John Smith")
            l_phone = c2.text_input("Phone / Messenger", placeholder="304-555-1234")
            l_veh = c3.text_input("Vehicle of Interest", placeholder="2026 ROUSH F-150 / Bronco")
            c4, c5, c6 = st.columns([1.2, 1.2, 1])
            l_src = c4.selectbox("Source", ["FB Marketplace", "Fresh Up / Lot", "Phone / Internet", "Be-Back", "Referral"])
            l_stat = c5.selectbox("Stage", ["Hot Follow-Up", "Appointment Set", "Test Drove / Working", "Sold / Delivered", "Lost / Dead"])
            l_comm = c6.number_input("Est. Comm ($)", min_value=0, value=350, step=50)
            l_note = st.text_input("Quick Note", placeholder="Trading 2021 Tacoma, wants under $680/mo")
            if st.form_submit_button("➕ Save Prospect / Deal", use_container_width=True) and l_name.strip():
                now_s = datetime.datetime.now().strftime("%Y-%m-%d %I:%M %p")
                conn.execute("INSERT INTO sales_leads (owner_user, cust_name, cust_phone, vehicle, source, status, est_comm, notes, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (cur_user, l_name.strip(), l_phone.strip(), l_veh.strip(), l_src, l_stat, float(l_comm), l_note.strip(), now_s))
                conn.commit()
                st.rerun()
        stages = ["Hot Follow-Up", "Appointment Set", "Test Drove / Working", "Sold / Delivered", "Lost / Dead"]
        for r_id, r_name, r_ph, r_veh, r_src, r_st, r_cm, r_nt, r_up in rows:
            if r_st == "Lost / Dead": continue
            with st.container(border=True):
                hc1, hc2, hc3 = st.columns([3, 1.3, 0.7])
                hc1.markdown(f"**{r_name}** ({r_ph or 'No phone'}) — **{r_veh or 'TBD'}** · `{r_src}`")
                if r_nt: hc1.caption(f"📝 {r_nt} · {r_up}")
                new_st = hc2.selectbox("Stage", stages, index=stages.index(r_st) if r_st in stages else 0, key=f"st_{r_id}", label_visibility="collapsed")
                if new_st != r_st:
                    conn.execute("UPDATE sales_leads SET status=?, updated_at=? WHERE id=?", (new_st, datetime.datetime.now().strftime("%Y-%m-%d %I:%M %p"), r_id))
                    conn.commit(); st.rerun()
                if hc3.button("🗑️", key=f"dl_ld_{r_id}"):
                    conn.execute("DELETE FROM sales_leads WHERE id=?", (r_id,)); conn.commit(); st.rerun()
    with t_sms:
        sc1, sc2, sc3 = st.columns(3)
        cf = sc1.text_input("Buyer First Name", placeholder="Mike", key="sms_fn") or "hey"
        cv = sc2.text_input("Vehicle", placeholder="that F-150", key="sms_vh") or "that ride"
        scen = sc3.selectbox("Situation", ["FB Marketplace Reply", "Walkaround Video Offer", "Post-Test-Drive Check-In", "No-Show Rescue", "Trade-In Reach-Out"])
        fn = cf.strip().capitalize() if cf != "hey" else "Hey"
        if scen == "FB Marketplace Reply":
            msg = f"{fn}, {rep_name} here from Hurricane — saw you checking out {cv}. It is still on the lot right now. Want me to shoot you a quick walkaround video so you can see how clean it is? My cell is {cell_phone}."
        elif scen == "Walkaround Video Offer":
            msg = f"{fn}, standing right next to {cv} on the lot in Hurricane — pics do not do it justice. Want me to text you a quick 30-second walkaround clip? — {rep_name} ({cell_phone})"
        elif scen == "Post-Test-Drive Check-In":
            msg = f"{fn}, appreciate you coming out to drive {cv} earlier! Zero pressure — just wanted to make sure you had my direct cell ({cell_phone}) if any questions pop up tonight. — {rep_name}"
        elif scen == "No-Show Rescue":
            msg = f"{fn}, figured life got crazy today — no problem at all! Still have the keys to {cv} set aside here in Hurricane. Want to aim for tomorrow or another day? — {rep_name} ({cell_phone})"
        else:
            msg = f"{fn}, {rep_name} over in Hurricane — we have been aggressive on clean trades this week and I thought of your ride. If you ever want a real ballpark number with zero runaround, text me the VIN or miles here ({cell_phone})."
        st.text_area("Copy & Paste Text (100% Person-to-Person)", value=msg, height=120, key="sms_out")
    with t_otd:
        oc1, oc2, oc3, oc4 = st.columns(4)
        vp = oc1.number_input("Vehicle Price ($)", min_value=0, value=45000, step=500, key="otd_p")
        tr = oc2.number_input("Trade Allowance ($)", min_value=0, value=0, step=500, key="otd_tr")
        po = oc3.number_input("Trade Payoff ($)", min_value=0, value=0, step=500, key="otd_po")
        dn = oc4.number_input("Cash Down ($)", min_value=0, value=2000, step=500, key="otd_dn")
        oc5, oc6, oc7 = st.columns(3)
        apr = oc5.number_input("Est. APR (%)", min_value=0.0, max_value=29.9, value=6.9, step=0.25, key="otd_apr")
        term = oc6.selectbox("Term (Months)", [48, 60, 72, 75, 84], index=2, key="otd_term")
        doc = oc7.number_input("Doc + WV Title/Lien ($)", min_value=0, value=615, step=25, key="otd_doc")
        tax = round(max(0.0, float(vp - tr)) * 0.06, 2)
        otd = round(vp + tax + doc, 2)
        fin = max(0.0, round(otd - tr + po - dn, 2))
        rm = (apr / 100.0) / 12.0
        pmt = (fin * (rm * ((1 + rm) ** term)) / (((1 + rm) ** term) - 1)) if (fin > 0 and rm > 0) else (fin / term if fin > 0 else 0.0)
        q1, q2, q3 = st.columns(3)
        q1.metric("WV 6% Tax (After Trade)", f"${tax:,.2f}")
        q2.metric("Out-The-Door Total", f"${otd:,.2f}")
        q3.metric(f"Est. Payment ({term} mo)", f"${pmt:,.0f}/mo")
        t_ln = f"Less Trade: -${tr:,.0f} (Saves ${tr*0.06:,.0f} in WV tax!)\n" if tr > 0 else ""
        p_ln = f"Trade Payoff: +${po:,.0f}\n" if po > 0 else ""
        q_txt = f"Here are the real numbers so there are no surprises:\nSale Price: ${vp:,.0f}\n{t_ln}WV 6% Tax + Doc/Title: ${(tax+doc):,.0f}\nOut-The-Door Total: ${otd:,.0f}\n{p_ln}With ${dn:,.0f} down, right around ${pmt:,.0f}/mo ({term} mos @ {apr:.2f}% est. APR).\nLet me know how that looks! — {rep_name} ({cell_phone})"
        st.text_area("Ready-to-Send OTD / Payment Text", value=q_txt, height=165, key="otd_box")
    with t_card:
        vc1, vc2 = st.columns([1, 2])
        pts = rep_name.strip().split(" ", 1)
        vcard = f"BEGIN:VCARD\nVERSION:3.0\nN:{pts[1] if len(pts)>1 else ''};{pts[0]};;;\nFN:{rep_name} - Generations Ford\nORG:Generations Ford\nTITLE:Sales Consultant\nTEL;TYPE=CELL,VOICE:{cell_phone}\nTEL;TYPE=WORK,VOICE:{work_phone}\nADR;TYPE=WORK:;;201 Orchard Park Rd;Hurricane;WV;25526;USA\nEND:VCARD"
        try:
            import qrcode
            buf = io.BytesIO()
            qrcode.make(vcard).save(buf, format="PNG")
            vc1.image(buf.getvalue(), caption="Scan to save contact", width=200)
        except Exception:
            vc1.info("QR ready")
        vc2.markdown(f"### {rep_name} — Generations Ford")
        vc2.write(f"📱 **Cell:** {cell_phone} | ☎️ **Work:** {work_phone}")
        vc2.write("📍 **201 Orchard Park Rd, Hurricane, WV 25526 (I-64 Exit 34)**")
        vc2.text_area("1-Click Handshake Text", value=f"Hey! It is {rep_name} from Generations Ford in Hurricane (I-64 Exit 34). Saving my direct cell ({cell_phone}) in your texts so you have it anytime!", height=95, key="vc_sms")
    st.divider()
    st.markdown("### 📱 Scan to Open Generations Ford App on Phone")
    try:
        import os, qrcode
        lt = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "launch_team.py")).read()
        dom = [l.split("=")[1].strip().strip("\"\x27") for l in lt.splitlines() if "STATIC_DOMAIN" in l and "=" in l][0]
        app_url = dom if dom.startswith("http") else f"https://{dom}"
        aq1, aq2 = st.columns([1, 2])
        b_app = io.BytesIO()
        qrcode.make(app_url).save(b_app, format="PNG")
        aq1.image(b_app.getvalue(), caption="Scan to launch App on Mobile", width=200)
        aq2.write(f"**Direct Mobile Link:** `{app_url}`")
        aq2.caption("Tip: After scanning on iPhone or Android, tap **Share → Add to Home Screen** so it acts like a native app icon on your phone!")
    except Exception:
        pass
    conn.close()
