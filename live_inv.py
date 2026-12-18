from curl_cffi import requests as c_req
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor
import re, json

def _parse_vdp(v_url):
    try:
        r = c_req.get(v_url, impersonate="chrome", timeout=10)
        if r.status_code != 200:
            return None
        soup = BeautifulSoup(r.text, "html.parser")
        cond = "New" if "/new/" in v_url else "Used"
        year, make, model, trim, price, miles, stock, vin, img_url = "2026", "Ford", "", "", 0, 10, "", "", ""

        # 1. Extract structured JSON-LD schema from Vehicle Detail Page
        for script in soup.select('script[type="application/ld+json"]'):
            try:
                data = json.loads(script.string or "")
                items = data if isinstance(data, list) else [data]
                for item in items:
                    if item.get("@type") in ("Vehicle", "Car", "Product"):
                        year = str(item.get("vehicleModelDate") or year)
                        b = item.get("brand", {})
                        make = b.get("name", make) if isinstance(b, dict) else str(b or make)
                        model = str(item.get("model") or item.get("name") or "")
                        trim = str(item.get("vehicleConfiguration") or "")
                        vin = str(item.get("vehicleIdentificationNumber") or "")
                        stock = str(item.get("sku") or (vin[-6:] if vin else ""))
                        offers = item.get("offers", {})
                        if isinstance(offers, list) and offers:
                            offers = offers[0]
                        if isinstance(offers, dict) and offers.get("price"):
                            price = int(float(str(offers["price"]).replace(",", "")))
                        img_raw = item.get("image")
                        if isinstance(img_raw, list) and img_raw:
                            img_url = img_raw[0] if isinstance(img_raw[0], str) else img_raw[0].get("url", "")
                        elif isinstance(img_raw, str):
                            img_url = img_raw
            except Exception:
                pass

                # 1b. Deep Dealer.com embedded JSON / HTML price & mileage fallback
        raw_html = r.text
        if not price or price <= 0:
            for pat in [
                r'"finalPrice"\s*:\s*"?\$?([1-9][0-9,]{3,6})"?',
                r'"internetPrice"\s*:\s*"?\$?([1-9][0-9,]{3,6})"?',
                r'"sellingPrice"\s*:\s*"?\$?([1-9][0-9,]{3,6})"?',
                r'"askingPrice"\s*:\s*"?\$?([1-9][0-9,]{3,6})"?',
                r'"msrp"\s*:\s*"?\$?([1-9][0-9,]{3,6})"?',
                r'data-price=["\']\$?([1-9][0-9,]{3,6})["\']',
                r'class="[^"]*(?:final-price|internet-price|price-value)[^"]*"[^>]*>\s*\$?([1-9][0-9,]{3,6})',
            ]:
                m_p = re.search(pat, raw_html, re.IGNORECASE)
                if m_p:
                    val = int(m_p.group(1).replace(",", ""))
                    if 3000 <= val <= 350000:
                        price = val
                        break
    
        m_mi = re.search(r'"odometer"\s*:\s*"?([0-9,]{1,7})"?', raw_html, re.IGNORECASE)
        if m_mi:
            miles = int(m_mi.group(1).replace(",", ""))
    
        # 2. Fallback to OpenGraph / Page Title if needed
        if not model:
            og_t = soup.select_one('meta[property="og:title"]')
            title_txt = og_t["content"] if og_t else (soup.title.string if soup.title else "")
            ym = re.search(r"\b(20[1-2][0-9])\b", title_txt)
            if ym:
                year = ym.group(1)
            clean_t = re.sub(r"^20[1-2][0-9]\s+Ford\s+(?:New|Used)\s+", "", title_txt.split("|")[0], flags=re.I)
            clean_t = re.sub(r"\b20[1-2][0-9]\s+Ford\s+", "", clean_t, flags=re.I)
            model = re.sub(r"For Sale.*$", "", clean_t, flags=re.I).strip()

        if not img_url:
            og_i = soup.select_one('meta[property="og:image"]')
            if og_i and og_i.get("content"):
                img_url = og_i["content"]

        if img_url.startswith("//"):
            img_url = "https:" + img_url

        if not stock:
            sm = re.search(r"Stock\s*(?:#|Number)?:?\s*([A-Z0-9]{4,12})\b", soup.get_text(" "), re.I)
            stock = sm.group(1) if sm else v_url.split("-")[-1].replace(".htm", "")[:8].upper()

        h1_el = soup.select_one("h1")
        h1_txt = h1_el.get_text(" ", strip=True) if h1_el else ""
        t_txt = soup.title.get_text(" ", strip=True) if soup.title else ""
        veh_txt = f"{year} {make} {model} {trim} {h1_txt} {t_txt} {v_url}".lower()
        if v_url in ROUSH_URLS or "roush" in veh_txt:
            badge = "ROUSH"
        elif v_url in SHELBY_URLS or "shelby" in veh_txt:
            badge = "Shelby"
        else:
            badge = cond

        return {
            "stock": stock,
            "vin": vin,
            "condition": cond,
            "badge": badge,
            "year": year,
            "make": make,
            "model": model,
            "trim": f"VIN: {vin}" if vin else trim,
            "price": price,
            "miles": miles if cond == "New" else 25000,
            "url": v_url,
            "img": img_url
        }
    except Exception:
        return None

ROUSH_URLS = set()
SHELBY_URLS = set()

def _grab_links(host, p_path, out_s):
    try:
        r = c_req.get(host + p_path, impersonate="chrome", timeout=12)
        if r.status_code == 200:
            clean_html = r.text.replace("\/", "/")
            for m in re.findall(r"[\x27\"](/(?:new|used)/[^\x27\"<>\s]+\.htm)[\x27\"]", clean_html, re.I):
                out_s.add(host + m.split("?")[0])
            for m in re.findall(r"(https://www\.generationsford\.com/(?:new|used)/[^\x27\"<\s]+\.htm)", r.text, re.I):
                out_s.add(m.split("?")[0])
    except Exception:
        pass

def get_live_lot():
    host = "https://" + "www." + "generationsford.com"
    ROUSH_URLS.clear()
    SHELBY_URLS.clear()
    _grab_links(host, "/new-inventory/ford-roush-performance-trucks-for-sale-hurricane-west-virginia.htm", ROUSH_URLS)
    _grab_links(host, "/shelby.htm", SHELBY_URLS)
    try:
        res = c_req.get(host + "/sitemap.xml", impersonate="chrome", timeout=12)
        if res.status_code != 200:
            return []
        all_u = re.findall(r"<loc>(https://www\.generationsford\.com/(?:new|used)/[^<]+\.htm)</loc>", res.text)
        seen = set()
        comb = []
        for u in list(ROUSH_URLS) + list(SHELBY_URLS) + all_u:
            if u not in seen:
                seen.add(u)
                comb.append(u)
        prio = [u for u in comb if u in ROUSH_URLS or u in SHELBY_URLS or "roush" in u.lower() or "shelby" in u.lower()]
        oth = [u for u in comb if u not in prio]
        target_urls = (prio + oth)
        vehicles = []
        with ThreadPoolExecutor(max_workers=16) as ex:
            for item in ex.map(_parse_vdp, target_urls):
                if item and item.get("model"):
                    vehicles.append(item)
        return vehicles
    except Exception:
        return []
