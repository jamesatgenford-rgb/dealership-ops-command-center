import re
import sqlite3
import streamlit as st
import streamlit.components.v1 as components
from core.deal_jacket import DealJacketRepository, MANAGER_ROLES, WV_DEAL_JACKET_SECTIONS, build_printable_deal_jacket_html

def render_crm_tab(db_path: str, cur_user: str, cur_role: str, rep_name: str) -> None:
    dj_repo = DealJacketRepository(db_path)
    is_mgr = (cur_role in MANAGER_ROLES) or (cur_user == "bryce")
    st.subheader("\U0001F3C1 UpGrid CRM - Customer Dashboard & Official Deal Jackets")
    conn = sqlite3.connect(db_path)
    all_staff = conn.execute("SELECT username, full_name FROM users ORDER BY full_name").fetchall()
    recent_pencils = conn.execute("SELECT id, pushed_by, customer_name, vehicle, sale_price, trade_allowance, trade_payoff, cash_down, doc_fees, apr, wv_credit, manager_notes, pushed_at FROM pushed_pencils WHERE target_user=? ORDER BY id DESC LIMIT 5", (cur_user,)).fetchall()
    conn.close()
    staff_map = {f"{fn} (@{un})": un for un, fn in all_staff} or {f"{rep_name} (@{cur_user})": cur_user}
    rev_staff = {un: f"{fn} (@{un})" for un, fn in all_staff}
    top_c1, top_c2 = st.columns([2.2, 1.5])
    with top_c1:
        view_scope = st.radio("View", ["My Assigned Customers", "Unassigned Incoming Bucket", "All Dealership Deals (Manager Floor)"], horizontal=True, key="crm_scope_radio") if is_mgr else "My Assigned Customers"
    with top_c2:
        search_q = st.text_input("Quick Search (Name, Phone, Stock #)", placeholder="Type name, phone, or stock #...", key="crm_quick_search").strip().lower()
    if is_mgr and view_scope.startswith("Unassigned"):
        all_leads = dj_repo.list_leads("unassigned", include_all=False)
    else:
        all_leads = dj_repo.list_leads(cur_user, include_all=(view_scope.startswith("All")))
    leads_list = [l for l in all_leads if search_q in f"{l.get('name','')} {l.get('phone','')} {l.get('phone_alt','')} {l.get('stock_number','')} {l.get('vehicle','')}".lower()] if search_q else all_leads
    needs_call = [l for l in all_leads if l.get("needs_called") and not l.get("bad_lead")]
    active_cnt = sum(1 for l in all_leads if not l.get("bad_lead") and l.get("status") not in ("sold", "lost"))
    sold_cnt = sum(1 for l in all_leads if l.get("status") == "sold")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Needs Called", len(needs_call))
    m2.metric("Active Deals", active_cnt)
    m3.metric("Sold Units", sold_cnt)
    m4.metric("Total Jackets", len(all_leads))
    if needs_call:
        names_preview = ", ".join(x["name"] for x in needs_call[:5])
        st.error(f"NEEDS CALLED ALERT ({len(needs_call)}): {names_preview}")
    left_col, right_col = st.columns([1.15, 2.45], gap="medium")
    with left_col:
        with st.expander("+ Add Customer (With Duplicate Check)", expanded=(len(all_leads) == 0)):
            with st.form("new_dj_lead_form", clear_on_submit=True):
                l_name = st.text_input("Customer Full Name *")
                l_phone = st.text_input("Cell / Primary Phone *")
                l_phone2 = st.text_input("Home / Work Phone (Optional)")
                l_email = st.text_input("Email Address")
                l_veh = st.text_input("Vehicle (e.g., 2026 F-150 ROUSH)")
                l_stk = st.text_input("Stock # (Optional)")
                l_source = st.selectbox("Lead Source", ("Walk-In / Lot Up", "Phone Up", "Website Lead", "Facebook Marketplace", "Referral"))
                assign_opts = {"Unassigned (Manager Bucket - Hidden from Reps)": "unassigned", f"My Queue ({rep_name})": cur_user}
                assign_opts.update(staff_map)
                picked_owner = st.selectbox("Assign Customer To", list(assign_opts.keys())) if is_mgr else f"My Queue ({rep_name})"
                target_owner = assign_opts.get(picked_owner, cur_user)
                l_notes = st.text_area("Initial Notes", height=64)
                if st.form_submit_button("Save & Open Customer Dashboard", use_container_width=True) and l_name.strip():
                    floor_pool = dj_repo.list_leads(cur_user, include_all=True)
                    dup = next((x for x in floor_pool if (l_phone.strip() and l_phone.strip() in f"{x.get('phone','')} {x.get('phone_alt','')}") or x.get("name", "").strip().lower() == l_name.strip().lower()), None)
                    if dup:
                        st.session_state["selected_crm_lead_id"] = dup["id"]
                        st.warning(f"Matched existing customer {dup['name']} - opened their file!")
                        st.rerun()
                    new_lid = dj_repo.create_lead_with_jacket(name=l_name, phone=l_phone, email=l_email, vehicle=l_veh, source=l_source, score=75, priority="HOT (<5m)", status="new", next_action="Initial outbound call", owner_user=target_owner, author=f"{rep_name} ({cur_role})", phone_alt=l_phone2, stock_number=l_stk, initial_note=l_notes)
                    st.session_state["selected_crm_lead_id"] = new_lid
                    st.rerun()
        if recent_pencils:
            with st.expander("Import Pushed Desk Pencil", expanded=False):
                p_opts = {f"{r[2]} - {r[3]}": r for r in recent_pencils}
                sel_p = st.selectbox("Pencil:", list(p_opts.keys()), key="dj_sync_pick")
                pr = p_opts[sel_p]
                if st.button("Sync Pencil to Customer Deal Jacket", key="sync_to_dj", use_container_width=True):
                    pencil_summary = f"Desk Pencil ({pr[1]}): {pr[3]} | Sale: ${pr[4]:,.0f} | Trade ACV: ${pr[5]:,.0f} | Payoff: ${pr[6]:,.0f} | Down: ${pr[7]:,.0f} | APR: {pr[9]}% | Notes: {pr[11] or 'None'}"
                    existing = next((x for x in all_leads if x.get("name", "").strip().lower() == str(pr[2]).strip().lower()), None)
                    if existing:
                        target_id = existing["id"]
                        dj_repo.add_note(target_id, "Customer File", f"{rep_name} ({cur_role})", pencil_summary)
                    else:
                        target_id = dj_repo.create_lead_with_jacket(name=pr[2], phone="", email="", vehicle=pr[3], source="Desk Pencil", score=85, priority="HOT (<5m)", status="appointment", next_action="Follow up on desk pencil", owner_user=cur_user, author=f"{rep_name} ({cur_role})", initial_note=pencil_summary)
                    dj_repo.update_jacket(target_id, {"trade_acv": pr[5], "trade_payoff": pr[6]})
                    st.session_state["selected_crm_lead_id"] = target_id
                    st.rerun()
        st.markdown("#### Customer Queue (Click Name)")
        if not leads_list:
            st.info("No matching customers.")
        else:
            valid_ids = [l["id"] for l in leads_list]
            if st.session_state.get("selected_crm_lead_id") not in valid_ids:
                st.session_state["selected_crm_lead_id"] = valid_ids[0]
            for ld in leads_list:
                is_sel = (ld["id"] == st.session_state.get("selected_crm_lead_id"))
                tag = "[BAD]" if ld.get("bad_lead") else ("[CALL]" if ld.get("needs_called") else "[OK]")
                btn_lbl = f"{tag} {ld['name']} - {ld['vehicle'] or 'No Vehicle'}"
                if st.button(btn_lbl, key=f"pick_lead_btn_{ld['id']}", use_container_width=True, type=("primary" if is_sel else "secondary")):
                    st.session_state["selected_crm_lead_id"] = ld["id"]
                    st.rerun()
    with right_col:
        from core.deal_jacket import ensure_extended_jacket_columns, save_extended_credit_and_deal
        ensure_extended_jacket_columns(db_path)
        sel_id = st.session_state.get("selected_crm_lead_id")
        jk = dj_repo.get_jacket(sel_id, viewer_user=cur_user, allow_all=is_mgr) if sel_id else None
        if not jk:
            st.info("Click a customer name on the left to open their private workspace & Deal Jacket.")
            return
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        ext_row = dict(conn.execute("SELECT * FROM deal_jackets WHERE lead_id = ?", (sel_id,)).fetchone() or {})
        conn.close()
        jk.update(ext_row)
        if jk.get("bad_lead"):
            st.error(f"BAD LEAD - {jk.get('bad_lead_reason') or 'Marked by management'}")
        phones_list = []
        if str(jk.get("phone") or "").strip():
            phones_list.append(f"Primary: {jk['phone'].strip()}")
        if str(jk.get("phone_alt") or "").strip():
            phones_list.append(f"Alt: {jk['phone_alt'].strip()}")
        phones_disp = " | ".join(phones_list) if phones_list else "No phone on file"
        rep_disp = rev_staff.get(jk["owner_user"], f"@{jk['owner_user']}")
        st.markdown(f"### {jk['name']} ({jk['status'].upper()})")
        st.markdown(f"**Phone(s):** {phones_disp}  |  **Email:** {jk.get('email') or 'None'}  |  **Stock #:** {jk.get('stock_number') or 'TBD'}")
        st.markdown(f"**Assigned Sales Rep:** {rep_disp}  |  **Vehicle of Interest:** {jk.get('vehicle') or 'TBD'}")
        act_key = f"crm_action_mode_{sel_id}"
        if act_key not in st.session_state:
            st.session_state[act_key] = "call"
        b_call, b_text, b_email = st.columns(3)
        if b_call.button("Call", key=f"btn_mode_call_{sel_id}", use_container_width=True, type=("primary" if st.session_state[act_key] == "call" else "secondary")):
            st.session_state[act_key] = "call"
            st.rerun()
        if b_text.button("Text", key=f"btn_mode_text_{sel_id}", use_container_width=True, type=("primary" if st.session_state[act_key] == "text" else "secondary")):
            st.session_state[act_key] = "text"
            st.rerun()
        if b_email.button("Email", key=f"btn_mode_email_{sel_id}", use_container_width=True, type=("primary" if st.session_state[act_key] == "email" else "secondary")):
            st.session_state[act_key] = "email"
            st.rerun()
        mode = st.session_state[act_key]
        if mode == "call":
            with st.form(f"call_log_form_{sel_id}", clear_on_submit=True):
                st.markdown("**Log Customer Call**")
                num_choices = phones_list if phones_list else ["No phone saved in file"]
                c1, c2 = st.columns(2)
                picked_num = c1.selectbox("1. Which number did we call?", num_choices)
                call_outcome = c2.selectbox("2. Did they answer or voicemail?", ["Answered", "Left Voicemail", "No Answer / Busy"])
                call_notes = st.text_input("3. Call Notes *")
                if st.form_submit_button("Save Call Record & Clear Alert", use_container_width=True):
                    dj_repo.log_call(sel_id, f"{rep_name} ({cur_role})", picked_num, call_outcome, call_notes)
                    st.rerun()
        elif mode == "text":
            with st.form(f"text_log_form_{sel_id}", clear_on_submit=True):
                txt_notes = st.text_area("Text Notes *", height=70)
                if st.form_submit_button("Save Text Note", use_container_width=True) and txt_notes.strip():
                    dj_repo.add_note(sel_id, "Text", f"{rep_name} ({cur_role})", txt_notes)
                    st.rerun()
        elif mode == "email":
            with st.form(f"email_log_form_{sel_id}", clear_on_submit=True):
                em_notes = st.text_area("Email Notes *", height=70)
                if st.form_submit_button("Save Email Note", use_container_width=True) and em_notes.strip():
                    dj_repo.add_note(sel_id, "Email", f"{rep_name} ({cur_role})", em_notes)
                    st.rerun()
        with st.expander("Customer Private Notes & Activity History", expanded=True):
            notes_list = dj_repo.get_notes(sel_id)
            if not notes_list:
                st.caption("No calls, texts, or emails logged yet.")
            else:
                for n in notes_list[:15]:
                    st.markdown(f"**[{n['channel']}]** `{n['created_at']}` - *{n['author']}*: {n['body']}")
        st.markdown("---")
        dj_h1, dj_h2 = st.columns([2.4, 1.2])
        dj_h1.markdown("### West Virginia Deal Jacket Builder")
        if dj_h2.button("Print Deal Jacket", key=f"print_dj_btn_{sel_id}", use_container_width=True):
            st.session_state[f"show_print_dj_{sel_id}"] = not st.session_state.get(f"show_print_dj_{sel_id}", False)
        US_STATES = ("WV", "OH", "KY", "VA", "PA", "MD", "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "LA", "ME", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OK", "OR", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "WA", "WI", "WY")
        from core.deal_jacket import sync_full_app_schema, format_credit_summary_for_print
        sync_full_app_schema(db_path)
        if st.session_state.get(f"show_print_dj_{sel_id}", False):
            from core.deal_print import build_generations_deal_packet_html
            packet_html = build_generations_deal_packet_html(jk, dj_repo.list_we_owe(sel_id), dj_repo.get_checklist(sel_id), rep_name=rep_name)
            st.markdown(chr(60) + "div id='gf-print-only' style='background:#FFF;color:#000;padding:10px;border-radius:8px;'" + chr(62) + packet_html + chr(60) + "/div" + chr(62), unsafe_allow_html=True)
            js_fn = "var d=window.parent.document,s=d.getElementById('gf-print-only'),a=d.querySelector('[data-testid=stAppViewContainer]');if(s&&a){var c=s.cloneNode(true);c.style.cssText='background:#FFF;color:#000;width:100%';d.body.appendChild(c);a.style.display='none';window.parent.print();setTimeout(function(){a.style.display='';d.body.removeChild(c);},500);}"
            btn_html = chr(60) + "button onclick=" + chr(34) + js_fn + chr(34) + " style='background:#00274C;color:#FFF;border:2px solid #FDE047;padding:9px 18px;border-radius:8px;font-weight:800;cursor:pointer;width:100%;'" + chr(62) + "Print Complete 11-Page Deal Jacket" + chr(60) + "/button" + chr(62)
            pc1, pc2 = st.columns(2)
            with pc1:
                components.html(btn_html, height=52)
            with pc2:
                from core.pdf_deal_jacket import generate_official_deal_jacket_pdf
                official_pdf = generate_official_deal_jacket_pdf(jk, rep_name=rep_name)
                st.download_button(" Download / Print Official Deal Jacket PDF (Exact Forms)", data=official_pdf, file_name=f"Generations_Official_Deal_Jacket_{sel_id}.pdf", mime="application/pdf", use_container_width=True, type="primary", key=f"dl_official_pdf_{sel_id}")
        t_cred, t_info, t_trade, t_weowe, t_wvdoc, t_mgr = st.tabs(["Credit App (5-Step)", "Stock # & Temp Tag", "Trade-In Sheet", "We Owe", "WV DMV 6-Section Checklist", "Status & Manager Controls"])
        with t_cred:
            other_leads = {f"{x['name']} ({x['phone'] or 'No Phone'})": x for x in all_leads if x["id"] != sel_id}
            link_opts = ["None (Enter manually below)"] + list(other_leads.keys())
            with st.form(f"structured_cred_form_{sel_id}"):
                st.markdown("#### 1. Identifying Information")
                id1, id2, id3, id4 = st.columns(4)
                c_name = id1.text_input("Full Legal Name", value=jk.get("name") or "")
                c_dob = id2.text_input("DOB (MM/DD/YYYY)", value=jk.get("dob") or "")
                c_ssn = id3.text_input("SSN (9 digits)", placeholder=jk.get("ssn_masked") or "000-00-0000", type="password")
                c_dl = id4.text_input("Driver License # / State", value=jk.get("drivers_license") or "")
                id5, id6, id7 = st.columns(3)
                c_p1 = id5.text_input("Primary Phone", value=jk.get("phone") or "")
                c_p2 = id6.text_input("Alt Phone", value=jk.get("phone_alt") or "")
                c_em = id7.text_input("Email", value=jk.get("email") or "")
                if jk.get("ssn_masked"):
                    st.caption(f"Stored Masked SSN on File: **{jk['ssn_masked']}**")
                st.markdown("---")
                st.markdown("#### 2. Residence Information (Address 1)")
                a1_1, a1_2, a1_3, a1_4 = st.columns([2.2, 1.2, 0.7, 0.9])
                a1_st = a1_1.text_input("Street Address", value=jk.get("addr1_street") or "")
                a1_ct = a1_2.text_input("City", value=jk.get("addr1_city") or "")
                a1_sp = a1_3.selectbox("State", US_STATES, index=US_STATES.index(jk.get("addr1_state")) if jk.get("addr1_state") in US_STATES else 0, key=f"a1_st_{sel_id}")
                a1_zp = a1_4.text_input("ZIP", value=jk.get("addr1_zip") or "")
                a1_5, a1_6, a1_7, a1_8 = st.columns(4)
                res_opts = ["Own / Mortgage", "Rent", "Family", "Other"]
                cur_r1 = res_opts.index(jk.get("addr1_status")) if jk.get("addr1_status") in res_opts else 0
                a1_stat = a1_5.selectbox("Housing Status", res_opts, index=cur_r1)
                a1_pay = a1_6.number_input("How Much Monthly ($)", min_value=0.0, value=float(jk.get("housing_payment") or 0.0), step=50.0)
                a1_yrs = a1_7.number_input("Length: Years", min_value=0, max_value=60, value=int(jk.get("addr1_yrs") or 0), step=1)
                a1_mos = a1_8.number_input("Length: Months", min_value=0, max_value=11, value=int(jk.get("addr1_mos") or 0), step=1)
                with st.expander("Previous Address 2 (Required if Current Address is Under 3 Years)", expanded=(int(jk.get("addr1_yrs") or 0) < 3)):
                    a2_1, a2_2, a2_3, a2_4 = st.columns([2.2, 1.2, 0.7, 0.9])
                    a2_st = a2_1.text_input("Previous Street Address", value=jk.get("addr2_street") or "")
                    a2_ct = a2_2.text_input("Previous City", value=jk.get("addr2_city") or "")
                    a2_sp = a2_3.selectbox("Prev State", US_STATES, index=US_STATES.index(jk.get("addr2_state")) if jk.get("addr2_state") in US_STATES else 0, key=f"a2_st_{sel_id}")
                    a2_zp = a2_4.text_input("Previous ZIP", value=jk.get("addr2_zip") or "")
                    a2_5, a2_6, a2_7, a2_8 = st.columns(4)
                    cur_r2 = res_opts.index(jk.get("addr2_status")) if jk.get("addr2_status") in res_opts else 1
                    a2_stat = a2_5.selectbox("Prev Housing Status", res_opts, index=cur_r2)
                    a2_pay = a2_6.number_input("Prev Monthly ($)", min_value=0.0, value=float(jk.get("addr2_payment") or 0.0), step=50.0)
                    a2_yrs = a2_7.number_input("Prev Length: Years", min_value=0, max_value=60, value=int(jk.get("addr2_yrs") or 0), step=1)
                    a2_mos = a2_8.number_input("Prev Length: Months", min_value=0, max_value=11, value=int(jk.get("addr2_mos") or 0), step=1)
                st.markdown("---")
                st.markdown("#### 3. Income & Current Employment")
                e1_1, e1_2, e1_3 = st.columns([1.8, 1.4, 1.2])
                e1_nm = e1_1.text_input("Where Employed (Company Name)", value=jk.get("employer") or "")
                e1_ti = e1_2.text_input("Position / Title", value=jk.get("emp1_title") or "")
                e1_ph = e1_3.text_input("Employer Phone #", value=jk.get("emp1_phone") or "")
                e1_4, e1_5, e1_6, e1_7 = st.columns([2.2, 1.2, 0.7, 0.9])
                e1_st = e1_4.text_input("Employer Street", value=jk.get("emp1_street") or "")
                e1_ct = e1_5.text_input("Employer City", value=jk.get("emp1_city") or "")
                e1_sp = e1_6.selectbox("State", US_STATES, index=US_STATES.index(jk.get("emp1_state")) if jk.get("emp1_state") in US_STATES else 0, key=f"e1_st_{sel_id}")
                e1_zp = e1_7.text_input("Employer ZIP", value=jk.get("emp1_zip") or "")
                e1_8, e1_9, e1_10, e1_11 = st.columns(4)
                e1_yrs = e1_8.number_input("How Long: Years", min_value=0, max_value=50, value=int(jk.get("emp1_yrs") or 0), step=1)
                e1_mos = e1_9.number_input("How Long: Months", min_value=0, max_value=11, value=int(jk.get("emp1_mos") or 0), step=1)
                e1_inc = e1_10.number_input("How Much Income ($)", min_value=0.0, value=float(jk.get("monthly_income") or 0.0), step=250.0)
                freq_opts = ["Monthly", "Bi-Weekly", "Weekly", "Semi-Monthly", "Annually"]
                cur_fq1 = freq_opts.index(jk.get("pay_frequency")) if jk.get("pay_frequency") in freq_opts else 0
                e1_fq = e1_11.selectbox("How Often Paid", freq_opts, index=cur_fq1)
                with st.expander("Previous Employer 2 (Required if Current Job is Under 2 Years)", expanded=(int(jk.get("emp1_yrs") or 0) < 2)):
                    e2_1, e2_2 = st.columns([2.2, 1.2])
                    e2_nm = e2_1.text_input("Previous Employer Name", value=jk.get("employer_2") or "")
                    e2_ph = e2_2.text_input("Previous Employer Phone #", value=jk.get("emp2_phone") or "")
                    e2_3, e2_4, e2_5, e2_6 = st.columns([2.2, 1.2, 0.7, 0.9])
                    e2_st = e2_3.text_input("Prev Employer Street", value=jk.get("emp2_street") or "")
                    e2_ct = e2_4.text_input("Prev Employer City", value=jk.get("emp2_city") or "")
                    e2_sp = e2_5.selectbox("State", US_STATES, index=US_STATES.index(jk.get("emp2_state")) if jk.get("emp2_state") in US_STATES else 0, key=f"e2_st_{sel_id}")
                    e2_zp = e2_6.text_input("Prev Employer ZIP", value=jk.get("emp2_zip") or "")
                    e2_7, e2_8, e2_9, e2_10 = st.columns(4)
                    e2_yrs = e2_7.number_input("Prev How Long: Years", min_value=0, max_value=50, value=int(jk.get("emp2_yrs") or 0), step=1)
                    e2_mos = e2_8.number_input("Prev How Long: Months", min_value=0, max_value=11, value=int(jk.get("emp2_mos") or 0), step=1)
                    e2_inc = e2_9.number_input("Prev Income Amount ($)", min_value=0.0, value=float(jk.get("emp2_income") or 0.0), step=250.0)
                    cur_fq2 = freq_opts.index(jk.get("emp2_freq")) if jk.get("emp2_freq") in freq_opts else 0
                    e2_fq = e2_10.selectbox("Prev How Often Paid", freq_opts, index=cur_fq2)
                st.markdown("---")
                st.markdown("#### 4. Auto Insurance Information")
                in1, in2, in3 = st.columns([1.6, 1.2, 1.4])
                c_ins_co = in1.text_input("Insurance Company Name", value=jk.get("insurance_carrier") or "")
                c_ins_ph = in2.text_input("Insurance Phone #", value=jk.get("ins_phone") or "")
                c_ins_pol = in3.text_input("Policy Number", value=jk.get("insurance_policy") or "")
                in4, in5, in6 = st.columns(3)
                c_ins_st = in4.selectbox("Policy State", US_STATES, index=US_STATES.index(jk.get("ins_state")) if jk.get("ins_state") in US_STATES else 0, key=f"ins_st_{sel_id}")
                c_comp = in5.text_input("Comp Deductible ($)", value=jk.get("ins_comp_ded") or "$500")
                c_coll = in6.text_input("Collision Deductible ($)", value=jk.get("ins_coll_ded") or "$500")
                st.markdown("---")
                st.markdown("#### 5. Co-Signer?")
                has_co_chk = st.checkbox("Yes - Include Co-Signer on This Deal Jacket", value=bool(jk.get("has_cosigner") or 0))
                picked_co_lead = st.selectbox("Select Existing Customer Lead as Co-Signer (If Applicable)", link_opts)
                co1, co2, co3, co4 = st.columns(4)
                c_cob = co1.text_input("Co-Signer Full Name", value=jk.get("co_buyer_name") or "")
                c_coph = co2.text_input("Co-Signer Phone", value=jk.get("cosigner_phone") or "")
                c_codob = co3.text_input("Co-Signer DOB", value=jk.get("cosigner_dob") or "")
                c_cossn = co4.text_input("Co-Signer SSN", placeholder=jk.get("cosigner_ssn_masked") or "000-00-0000", type="password")
                if st.form_submit_button("Save Complete 5-Section Credit App", use_container_width=True):
                    dj_repo.update_contact_info(sel_id, c_name, c_p1, c_p2, c_em)
                    co_id = int(jk.get("cosigner_lead_id") or 0)
                    if has_co_chk and picked_co_lead != "None (Enter manually below)" and picked_co_lead in other_leads:
                        linked = other_leads[picked_co_lead]
                        co_id, c_cob, c_coph = int(linked["id"]), (c_cob.strip() or linked["name"]), (c_coph.strip() or (linked.get("phone") or ""))
                    save_extended_credit_and_deal(db_path, sel_id, {"dob": c_dob, "drivers_license": c_dl, "addr1_street": a1_st, "addr1_city": a1_ct, "addr1_state": a1_sp, "addr1_zip": a1_zp, "addr1_status": a1_stat, "housing_payment": a1_pay, "addr1_yrs": int(a1_yrs), "addr1_mos": int(a1_mos), "addr2_street": a2_st, "addr2_city": a2_ct, "addr2_state": a2_sp, "addr2_zip": a2_zp, "addr2_status": a2_stat, "addr2_payment": a2_pay, "addr2_yrs": int(a2_yrs), "addr2_mos": int(a2_mos), "employer": e1_nm, "emp1_title": e1_ti, "emp1_phone": e1_ph, "emp1_street": e1_st, "emp1_city": e1_ct, "emp1_state": e1_sp, "emp1_zip": e1_zp, "emp1_yrs": int(e1_yrs), "emp1_mos": int(e1_mos), "monthly_income": e1_inc, "pay_frequency": e1_fq, "employer_2": e2_nm, "emp2_phone": e2_ph, "emp2_street": e2_st, "emp2_city": e2_ct, "emp2_state": e2_sp, "emp2_zip": e2_zp, "emp2_yrs": int(e2_yrs), "emp2_mos": int(e2_mos), "emp2_income": e2_inc, "emp2_freq": e2_fq, "insurance_carrier": c_ins_co, "ins_phone": c_ins_ph, "insurance_policy": c_ins_pol, "ins_state": c_ins_st, "ins_comp_ded": c_comp, "ins_coll_ded": c_coll, "has_cosigner": (1 if has_co_chk else 0), "cosigner_lead_id": co_id, "co_buyer_name": c_cob, "cosigner_phone": c_coph, "cosigner_dob": c_codob}, raw_ssn=c_ssn, raw_co_ssn=c_cossn)
                    st.rerun()
        with t_info:
            with st.form(f"edit_contact_veh_{sel_id}"):
                ec1, ec2, ec3 = st.columns(3)
                ed_name = ec1.text_input("Customer Name", value=jk.get("name") or "")
                ed_p1 = ec2.text_input("Primary Phone", value=jk.get("phone") or "")
                ed_p2 = ec3.text_input("Secondary / Alt Phone", value=jk.get("phone_alt") or "")
                ec4, ec5, ec6 = st.columns(3)
                ed_em = ec4.text_input("Email", value=jk.get("email") or "")
                ed_stk = ec5.text_input("Stock # of Vehicle of Interest", value=jk.get("stock_number") or "")
                ed_vin = ec6.text_input("Vehicle VIN", value=jk.get("vin") or "")
                ec7, ec8 = st.columns([2, 1])
                ed_veh = ec7.text_input("Year / Make / Model / Trim", value=jk.get("vehicle") or "")
                ed_tag = ec8.text_input("WV Temp Plate #", value=jk.get("temp_plate") or "")
                if st.form_submit_button("Save Contact & Vehicle Info"):
                    dj_repo.update_contact_info(sel_id, ed_name, ed_p1, ed_p2, ed_em)
                    dj_repo.update_jacket(sel_id, {"stock_number": ed_stk, "vin": ed_vin, "temp_plate": ed_tag})
                    conn = sqlite3.connect(db_path)
                    conn.execute("UPDATE leads SET vehicle=? WHERE id=?", (ed_veh.strip(), sel_id))
                    conn.commit()
                    conn.close()
                    st.rerun()
        with t_trade:
            with st.form(f"trade_sheet_form_{sel_id}"):
                tr1, tr2, tr3 = st.columns(3)
                tr_v = tr1.text_input("Trade Vehicle", value=jk.get("trade_vehicle") or "")
                tr_vin = tr2.text_input("Trade VIN", value=jk.get("trade_vin") or "")
                tr_mi = tr3.number_input("Trade Miles", min_value=0, value=int(jk.get("trade_miles") or 0), step=1000)
                tr4, tr5, tr6 = st.columns(3)
                tr_acv = tr4.number_input("Allowance / ACV ($)", min_value=0.0, value=float(jk.get("trade_acv") or 0.0), step=500.0)
                tr_pay = tr5.number_input("10-Day Payoff ($)", min_value=0.0, value=float(jk.get("trade_payoff") or 0.0), step=250.0)
                tr6.metric("Net Trade Equity", f"${(tr_acv - tr_pay):,.2f}")
                tr_lh = st.text_input("Lienholder / Payoff Bank", value=jk.get("trade_lienholder") or "")
                tr_n = st.text_area("Appraisal Notes", value=jk.get("trade_notes") or "", height=68)
                if st.form_submit_button("Save Trade-In Sheet"):
                    dj_repo.update_jacket(sel_id, {"trade_vehicle": tr_v, "trade_vin": tr_vin, "trade_miles": tr_mi, "trade_acv": tr_acv, "trade_payoff": tr_pay, "trade_lienholder": tr_lh, "trade_notes": tr_n})
                    st.rerun()
        with t_weowe:
            w1, w2 = st.columns([3, 1])
            wo_in = w1.text_input("Add We Owe / Due Bill item", key=f"wo_txt_{sel_id}")
            if w2.button("Add", key=f"wo_add_{sel_id}", use_container_width=True) and wo_in.strip():
                dj_repo.add_we_owe(sel_id, wo_in, f"{rep_name} ({cur_role})")
                st.rerun()
            for item in dj_repo.list_we_owe(sel_id):
                chk = st.checkbox(f"{item['description']} ({item['approved_by']})", value=bool(item["completed"]), key=f"wo_c_{item['id']}")
                if chk != bool(item["completed"]):
                    dj_repo.toggle_we_owe(item["id"], chk)
                    st.rerun()
        with t_wvdoc:
            cur_chk = dj_repo.get_checklist(sel_id)
            for sec_title, items in WV_DEAL_JACKET_SECTIONS.items():
                st.markdown(f"**{sec_title}**")
                for it in items:
                    val = st.checkbox(it, value=bool(cur_chk.get(it, False)), key=f"wv_chk_{sel_id}_{hash(it)}")
                    if val != bool(cur_chk.get(it, False)):
                        dj_repo.set_checklist_item(sel_id, it, val, f"{rep_name} ({cur_role})")
                        st.rerun()
        with t_mgr:
            s1, s2, s3 = st.columns([1.5, 1, 1.3])
            st_opts = ["new", "contacted", "appointment", "working_deal", "sold", "nurture", "lost"]
            cur_idx = st_opts.index(jk["status"]) if jk["status"] in st_opts else 0
            new_st = s1.selectbox("Deal Stage", st_opts, index=cur_idx, key=f"st_sel_{sel_id}", label_visibility="collapsed")
            if s2.button("Save Stage", key=f"st_btn_{sel_id}", use_container_width=True):
                conn = sqlite3.connect(db_path)
                conn.execute("UPDATE leads SET status=? WHERE id=?", (new_st, sel_id))
                conn.commit()
                conn.close()
                st.rerun()
            if s3.button("Flag Needs Called", key=f"flg_c_{sel_id}", use_container_width=True):
                dj_repo.update_jacket(sel_id, {"needs_called": 1})
                st.rerun()
            if is_mgr:
                mc1, mc2 = st.columns(2)
                with mc1:
                    t_rep = st.selectbox("Transfer Lead To:", list(staff_map.keys()), key=f"tr_rep_{sel_id}")
                    if st.button("Transfer & Notify Rep", key=f"tr_btn_{sel_id}", use_container_width=True):
                        dj_repo.transfer_lead(sel_id, staff_map[t_rep], f"{rep_name} ({cur_role})")
                        st.rerun()
                with mc2:
                    b_rsn = st.text_input("Bad Lead Reason", value=jk.get("bad_lead_reason") or "", key=f"br_in_{sel_id}")
                    if st.button("Mark Bad Lead", key=f"mb_btn_{sel_id}", use_container_width=True):
                        dj_repo.set_bad_lead(sel_id, True, b_rsn, f"{rep_name} ({cur_role})")
                        st.rerun()
                st.markdown("---")
                st.error("Danger Zone: Deleting a customer permanently removes their entire Deal Jacket, notes, Credit App, and We Owe history. Once gone, it is gone.")
                sure_chk = st.checkbox("Are you sure? I understand this cannot be undone.", key=f"del_sure_{sel_id}")
                if st.button("Permanently Delete Customer", key=f"del_forever_{sel_id}", type="primary", disabled=(not sure_chk), use_container_width=True):
                    dj_repo.delete_customer_forever(sel_id)
                    st.session_state.pop("selected_crm_lead_id", None)
                    st.rerun()
