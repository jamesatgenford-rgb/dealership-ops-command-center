import subprocess, time, sys, os, sqlite3, shutil
from datetime import datetime
from urllib.request import urlopen
from pyngrok import ngrok, conf

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "generations_data.db")
BACKUP_DIR = os.path.join(BASE_DIR, "db_backups")
LOG_PATH = os.path.join(BASE_DIR, "virtual_it.log")

conf.get_default().auth_token = "3NW9olEg5IJcuyjhzzXZk2vT7H0_27TVjDoE3wKEh7uUXA8pa"
STATIC_DOMAIN = "patience-expanse-pushcart.ngrok-free.dev"

def it_log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] [VIRTUAL IT] {msg}"
    print(line, flush=True)
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass

def heal_database():
    if not os.path.exists(DB_PATH):
        return
    try:
        conn = sqlite3.connect(DB_PATH, timeout=10)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=10000;")
        conn.commit()
        conn.close()
    except Exception as e:
        it_log(f"DB lock detected ({e}) - clearing stale lock files...")
        for ext in ("-wal", "-shm", "-journal"):
            lf = DB_PATH + ext
            if os.path.exists(lf):
                try:
                    os.remove(lf)
                    it_log(f"Removed stale lock file: {lf}")
                except Exception:
                    pass

def backup_database():
    if not os.path.exists(DB_PATH):
        return
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H")
    dest = os.path.join(BACKUP_DIR, f"generations_data_{stamp}.db")
    if not os.path.exists(dest):
        try:
            src = sqlite3.connect(DB_PATH, timeout=10)
            dst = sqlite3.connect(dest)
            src.backup(dst)
            dst.close()
            src.close()
            it_log(f"Saved hourly DB backup: {os.path.basename(dest)}")
            # Keep only the 24 most recent hourly backups
            backups = sorted(os.listdir(BACKUP_DIR))
            for old_b in backups[:-24]:
                os.remove(os.path.join(BACKUP_DIR, old_b))
        except Exception as e:
            it_log(f"Backup skipped: {e}")

def check_local_health():
    try:
        with urlopen("http://127.0.0", timeout=6) as r:
            return r.status == 200
    except Exception:
        return False

def start_streamlit():
    heal_database()
    return subprocess.Popen([
        sys.executable, "-m", "streamlit", "run", "app.py",
        "--server.port=8501",
        "--server.address=0.0.0.0",
        "--server.headless=true",
        "--server.enableCORS=false",
        "--server.enableXsrfProtection=false", "--server.enableWebsocketCompression=false"
    ], cwd=BASE_DIR)

def ensure_tunnel():
    try:
        tunnels = ngrok.get_tunnels()
        if any(STATIC_DOMAIN in t.public_url for t in tunnels):
            return True
    except Exception:
        pass
    try:
        ngrok.kill()
        time.sleep(1)
        ngrok.connect(8501, url=f"https://{STATIC_DOMAIN}")
        it_log(f"Connected permanent tunnel: https://{STATIC_DOMAIN}")
        return True
    except Exception as e:
        it_log(f"Tunnel reconnect failed: {e}")
        return False

if __name__ == "__main__":
    it_log("Initializing Virtual IT Watchdog & Generations Ford Command Center...")
    heal_database()
    backup_database()
    proc = start_streamlit()
    time.sleep(4)
    ensure_tunnel()

    print("\n" + "="*68)
    print("  LOCAL ROG LINK:              http://localhost:8501")
    print(f"  PERMANENT COWORKER LINK:     https://{STATIC_DOMAIN}")
    print("  VIRTUAL IT STATUS:           ACTIVE (Monitoring every 45s)")
    print("="*68 + "\n", flush=True)

    fail_streak = 0
    last_inv_refresh = time.time()

    try:
        while True:
            time.sleep(45)
            backup_database()

            # 1. Check if Streamlit process crashed or froze
            if proc.poll() is not None or not check_local_health():
                fail_streak += 1
                it_log(f"Health check warning ({fail_streak}/2) - server unresponsive.")
                if fail_streak >= 2:
                    it_log("AUTO-FIX: Terminating frozen server, healing DB, and restarting...")
                    try:
                        proc.terminate()
                        proc.wait(timeout=5)
                    except Exception:
                        proc.kill()
                    proc = start_streamlit()
                    time.sleep(4)
                    fail_streak = 0
                    it_log("AUTO-FIX COMPLETE: Server restored.")
            else:
                fail_streak = 0

            # 2. Verify ngrok tunnel is still alive
            ensure_tunnel()

            # 3. Silently refresh inventory cache in background every 6 hours
            if time.time() - last_inv_refresh > 21600:
                try:
                    import json
                    from live_inv import get_live_lot
                    items = get_live_lot()
                    if len(items) >= 2:
                        cache_f = os.path.join(BASE_DIR, "inv_cache.json")
                        with open(cache_f, "w", encoding="utf-8") as cf:
                            json.dump({"ts": time.time(), "items": items}, cf)
                        it_log(f"Background inventory sync complete ({len(items)} vehicles cached).")
                    last_inv_refresh = time.time()
                except Exception as e:
                    it_log(f"Background inventory sync deferred: {e}")
    except KeyboardInterrupt:
        it_log("Shutting down Virtual IT Watchdog...")
        ngrok.kill()
        proc.terminate()
