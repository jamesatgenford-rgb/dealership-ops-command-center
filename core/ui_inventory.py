import json
import sqlite3
import streamlit as st
from core.live_scanner import start_fulltime_lot_scanner, get_cached_or_live_lot, run_single_lot_scan, filter_inventory

def render_inventory_tab(db_path: str, fallback_fetcher, merge_custom_fn) -> None:
    start_fulltime_lot_scanner(db_path, fallback_fetcher=fallback_fetcher, interval_seconds=900)
    st.subheader("Generations Ford Live Inventory (Full-Time Scanner)")
    inv_list, is_live, scan_meta = get_cached_or_live_lot(db_path, fallback_fetcher=fallback_fetcher)
    inv_list = merge_custom_fn(inv_list)

    st_c1, st_c2 = st.columns([3.2, 1.0])
    if is_live:
        st_c1.success(f"Full-Time Live Scanner Active | Last Scan: {scan_meta.get('last_scan')} | {len(inv_list)} Vehicles")
    else:
        st_c1.info(f"Lot Feed Loaded | Last Check: {scan_meta.get('last_scan')} | Click Scan Lot Now anytime")
    if st_c2.button("Scan Lot Now", use_container_width=True, key="btn_scan_lot_now"):
        with st.spinner("Scanning generationsford.com live inventory..."):
            st.cache_data.clear()
            run_single_lot_scan(db_path, fallback_fetcher=fallback_fetcher)
        st.rerun()

    r1_1, r1_2, r1_3, r1_4 = st.columns([1.4, 1.0, 1.1, 1.3])
    stock_q = r1_1.text_input("Stock # or VIN", placeholder="e.g. P4945A, GF2601, or last 8 VIN...", key="inv_stk_q")
    filter_type = r1_2.selectbox("Category", ["All", "New", "Used", "ROUSH", "Shelby"], key="inv_cat_sel")
    makes_avail = ["All"] + sorted({str(v.get("make") or "").strip() for v in inv_list if str(v.get("make") or "").strip()})
    sel_make = r1_3.selectbox("Make", makes_avail, key="inv_make_sel")
    models_pool = [v for v in inv_list if sel_make == "All" or str(v.get("make") or "").strip().lower() == sel_make.lower()]
    models_avail = ["All"] + sorted({str(v.get("model") or "").strip() for v in models_pool if str(v.get("model") or "").strip()})
    sel_model = r1_4.selectbox("Model", models_avail, key="inv_model_sel")

    r2_1, r2_2, r2_3, r2_4 = st.columns([1.0, 1.2, 1.2, 1.4])
    years_avail = ["All"] + sorted({str(v.get("year") or "").strip() for v in inv_list if str(v.get("year") or "").strip()}, reverse=True)
    sel_year = r2_1.selectbox("Year", years_avail, key="inv_yr_sel")
    max_miles = r2_2.number_input("Max Miles", min_value=0, value=200000, step=5000, key="inv_mi_max")
    max_price = r2_3.number_input("Max Price ($)", min_value=0, value=200000, step=5000, key="inv_pr_max")
    trim_kw = r2_4.text_input("Trim / Keyword", placeholder="Lariat, XLT, Raptor, 4WD...", key="inv_kw_txt")
    st.link_button("Open generationsford.com in Chrome", "https://generationsford.com")

    conn_cv = sqlite3.connect(db_path)
    conn_cv.execute("CREATE TABLE IF NOT EXISTS custom_vehicles (url TEXT PRIMARY KEY, badge TEXT, data_json TEXT)")
    conn_cv.commit()
    conn_cv.close()
    with st.expander("+ Add or Manage ROUSH / Shelby / Custom Links", expanded=False):
        ac1, ac2, ac3, ac4 = st.columns([2.6, 1.1, 1.1, 1])
        add_url = ac1.text_input("Vehicle URL", placeholder="https://generationsford.com...", key="add_v_url")
        add_badge = ac2.selectbox("Tag As", ["ROUSH", "Shelby", "New", "Used"], key="add_v_badge")
        add_price = ac3.number_input("Price Override ($)", min_value=0, value=0, step=500, key="add_v_price")
        if ac4.button("Add Vehicle", use_container_width=True, key="btn_add_v") and add_url.strip():
            from live_inv import _parse_vdp
            clean_u = add_url.strip().split("?")[0]
            parsed = _parse_vdp(clean_u) or {"stock": clean_u[-8:].upper(), "vin": "", "condition": "New", "badge": add_badge, "year": 2026, "make": "Ford", "model": add_badge + " Build", "trim": "", "price": 0, "miles": 0, "url": clean_u, "img": ""}
            parsed["badge"] = add_badge
            if add_price > 0:
                parsed["price"] = int(add_price)
            c_add = sqlite3.connect(db_path)
            c_add.execute("INSERT OR REPLACE INTO custom_vehicles VALUES (?, ?, ?)", (clean_u, add_badge, json.dumps(parsed)))
            c_add.commit()
            c_add.close()
            st.rerun()
        c_ls = sqlite3.connect(db_path)
        s_rows = c_ls.execute("SELECT url, badge, data_json FROM custom_vehicles").fetchall()
        c_ls.close()
        for r_u, r_b, r_js in s_rows:
            ro = json.loads(r_js)
            rc1, rc2 = st.columns([4, 1])
            rc1.write(f"**[{r_b}]** {ro.get('year')} {ro.get('model')} - #{ro.get('stock')} (${ro.get('price',0):,})")
            if rc2.button("Remove", key=f"del_{r_u}"):
                cd = sqlite3.connect(db_path)
                cd.execute("DELETE FROM custom_vehicles WHERE url=?", (r_u,))
                cd.commit()
                cd.close()
                st.rerun()

    base_filtered = filter_inventory(inv_list, stock_or_vin=stock_q, category=filter_type, make=sel_make, model=sel_model, year=sel_year, max_miles=int(max_miles), max_price=int(max_price))
    filtered = [v for v in base_filtered if not trim_kw.strip() or trim_kw.strip().lower() in f"{v.get('year','')} {v.get('make','')} {v.get('model','')} {v.get('trim','')} {v.get('badge','')}".lower()]

    page_size = 18
    total_pages = max(1, (len(filtered) + page_size - 1) // page_size)
    pg_c1, pg_c2 = st.columns([3, 1])
    pg_c1.write(f"Showing **{len(filtered)}** vehicles")
    inv_page = pg_c2.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1, key="inv_pg_sel") if total_pages > 1 else 1
    page_items = filtered[(inv_page - 1) * page_size : inv_page * page_size]
    cols = st.columns(3)
    for idx, v in enumerate(page_items):
        with cols[idx % 3]:
            with st.container(border=True):
                if v.get("img"):
                    st.markdown(f"<img src='{v["img"]}' loading='lazy' style='width:100%;height:175px;object-fit:cover;border-radius:6px;margin-bottom:8px;'>", unsafe_allow_html=True)
                else:
                    st.info("Photo Coming Soon")
                st.markdown(f"**{v.get('year')} {v.get('make')} {v.get('model')}**")
                st.caption(f"{v.get('trim')} | Stock: `{v.get('stock')}` | {int(v.get('miles') or 0):,} mi | `{v.get('badge')}`")
                st.markdown(f"### {'$' + format(int(v.get('price') or 0), ',') if int(v.get('price') or 0) > 0 else 'Call for Price'}")
                st.link_button("View on Website", v["url"], use_container_width=True)
