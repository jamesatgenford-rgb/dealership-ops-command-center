import streamlit as st

def _card(body: str) -> str:
    return "<div style='background:#0F172A;color:#FFFFFF;padding:16px 18px;border-radius:10px;border:1px solid #334155;line-height:1.65'>" + body + "</div>"

def render_roush_button_and_drawer() -> None:
    if "show_roush_guide" not in st.session_state:
        st.session_state["show_roush_guide"] = False
    if "show_shelby_guide" not in st.session_state:
        st.session_state["show_shelby_guide"] = False

    c_sp, c_roush, c_shelby = st.columns([3.0, 1.55, 1.45])
    with c_roush:
        st.markdown("<div style='margin-top:-126px;margin-bottom:84px;position:relative;z-index:999'>", unsafe_allow_html=True)
        r_lbl = "X Close ROUSH Guide" if st.session_state["show_roush_guide"] else "WV's Only ROUSH Dealer"
        if st.button(r_lbl, key="roush_header_pill_btn", use_container_width=True):
            st.session_state["show_roush_guide"] = not st.session_state["show_roush_guide"]
            if st.session_state["show_roush_guide"]:
                st.session_state["show_shelby_guide"] = False
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with c_shelby:
        st.markdown("<div style='margin-top:-126px;margin-bottom:84px;position:relative;z-index:999'>", unsafe_allow_html=True)
        s_lbl = "X Close Shelby Guide" if st.session_state["show_shelby_guide"] else "Shelby Performance Guide"
        if st.button(s_lbl, key="shelby_header_pill_btn", use_container_width=True):
            st.session_state["show_shelby_guide"] = not st.session_state["show_shelby_guide"]
            if st.session_state["show_shelby_guide"]:
                st.session_state["show_roush_guide"] = False
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<style>[data-testid='stMainBlockContainer'] button p{font-size:12px!important}[data-baseweb='tab'] p,[data-baseweb='tab'] span{color:#FFFFFF!important}[data-baseweb='tab'][aria-selected='false']{background:#0F172A!important;border:1px solid #475569!important;border-radius:8px!important;padding:6px 12px!important;margin-right:6px!important}[data-baseweb='tab'][aria-selected='true']{background:#DC2626!important;border-radius:8px!important;padding:6px 12px!important;margin-right:6px!important}</style>", unsafe_allow_html=True)

    if st.session_state["show_roush_guide"]:
        st.markdown("<div style='background:linear-gradient(135deg,#991B1B 0%,#450A0A 100%);padding:14px 18px;border-radius:10px;border-left:5px solid #EF4444;margin-bottom:10px'><div style='font-size:18px;font-weight:800;color:#FFFFFF'>ROUSH PERFORMANCE - REP TRAINING & CUSTOMER PITCH GUIDE</div><div style='font-size:12px;color:#FCA5A5;font-weight:600'>Generations Ford (Hurricane, WV) - West Virginia's Exclusive Authorized ROUSH Dealer</div></div>", unsafe_allow_html=True)
        t0, t1, t2, t3, t4 = st.tabs(["What is ROUSH? (Who & Where)", "30-Second Customer Script", "Why ROUSH vs. Aftermarket", "Key Models & Specs", "Warranty & Financing Perks"])
        with t0:
            st.markdown(_card("WHO FOUNDED ROUSH: Founded by legendary Ford powertrain engineer Jack Roush ('The Cat in the Hat'), builder of Roush Racing and Roush Performance (30+ NASCAR championships and IMSA/Trans-Am titles). | WHERE IT IS BUILT: Engineered and upfitted in Livonia & Plymouth Township, Michigan, minutes from Ford World Headquarters in Dearborn. | WHAT MAKES ROUSH 'ROUSH': Tier-1 Ford engineering partner using OEM CAD data, wind-tunnel/track validation, serialized console/door plaques, and factory-aligned 3-year/36,000-mile warranty coverage."), unsafe_allow_html=True)
        with t1:
            st.markdown(_card("WORD-FOR-WORD PITCH: Generations Ford is the ONLY authorized ROUSH Performance dealer in West Virginia. Every ROUSH truck or Mustang is serialized, engineered in Michigan to OEM Ford standards, backed by a 3-year / 36,000-mile warranty, and financeable right into the Ford loan with zero out-of-pocket upfit cash. PRO TIP: Always walk the buyer to the serial plaque on the console or door jamb."), unsafe_allow_html=True)
        with t2:
            st.markdown(_card("AUTHORIZED ROUSH UPFIT: OEM-calibrated suspension and aero, 3-Year / 36,000-Mile warranty, serialized plaque + Certificate of Authenticity, and full Ford Credit financing. | LOCAL AFTERMARKET LIFT SHOP: Uncalibrated geometry, warranty finger-pointing, zero KBB/lender resale recognition, and thousands required out of pocket."), unsafe_allow_html=True)
        with t3:
            st.markdown(_card("ROUSH F-150: Fox 2.0 suspension, signature grille with accent lighting, cat-back exhaust, 20-in wheels with 33-in Grabber A/TX tires, serialized badge. | ROUSH SUPER DUTY (F-250/F-350): Heavy-duty Fox 2.0 suspension, 20-in satin black wheels, 35-in tires, slotted rotors. | ROUSH MUSTANG: Aero package, active exhaust, coilovers, available 750+ HP supercharger."), unsafe_allow_html=True)
        with t4:
            st.markdown(_card("STATEWIDE EXCLUSIVITY: Buyers across Charleston, Huntington, Beckley, Morgantown, and Parkersburg cannot buy a new serialized ROUSH from any other WV Ford store. | LENDER BOOK-OUT ADVANTAGE: Tier-1 OEM upfitter status lets lenders advance against the ROUSH window sticker add-on."), unsafe_allow_html=True)

    if st.session_state["show_shelby_guide"]:
        st.markdown("<div style='background:linear-gradient(135deg,#1E3A8A 0%,#0F172A 100%);padding:14px 18px;border-radius:10px;border-left:5px solid #3B82F6;margin-bottom:10px'><div style='font-size:18px;font-weight:800;color:#FFFFFF'>SHELBY AMERICAN - REP TRAINING & CUSTOMER PITCH GUIDE</div><div style='font-size:12px;color:#93C5FD;font-weight:600'>Generations Ford (Hurricane, WV) - Official Shelby American Collector & Performance Reference</div></div>", unsafe_allow_html=True)
        s0, s1, s2, s3, s4 = st.tabs(["What is Shelby? (Who & Where)", "30-Second Customer Script", "Why Shelby vs. Standard Builds", "Key Shelby Models & Specs", "Registry, Warranty & Financing"])
        with s0:
            st.markdown(_card("WHO FOUNDED SHELBY: Founded in 1962 by Le Mans winner Carroll Shelby, creator of the Shelby Cobra, Shelby GT350/GT500 Mustangs, and the 1966 Le Mans-winning Ford GT40 program. | WHERE IT IS BUILT: Assembled and serialized at Shelby American Headquarters in Las Vegas, Nevada, and documented permanently in the official Shelby World Registry. | WHAT MAKES SHELBY 'SHELBY': Ultra-low-volume numbered collector production runs with functional ram-air hoods, Shelby/FOX suspension, Borla exhaust, serialized dash & engine plaques, and 775-800+ HP supercharged powertrains."), unsafe_allow_html=True)
        with s1:
            st.markdown(_card("WORD-FOR-WORD PITCH: A genuine Shelby American vehicle is a numbered, low-production collector build recorded in the official Shelby World Registry. Every Shelby carries its own CSM serial plate on the dash and engine bay, comes with a 3-year / 36,000-mile warranty, and holds collector value ordinary modified trucks can never match."), unsafe_allow_html=True)
        with s2:
            st.markdown(_card("OFFICIAL SHELBY AMERICAN VEHICLE: Logged in the Shelby World Registry with a CSM serial number, wind-tunnel-tested functional aero, Shelby/FOX suspension & Borla exhaust, 3-Year / 36,000-Mile warranty, and strong collector resale. | UNREGISTERED CUSTOM PACKAGE: No CSM registry number, no collector provenance, and steep depreciation."), unsafe_allow_html=True)
        with s3:
            st.markdown(_card("SHELBY F-150 & OFF-ROAD: Available 775-785 HP Whipple supercharged 5.0L V8, Shelby/FOX 2.5 coilovers with BDS lift, 22-in Shelby wheels with 35-in BFG KM3 tires, dual-intake ram-air hood, Borla dual exhaust, CSM serial plate. | SHELBY F-250 SUPER BAJA: 6.7L Power Stroke Diesel, BDS/FOX 2.5 suspension, 37-in BFG KM3 tires, steel chase rack & bumpers. | SHELBY SUPER SNAKE / GT500: 800+ HP supercharged V8, track coilovers, widebody aero, CSM registry."), unsafe_allow_html=True)
        with s4:
            st.markdown(_card("OFFICIAL SHELBY REGISTRY: Every genuine Shelby is permanently documented in the Shelby American Registry, protecting authenticity and collector value. | TURNKEY RETAIL FINANCING: Qualified buyers can finance the complete Shelby package into one auto loan with 3-Year / 36,000-Mile warranty coverage."), unsafe_allow_html=True)
