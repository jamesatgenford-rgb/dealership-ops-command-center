from core.telemetry import track_execution
from core.repository import LeadRepository
from concurrent.futures import ThreadPoolExecutor
import json
import os
import sqlite3, urllib.parse, re
from datetime import datetime
from bs4 import BeautifulSoup
from curl_cffi import requests as c_req
import streamlit as st

DEALER_WORDS = (
    "finance", "financing", "trades welcome", "trade-ins", "all credit", "bad credit",
    "no credit", "buy here", "bhph", "down payment", "monthly payment", "carfax",
    "autocheck", "stock #", "stock#", "stk#", "doc fee", "processing fee", "dealer",
    "auto sales", "auto group", "auto mart", "motors", "llc", "inc.", "sales team",
    "showroom", "our lot", "inventory", "warranties", "extended warranty", "apply online",
    "pre-approved", "visit our", "check out our", "schedule a test drive", "closed sunday", "0% apr", "per month", "/mo", "warranty", "trades", "trade ins", "credit", "approved", "lot", "sales", "auto", "motors", "group", "llc"
)

def _est_book(title, ask, miles=65000):
    t = title.lower()
    ym = re.search(r"\b(201[3-9]|202[0-7])\b", t)
    yr = int(ym.group(1)) if ym else 2018
    age = max(0, 2026 - yr)
    if any(k in t for k in ("f-250", "f250", "f-350", "f350", "2500", "3500", "super duty", "power stroke", "cummins", "duramax")):
        base = 58000
    elif any(k in t for k in ("roush", "shelby", "raptor", "gt500", "dark horse", "corvette", "trx")):
        base = 65000
    elif any(k in t for k in ("f-150", "f150", "silverado", "sierra", "ram 1500", "tundra", "tahoe", "yukon", "expedition", "bronco")):
        base = 46000
    elif any(k in t for k in ("mustang", "camaro", "challenger", "charger", "tacoma", "4runner", "wrangler", "grand cherokee", "explorer", "highlander", "pilot", "telluride")):
        base = 39000
    else:
        base = 29000
    book = int(base * (0.895 ** age)) + int(((max(10000, age * 12000) - miles) / 10000.0) * 850)
    book = max(5500, book)
    if ask > 0 and book > ask * 2.1:
        book = int(ask * 1.20)
    return book


NON_AUTO_WORDS = (
    "motorcycle", "motorbike", "harley", "davidson", "sportster", "softail", "road glide",
    "street glide", "electra glide", "dyna", "fat boy", "yamaha", "kawasaki", "ninja",
    "suzuki", "gsxr", "gsx-r", "hayabusa", "ducati", "triumph", "ktm", "indian scout",
    "goldwing", "gold wing", "cbr", "crf", "dirt bike", "dirtbike", "pit bike", "minibike",
    "atv", "utv", "side by side", "side-by-side", "rzr", "polaris", "can-am", "can am",
    "maverick", "golf cart", "camper", "motorhome", "travel trailer", "fifth wheel",
    "5th wheel", "boat", "pontoon", "bass boat", "jet ski", "jetski", "seadoo", "sea-doo",
    "waverunner", "snowmobile", "tractor", "zero turn", "lawn mower", "trailer only", "parts only"
)

AUTO_MAKES = (
    "ford", "chevrolet", "chevy", "gmc", "ram", "dodge", "jeep", "chrysler",
    "toyota", "lexus", "honda", "acura", "nissan", "infiniti", "subaru",
    "mazda", "hyundai", "kia", "genesis", "volkswagen", "vw", "audi", "bmw",
    "mercedes", "porsche", "volvo", "cadillac", "buick", "lincoln", "tesla",
    "rivian", "mitsubishi", "mini", "fiat", "alfa romeo", "land rover", "jaguar"
)

from fb_autopost import FB_PROFILE_DIR, get_fb_profile_dir

def launch_fb_login_window(owner_user: str = "bryce"):
    from playwright.sync_api import sync_playwright
    os.makedirs(FB_PROFILE_DIR, exist_ok=True)
    with sync_playwright() as p:
        prof = get_fb_profile_dir(owner_user)
        os.makedirs(prof, exist_ok=True)
        ctx = p.chromium.launch_persistent_context(prof, headless=False, viewport={"width": 1200, "height": 850})
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            page.goto("https://facebook.com", wait_until="domcontentloaded")
            page.wait_for_event("close", timeout=180000)
        except Exception:
            pass
        finally:
            try:
                ctx.close()
            except Exception:
                pass

def _walk_gql_nodes(obj, out):
    """Recursively extract structured Marketplace listing objects from GraphQL JSON."""
    if isinstance(obj, dict):
        if "listing_price" in obj and ("marketplace_listing_title" in obj or "custom_title" in obj):
            out.append(obj)
        for v in obj.values():
            _walk_gql_nodes(v, out)
    elif isinstance(obj, list):
        for item in obj:
            _walk_gql_nodes(item, out)

def _scrape_fb_marketplace_auth(kw="", max_p=55000, radius_mi=200):
    hits = []
    if not os.path.exists(FB_PROFILE_DIR):
        st.warning("FB session missing. Click Connect / Refresh FB Login first.")
        return hits

    if int(radius_mi) <= 100:
        active_hubs = [(0, "huntington", "Huntington / Charleston WV (0-100 mi)")]
    else:
        active_hubs = [
            (0, "huntington", "Huntington / WV / KY (0-100 mi)"),
            (135, "columbus", "Columbus / OH / PA Border (100-200 mi)"),
        ]

    try:
        from playwright.sync_api import sync_playwright
        enc = urllib.parse.quote(kw.strip())
        base_mp = "https://facebook.com"

        with sync_playwright() as p:
            ctx = p.chromium.launch_persistent_context(
                FB_PROFILE_DIR,
                headless=False,
                args=["--disable-blink-features=AutomationControlled"],
                viewport={"width": 1280, "height": 850}
            )
            ctx.route("**/*.{png,jpg,jpeg,gif,webp,svg,mp4,woff,woff2,ttf}", lambda r: r.abort())
            page = ctx.pages[0] if ctx.pages else ctx.new_page()

            gql_raw_listings = []
            current_hub = {"label": active_hubs[0][2], "dist": active_hubs[0][0]}

            def handle_response(response):
                if "/api/graphql/" not in response.url or response.status != 200:
                    return
                try:
                    text = response.text()
                    for line in text.splitlines():
                        line = line.strip()
                        if line.startswith("for (;;);"):
                            line = line[9:]
                        if not line.startswith("{"):
                            continue
                        payload = json.loads(line)
                        nodes = []
                        _walk_gql_nodes(payload, nodes)
                        for n in nodes:
                            n["_hub_label"] = current_hub["label"]
                            n["_hub_dist"] = current_hub["dist"]
                            gql_raw_listings.append(n)
                except Exception:
                    pass

            page.on("response", handle_response)

            for dist_mi, slug, hub_label in active_hubs:
                current_hub["label"] = hub_label
                current_hub["dist"] = dist_mi
                path = f"search/?query={enc}&" if enc else "vehicles/?"
                hub_url = f"{base_mp}/marketplace/{slug}/{path}minYear=2013&maxMileage=150000&maxPrice={int(max_p)}&sortBy=creation_time_descend"
                try:
                    page.goto(hub_url, wait_until="domcontentloaded", timeout=10000)
                    page.wait_for_selector("a[href*='/marketplace/item/']", timeout=3500)
                except Exception:
                    if "login" in page.url.lower() or page.locator('input[name="email"]').count() > 0:
                        st.warning('FB Session logged out.')
                        break
                    continue

                for _ in range(3):
                    page.mouse.wheel(0, 3200)
                    page.wait_for_timeout(450)

                try:
                    ssr_scripts = page.evaluate("""() => Array.from(document.querySelectorAll('script[type="application/json"]')).map(s => s.textContent)""")
                    for raw_sc in ssr_scripts:
                        if "listing_price" not in raw_sc:
                            continue
                        payload = json.loads(raw_sc)
                        nodes = []
                        _walk_gql_nodes(payload, nodes)
                        for n in nodes:
                            n["_hub_label"] = hub_label
                            n["_hub_dist"] = dist_mi
                            gql_raw_listings.append(n)
                except Exception:
                    pass

            ctx.close()

            seen_ids = set()
            for node in gql_raw_listings:
                lid = str(node.get("id") or "")
                if not lid or lid in seen_ids:
                    continue
                seen_ids.add(lid)

                price_obj = node.get("listing_price") or {}
                try:
                    ask = int(float(price_obj.get("amount", 0)))
                except Exception:
                    ask = 0
                if ask < 3500 or ask > int(max_p):
                    continue

                title = str(node.get("marketplace_listing_title") or node.get("custom_title") or "").strip()
                subtitles = []
                for flag in node.get("custom_sub_titles_with_rendering_flags") or []:
                    if isinstance(flag, dict) and flag.get("subtitle"):
                        subtitles.append(str(flag["subtitle"]))
                sub_str = " | ".join(subtitles)
                combo = f"{title} {sub_str}".strip()
                cl = combo.lower()

                # Strict GraphQL seller-entity check (blocks business Pages & dealer names)
                seller_obj = node.get("marketplace_listing_seller") or {}
                s_name = str(seller_obj.get("name") or "").lower()
                s_type = str(seller_obj.get("__typename") or "")
                if s_type and s_type != "User":
                    continue
                if any(w in s_name for w in ("auto", "motor", "car", "truck", "ford", "chevy", "chevrolet", "toyota", "honda", "dodge", "ram", "jeep", "gmc", "nissan", "kia", "hyundai", "sales", "group", "llc", "inc", "outlet", "pre-owned", "preowned", "lot", "center", "centre", "wholesale", "mart", "plaza")):
                    continue

                raw_node_str = json.dumps(node).lower()
                if '"__typename": "page"' in raw_node_str or '"is_dealership": true' in raw_node_str or "commerce_merchant" in raw_node_str:
                    continue
                if any(w in raw_node_str for w in ("auto sales", "auto group", "auto mart", "motors", "pre-owned", "preowned", "carfax", "autocheck", "stock #", "stk#", "bhph", "buy here", "we finance", "guaranteed credit")):
                    continue
                if node.get("is_dealership") is True:
                    continue
                if not any(re.search(r"\b" + re.escape(mk) + r"\b", title.lower()) for mk in AUTO_MAKES):
                    continue
                if any(w in cl for w in DEALER_WORDS) or any(w in cl for w in NON_AUTO_WORDS):
                    continue

                ym = re.search(r"\b(19[0-9]{2}|20[0-2][0-9])\b", combo)
                if ym and int(ym.group(1)) < 2013:
                    continue

                mi_k = re.search(r"\b([0-9]{1,3})\s*[kK]\s*(?:mi|miles)?\b", sub_str)
                mi_full = re.search(r"\b([0-9]{1,3},[0-9]{3})\s*(?:mi|miles)\b", sub_str.lower())
                mi = int(mi_k.group(1)) * 1000 if mi_k else (int(mi_full.group(1).replace(",", "")) if mi_full else 65000)
                if mi > 150000:
                    continue

                loc_obj = (node.get("location") or {}).get("reverse_geocode") or {}
                city_st = ", ".join(x for x in [loc_obj.get("city"), loc_obj.get("state")] if x)
                display_title = f"{title} ({sub_str})" if sub_str else title
                if city_st:
                    display_title = f"{display_title} [{city_st}]"

                book = _est_book(combo, ask, miles=mi)
                spread = min(book - ask, 8000)
                hits.append({
                    "source": node.get("_hub_label", "FB Private"),
                    "title": display_title[:105],
                    "ask": ask,
                    "book": ask + spread,
                    "spread": spread,
                    "url": f"{base_mp}/marketplace/item/{lid}/"
                })

            st.caption(f"Fast Scan Telemetry: {len(gql_raw_listings)} JSON nodes captured -> {len(hits)} clean private-party vehicles.")
    except Exception as e:
        st.warning(f"GraphQL Miner notice: {e}")
    return hits

def send_fb_marketplace_message(item_url, msg_text):
    if not os.path.exists(FB_PROFILE_DIR):
        return False, "Connect your FB session first."
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            ctx = p.chromium.launch_persistent_context(FB_PROFILE_DIR, headless=False, viewport={"width": 1280, "height": 900})
            ctx.route("**/*.{png,jpg,jpeg,gif,webp,svg,mp4,woff,woff2,ttf}", lambda r: r.abort())
            ctx.route("**/*.{png,jpg,jpeg,gif,webp,svg,mp4,woff,woff2,ttf}", lambda r: r.abort())
            ctx.route("**/*.{png,jpg,jpeg,gif,webp,svg,mp4,woff,woff2,ttf}", lambda r: r.abort())
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(item_url, wait_until="domcontentloaded", timeout=20000)
            page.wait_for_timeout(3500)
            box = page.locator("textarea").first
            if box.count() > 0:
                box.fill(msg_text)
                page.wait_for_timeout(800)
                send_btn = page.locator("[aria-label='Send'], div[role='button']:has-text('Send')").first
                if send_btn.count() > 0:
                    send_btn.click()
                    page.wait_for_timeout(2000)
                    ctx.close()
                    return True, "Message sent directly on Facebook Marketplace!"
            ctx.close()
            return False, "Could not locate message box (session may need refresh or listing sold)."
    except Exception as e:
        return False, str(e)

@track_execution("deal_miner", "universal_deal_miner")
def run_universal_deal_miner(DB_PATH, CUR_USER, kw="", max_p=55000, radius_mi=200):
    found = _scrape_fb_marketplace_auth(kw, max_p, radius_mi)

    # Direct Cars.com Private-Seller 0-200 mile search anchored to Milton, WV (25541)
    try:
        dist_param = "all" if int(radius_mi) >= 200 else str(max(10, int(radius_mi)))
        q_kw = urllib.parse.quote(kw.strip())
        cars_url = (
            f"https://cars.com[]=private"
            f"&stock_type=used&year_min=2013&mileage_max=150000"
            f"&list_price_max={int(max_p)}&maximum_distance={dist_param}"
            f"&zip=25541&sort=listed_at_desc&page_size=50"
            + (f"&keyword={q_kw}" if q_kw else "")
        )
        r = c_req.get(cars_url, impersonate="chrome", timeout=12)
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, "html.parser")
            for card in soup.select(".vehicle-card, [data-testid='vehicle-card']")[:40]:
                t_el = card.select_one("h2, .title, [data-testid='vehicle-card-title']")
                p_el = card.select_one(".primary-price, [data-testid='primary-price']")
                m_el = card.select_one(".mileage, [data-testid='mileage']")
                a_el = card.select_one("a[href*='/vehicledetail/']")
                if not (t_el and p_el and a_el):
                    continue
                title = " ".join(t_el.get_text(" ", strip=True).split())
                p_digits = re.sub(r"[^0-9]", "", p_el.get_text())
                ask = int(p_digits) if p_digits else 0
                if ask < 3500 or ask > int(max_p):
                    continue
                mi_digits = re.sub(r"[^0-9]", "", m_el.get_text()) if m_el else ""
                mi = int(mi_digits) if mi_digits else 65000
                if mi > 150000:
                    continue
                href = a_el.get("href", "")
                if href.startswith("/"):
                    href = "https://cars.com" + href
                if any(w in title.lower() for w in DEALER_WORDS):
                    continue
                book = _est_book(title, ask, miles=mi)
                spread = min(book - ask, 7500)
                found.append({
                    "source": f"Cars.com Private (<={radius_mi} mi)",
                    "title": f"{title} ({mi:,} mi)" if mi_digits else title,
                    "ask": ask,
                    "book": ask + spread,
                    "spread": spread,
                    "url": href
                })
    except Exception:
        pass

    seen = set()
    unique_found = []
    for item in found:
        if item["url"] not in seen:
            seen.add(item["url"])
            unique_found.append(item)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("CREATE TABLE IF NOT EXISTS mined_blacklist (url TEXT PRIMARY KEY)")
    bl_urls = {r[0] for r in conn.execute("SELECT url FROM mined_blacklist").fetchall()}
    created = {"Hot": 0, "Warm": 0, "Cold": 0}

    for it in unique_found:
        if it["url"] in bl_urls:
            continue
        if conn.execute("SELECT 1 FROM leads WHERE notes LIKE ? AND owner_user=?", (f"%{it['url']}%", CUR_USER)).fetchone():
            continue
        sp = it["spread"]
        if sp >= 2200:
            prio, sc, act = "Hot", min(99, 85 + int(sp / 600)), "MESSAGE ASAP - Under-Book Private Seller!"
        elif sp >= 800:
            prio, sc, act = "Warm", min(84, 65 + int(sp / 250)), "Follow Up Today - Good Spread"
        else:
            prio, sc, act = "Cold", max(40, min(64, 52 + int(sp / 200))), "Private Seller Trade-In Outreach"

        nt = f"PRIVATE SELLER ({prio.upper()} | {it['source']}): Ask ${it['ask']:,} vs Est. Book ${it['book']:,} (${sp:,} spread). URL: {it['url']}"
        conn.execute(
            "INSERT INTO leads (name, phone, email, vehicle, source, score, priority, status, next_action, notes, gross, created_at, owner_user) VALUES (?, 'See Listing', '', ?, ?, ?, ?, 'new', ?, ?, ?, ?, ?)",
            (f"Private Seller ({it['source'].split()[0]})", it["title"], it["source"], sc, prio, act, nt, float(max(sp, 500)), datetime.now().strftime("%Y-%m-%d %H:%M"), CUR_USER)
        )
        created[prio] += 1
    conn.commit()
    conn.close()
    return sorted(unique_found, key=lambda x: x["spread"], reverse=True), created

@track_execution("deal_miner", "buyer_intent_miner")
def run_buyer_intent_miner(DB_PATH, CUR_USER):
    buyers = []
    seen_urls = set()

    intent_phrases = (
        "wtb", "want to buy", "looking to buy", "looking for a", "in the market",
        "shopping for", "price check", "thinking of buying", "thinking about buying",
        "pull the trigger", "anyone selling", "buying a "
    )
    part_words = (
        "wheel", "tire", "light", "taillight", "headlight", "exhaust", "spoiler",
        "wing", "hood", "bumper", "seat", "tuner", "intake", "grille", "emblem",
        "badge", "fender", "cover", "mat", "part", "coilover", "spring", "header"
    )

    # 1. Direct Reddit JSON search across Mustang, Ford, F150, Bronco & Raptor subs
    r_host = "https://reddit.com"
    reddit_qs = [
        'subreddit:Mustang OR subreddit:Ford (ROUSH OR Shelby OR GT350 OR GT500 OR "Mach 1" OR "Dark Horse") ("looking to buy" OR "in the market" OR "price check" OR WTB OR "thinking of buying")',
        'subreddit:f150 OR subreddit:FordRaptor OR subreddit:FordBronco (Raptor OR ROUSH OR Bronco OR "F-250" OR "King Ranch") ("looking to buy" OR "in the market" OR "price check" OR WTB)',
    ]
    for rq in reddit_qs:
        try:
            ru = f"https://{r_host}/search.json?q={urllib.parse.quote(rq)}&sort=new&t=month&limit=25"
            r = c_req.get(ru, impersonate="chrome", timeout=8)
            if r.status_code == 200:
                children = (r.json().get("data") or {}).get("children") or []
                for ch in children:
                    d = ch.get("data") or {}
                    title = str(d.get("title") or "").strip()
                    selftext = str(d.get("selftext") or "").strip()
                    permalink = str(d.get("permalink") or "")
                    if not title or not permalink:
                        continue
                    low = (title + " " + selftext).lower()
                    if any(x in low for x in ("[fs]", "for sale", "fs:", "selling my", "just bought", "picked up my")):
                        continue
                    if any(pt in title.lower() for pt in part_words):
                        continue
                    if not any(x in low for x in intent_phrases):
                        continue
                    full_u = f"https://{r_host}{permalink}"
                    if full_u not in seen_urls:
                        seen_urls.add(full_u)
                        sub = d.get("subreddit_name_prefixed", "Reddit")
                        snip = f"[{sub}] {selftext[:170]}" if selftext else f"Active buyer thread in {sub}"
                        buyers.append({"title": title, "snippet": snip, "url": full_u})
        except Exception:
            pass

    # 2. Live Mustang6G, SVTP & F150Forum Boards (Verified URLs)
    try:
        from playwright.sync_api import sync_playwright
        os.makedirs(FB_PROFILE_DIR, exist_ok=True)
        forum_boards = [
            ("Mustang6G Vehicles", "https://mustang6g.com", "/forums/forums/vehicles-for-sale.132/"),
            ("Mustang6G Shelby GT350/500", "https://mustang6g.com", "/forums/forums/shelby-gt350-mustang.70/"),
            ("SVTP Mustangs Buy/Sell", "https://svtperformance.com", "/forums/forums/mustangs-buy-sell.338/"),
            ("F150Forum Trades & Sales", "https://f150forum.com", "/f122/"),
        ]
        with sync_playwright() as p:
            ctx = p.chromium.launch_persistent_context(
                FB_PROFILE_DIR,
                headless=False,
                args=["--disable-blink-features=AutomationControlled"],
                viewport={"width": 1200, "height": 800}
            )
            ctx.route("**/*.{png,jpg,jpeg,gif,webp,svg,mp4,woff,woff2,ttf}", lambda r: r.abort())
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            for board_name, host, path in forum_boards:
                try:
                    page.goto(f"https://{host}{path}", wait_until="domcontentloaded", timeout=10000)
                    page.wait_for_timeout(1600)
                    links = page.evaluate("""() => Array.from(document.querySelectorAll("a[href*='/threads/'], a[id^='thread_title_']")).map(a => ({t: a.innerText || '', h: a.getAttribute('href') || ''}))""")
                    for item in links:
                        t = " ".join(item.get("t", "").split())
                        tl = t.lower()
                        if any(pt in tl for pt in part_words):
                            continue
                        if not any(x in tl for x in intent_phrases):
                            continue
                        href = item.get("h", "")
                        if href.startswith("/"):
                            href = f"https://{host}{href}"
                        if href.startswith("http") and href not in seen_urls:
                            seen_urls.add(href)
                            buyers.append({"title": t, "snippet": f"Active Buyer Thread on {board_name}", "url": href})
                except Exception:
                    pass
            ctx.close()
    except Exception:
        pass

    conn = sqlite3.connect(DB_PATH)
    added = 0
    for b in buyers:
        if not conn.execute("SELECT 1 FROM leads WHERE notes LIKE ? AND owner_user=?", (f"%{b['url']}%", CUR_USER)).fetchone():
            low = (b["title"] + b["snippet"]).lower()
            tag = "ROUSH Buyer" if "roush" in low else ("Shelby Buyer" if "shelby" in low else "Ford Buyer")
            nt = f"AUTO-MINED BUYER: {b['snippet'][:170]} | Thread: {b['url']}"
            conn.execute(
                "INSERT INTO leads (name, phone, email, vehicle, source, score, priority, status, next_action, notes, gross, created_at, owner_user) VALUES (?, 'Forum/Web DM', '', ?, 'Web Buyer Miner', 92, 'Hot', 'new', 'DM Buyer ASAP!', ?, 3500, ?, ?)",
                (f"{tag} Lead", b["title"][:85], nt, datetime.now().strftime("%Y-%m-%d %H:%M"), CUR_USER)
            )
            added += 1
    conn.commit()
    conn.close()
    return buyers, added

def render_deal_miner(DB_PATH, CUR_USER, fetch_generations_inventory):
    st.subheader("Bryce's Autonomous 200-Mile Deal & Buyer Miner")
    st.caption("Private to Bryce | Mines eBay Motors, Cars.com Private Sellers & Web/Forum Buyers (2013+, 0-150k mi) up to 200 mi from Hurricane WV")

    conn_init = sqlite3.connect(DB_PATH)
    conn_init.execute("CREATE TABLE IF NOT EXISTS mined_blacklist (url TEXT PRIMARY KEY)")
    conn_init.commit()
    conn_init.close()

    m_sub1, m_sub2, m_sub3 = st.tabs([
        "1. Live 0-200 Mi Private-Party Scanner",
        "2. ROUSH / Shelby / Ford Buyer Miner",
        "3. Mined CRM Leads (Hot / Warm / Cold)"
    ])

    with m_sub1:
        fb_c1, fb_c2 = st.columns([2.5, 1.5])
        fb_ready = os.path.exists(FB_PROFILE_DIR)
        fb_c1.info("Facebook Session: **Connected (Live Marketplace Active)**" if fb_ready else "Facebook Session: **Not Connected** ? Click button on right to log in once on your ROG Ally.")
        if fb_c2.button("Connect / Refresh FB Login", use_container_width=True, key="btn_fb_login"):
            st.warning("Opening Chrome on your ROG Ally?log into Facebook within 90 seconds, then close the window.")
            launch_fb_login_window()
            st.rerun()
        c1, c2, c3, c4 = st.columns([1.7, 1.3, 1.0, 1.3])
        kw = c1.text_input("Make / Model (Blank = ALL)", value="", placeholder="All makes, or F-150, Tacoma...", key="miner_kw")
        rad = c2.slider("Radius from Hurricane WV (mi)", 25, 200, 150, 25, key="miner_rad")
        max_p = c3.number_input("Max Ask ($)", 3000, 120000, 55000, 2500, key="miner_max")
        if c4.button("Mine & Push to CRM", use_container_width=True, key="btn_mine_all"):
            with st.spinner(f"Mining 2013+ vehicles (0-150k mi) within {rad} miles of Hurricane WV..."):
                hits, counts = run_universal_deal_miner(DB_PATH, CUR_USER, kw, max_p, rad)
                st.session_state["mined_deals"] = hits
                st.success(f"Scanned {len(hits)} vehicles! Added to your CRM: **{counts['Hot']} HOT** | **{counts['Warm']} WARM** | **{counts['Cold']} COLD** leads.")

        for d in st.session_state.get("mined_deals", [])[:25]:
            with st.container(border=True):
                dc1, dc2 = st.columns([3.2, 1.1])
                tier = "HOT" if d["spread"] >= 2200 else ("WARM" if d["spread"] >= 800 else "COLD")
                dc1.markdown(f"""**[{tier}] {d['title']}** ({d['source']})  
Ask: **${d['ask']:,}** | Est. Book: **${d['book']:,}** | Spread: **${d['spread']:,}**""")
                dc2.link_button("View Listing", d["url"], use_container_width=True)

    with m_sub2:
        if st.button("Mine Live ROUSH / Shelby / Ford Buyers & Push to CRM", use_container_width=True, key="btn_mine_buyers"):
            with st.spinner("Scanning recent forums & Reddit for active ROUSH, Shelby & Ford buyers..."):
                bh, ba = run_buyer_intent_miner(DB_PATH, CUR_USER)
                st.session_state["mined_buyers"] = bh
                st.success(f"Found {len(bh)} recent buyer threads and added **{ba} NEW HOT BUYER LEADS** directly to your CRM!")
        for b in st.session_state.get("mined_buyers", []):
            with st.container(border=True):
                bc1, bc2 = st.columns([3.2, 1.1])
                bc1.markdown(f"""**{b['title']}**  
{b['snippet']}""")
                bc2.link_button("Message Buyer", b["url"], use_container_width=True)

    with m_sub3:
        conn = sqlite3.connect(DB_PATH)
        all_rows = conn.execute(
            "SELECT id, name, vehicle, source, score, priority, notes, gross FROM leads WHERE owner_user=? AND status != 'sold' ORDER BY score DESC, id DESC",
            (CUR_USER,)
        ).fetchall()

        hot_rows = [r for r in all_rows if str(r[5]).lower() == "hot"]
        warm_rows = [r for r in all_rows if str(r[5]).lower() == "warm"]
        cold_rows = [r for r in all_rows if str(r[5]).lower() not in ("hot", "warm")]

        if st.button("Clear All Unworked Mined Leads (Keep Blacklist)", key="btn_purge_mined"):
            conn.execute("DELETE FROM leads WHERE owner_user=? AND status='new' AND source LIKE 'Huntington%' OR (owner_user=? AND status='new' AND source LIKE 'Columbus%')", (CUR_USER, CUR_USER))
            conn.commit()
            st.toast("Cleared old test leads! Blacklist preserved.")
            st.rerun()
        m1, m2, m3 = st.columns(3)
        m1.metric("HOT Leads ($2,200+ Under Book / Buyers)", len(hot_rows))
        m2.metric("WARM Leads ($800-$2,199 Spread)", len(warm_rows))
        m3.metric("COLD Leads (Market / Trade-In)", len(cold_rows))

        t_hot, t_warm, t_cold = st.tabs([
            f"HOT ({len(hot_rows)})",
            f"WARM ({len(warm_rows)})",
            f"COLD ({len(cold_rows)})"
        ])

        def _render_lead_cards(rows_list, tier_tag):
            if not rows_list:
                st.info(f"No {tier_tag} leads right now.")
                return
            for lid, lname, lveh, lsrc, lscore, lprio, lnotes, lgross in rows_list[:40]:
                with st.container(border=True):
                    lc1, lc2, lc3 = st.columns([2.8, 1.1, 1.1])
                    lc1.markdown(f"""**{lname}** (Score: **{lscore}**) ? **{lveh}**  
Source: `{lsrc}` | Est. Upside: **${float(lgross or 0):,.0f}**  
*{lnotes}*""")
                    link_part = ""
                    if "http" in str(lnotes):
                        link_part = "http" + str(lnotes).split("http", 1)[1].split()[0]
                        lc2.link_button("Open & Message", link_part, use_container_width=True)
                    if "https://facebook.com" in link_part:
                        dm_txt = st.text_input("Direct FB Message", value=f"Hey! Saw your {lveh} on Marketplace. I'm Bryce at Generations Ford in Hurricane?we're buying clean 2013+ vehicles right now and can give you a fast check today or top trade value. Still available?", key=f"fb_msg_in_{tier_tag}_{lid}")
                        if lc2.button("Send FB Message Now", key=f"send_fb_{tier_tag}_{lid}", use_container_width=True):
                            ok, status_msg = send_fb_marketplace_message(link_part, dm_txt)
                            if ok:
                                st.success(status_msg)
                            else:
                                st.error(status_msg)
                    if lc3.button("Mark Bad / Delete", key=f"bad_lead_{tier_tag}_{lid}", use_container_width=True):
                        c_del = sqlite3.connect(DB_PATH)
                        if link_part:
                            c_del.execute("INSERT OR IGNORE INTO mined_blacklist (url) VALUES (?)", (link_part,))
                        c_del.execute("DELETE FROM leads WHERE id=?", (lid,))
                        c_del.commit()
                        c_del.close()
                        st.toast("Marked bad & permanently removed from CRM and future scans.")
                        st.rerun()

        with t_hot:
            _render_lead_cards(hot_rows, "hot")
        with t_warm:
            _render_lead_cards(warm_rows, "warm")
        with t_cold:
            _render_lead_cards(cold_rows, "cold")
        conn.close()
