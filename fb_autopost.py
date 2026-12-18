import os, re, tempfile, requests

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FB_PROFILE_DIR = os.path.join(_BASE_DIR, "fb_session")

def get_fb_profile_dir(owner_user: str = "bryce") -> str:
    clean_u = re.sub(r"[^a-zA-Z0-9_-]", "", str(owner_user or "bryce").strip().lower()) or "bryce"
    if clean_u == "bryce":
        return prof_dir
    return os.path.join(_BASE_DIR, "fb_sessions", clean_u)

def _download_temp_img(img_url):
    if not img_url or not str(img_url).startswith("http"):
        return None
    try:
        r = requests.get(img_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if r.status_code == 200 and len(r.content) > 1500:
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
            tmp.write(r.content)
            tmp.close()
            return tmp.name
    except Exception:
        pass
    return None

def post_vehicle_to_fb_feed(caption_text, img_url="", auto_submit=False, owner_user="bryce"):
    prof_dir = get_fb_profile_dir(owner_user)
    if not os.path.exists(prof_dir):
        return False, "Connect your Facebook login first in Deal Miner or Posts tab."
    img_path = _download_temp_img(img_url)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            ctx = p.chromium.launch_persistent_context(prof_dir, headless=False, viewport={"width": 1280, "height": 900})
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto("https://www." + "facebook.com" + "/", wait_until="domcontentloaded", timeout=25000)
            page.wait_for_timeout(4000)
            composer = page.locator("div[role='button']:has-text(\"What's on your mind\")").first
            if composer.count() > 0:
                composer.click()
                page.wait_for_timeout(2000)
            textbox = page.locator("div[role='dialog'] div[contenteditable='true']").first
            if textbox.count() > 0:
                textbox.fill(caption_text)
                page.wait_for_timeout(1000)
            if img_path:
                file_inp = page.locator("div[role='dialog'] input[type='file']").first
                if file_inp.count() > 0:
                    file_inp.set_input_files(img_path)
                    page.wait_for_timeout(3000)
            if auto_submit:
                post_btn = page.locator("div[role='dialog'] div[aria-label='Post'], div[role='dialog'] div[role='button']:has-text('Post')").last
                if post_btn.count() > 0:
                    post_btn.click()
                    page.wait_for_timeout(4000)
                    ctx.close()
                    return True, "Published directly to your Facebook Feed!"
            page.wait_for_timeout(15000)
            ctx.close()
            return True, "Post prepared & uploaded in browser!"
    except Exception as e:
        return False, str(e)
    finally:
        if img_path and os.path.exists(img_path):
            try:
                os.remove(img_path)
            except Exception:
                pass

def post_vehicle_to_marketplace(vehicle_dict, caption_text, auto_submit=False, owner_user="bryce"):
    prof_dir = get_fb_profile_dir(owner_user)
    if not os.path.exists(prof_dir):
        return False, "Connect your Facebook login first in Deal Miner or Posts tab."
    img_path = _download_temp_img(vehicle_dict.get("img", ""))
    yr = str(vehicle_dict.get("year", "2024"))
    make = "Ford"
    model = str(vehicle_dict.get("model", "F-150"))
    price = str(int(vehicle_dict.get("price", 0) or 39995))
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            ctx = p.chromium.launch_persistent_context(prof_dir, headless=False, viewport={"width": 1280, "height": 900})
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            mp_create = "https://www." + "facebook.com" + "/marketplace/create/vehicle"
            page.goto(mp_create, wait_until="domcontentloaded", timeout=25000)
            page.wait_for_timeout(4500)
            if img_path:
                f_inp = page.locator("input[type='file']").first
                if f_inp.count() > 0:
                    f_inp.set_input_files(img_path)
                    page.wait_for_timeout(3000)
            for inp in page.locator("input[type='text']").all():
                lbl = (inp.get_attribute("aria-label") or inp.get_attribute("placeholder") or "").lower()
                if "price" in lbl:
                    inp.fill(price)
                elif "make" in lbl:
                    inp.fill(make)
                elif "model" in lbl:
                    inp.fill(model)
                elif "year" in lbl:
                    inp.fill(yr)
            desc = page.locator("textarea").first
            if desc.count() > 0:
                desc.fill(caption_text)
            page.wait_for_timeout(2000)
            if auto_submit:
                nxt = page.locator("div[aria-label='Next'], div[role='button']:has-text('Next')").first
                if nxt.count() > 0:
                    nxt.click()
                    page.wait_for_timeout(2500)
                pub = page.locator("div[aria-label='Publish'], div[role='button']:has-text('Publish')").first
                if pub.count() > 0:
                    pub.click()
                    page.wait_for_timeout(4000)
                    ctx.close()
                    return True, "Published vehicle directly to Facebook Marketplace!"
            page.wait_for_timeout(20000)
            ctx.close()
            return True, "Marketplace vehicle form filled & photo uploaded!"
    except Exception as e:
        return False, str(e)
    finally:
        if img_path and os.path.exists(img_path):
            try:
                os.remove(img_path)
            except Exception:
                pass
