path = "app.py"
with open(path, "r", encoding="utf-8") as f:
    code = f.read()

if "import streamlit.components.v1 as components" not in code:
    code = code.replace(
        "import streamlit as st",
        "import streamlit as st\nimport streamlit.components.v1 as components",
        1
    )

old_cap = 'st.caption("⚡ Live mode active — new floor messages and private DMs appear automatically every 3 seconds.")'
btn_html = '''<div style="font-family:sans-serif;">
  <button id="gf-nb" onclick="Notification.requestPermission().then(p=>{
    document.getElementById('gf-nb').innerText =
      (p==='granted' ? '🔔 Desktop Pop-Up Alerts Active' : '⚠️ Blocked in Chrome');
  })" style="background:#003478;color:#fff;border:none;border-radius:6px;
             padding:6px 12px;font-size:13px;font-weight:600;cursor:pointer;">
    🔔 Enable Silent Desktop Pop-Up Alerts
  </button>
</div>
<script>
  if (window.Notification && Notification.permission === 'granted') {
    document.getElementById('gf-nb').innerText = '🔔 Desktop Pop-Up Alerts Active';
  }
</script>'''

if old_cap in code and "gf-nb" not in code:
    code = code.replace(
        old_cap,
        old_cap + '\n    components.html("""' + btn_html + '""", height=38)',
        1
    )

lines = code.splitlines()
out = []
in_live = False
patched = False

notify_block = '''    latest_row = conn.execute(
        "SELECT id, sender_user, sender_name, recipient_user, body "
        "FROM messages WHERE recipient_user='ALL' OR recipient_user=? "
        "ORDER BY id DESC LIMIT 1", (CUR_USER,)
    ).fetchone()
    conn.close()
    if latest_row:
        msg_id, s_user, s_name, r_user, m_body = latest_row
        prev_id = st.session_state.get("gf_last_seen_msg_id")
        st.session_state["gf_last_seen_msg_id"] = msg_id
        if prev_id is not None and msg_id > prev_id and s_user != CUR_USER:
            ch_tag = "Showroom Floor" if r_user == "ALL" else "Private DM"
            prev = (m_body[:80] + "...") if len(m_body) > 80 else m_body
            st.toast(f"💬 {s_name} ({ch_tag}): {prev}")
            t_txt = f"Generations Ford — {ch_tag}: {s_name}".replace('"', "'")
            b_txt = prev.replace('"', "'").replace("\\n", " ")
            components.html(f"""<script>
            (function() {{
              try {{
                if (window.Notification && Notification.permission === "granted") {{
                  new Notification("{t_txt}", {{ body: "{b_txt}", silent: true }});
                }}
              }} catch (e) {{}}
              try {{
                const orig = window.parent.document.title || "Generations Ford";
                let on = true;
                const iv = setInterval(() => {{
                  window.parent.document.title = on ? "(1) New Message • Generations Ford" : orig;
                  on = !on;
                }}, 1000);
                window.parent.addEventListener("focus", () => {{
                  clearInterval(iv);
                  window.parent.document.title = orig;
                }}, {{ once: true }});
              }} catch (e) {{}}
            }})();
            </script>""", height=0)'''

for line in lines:
    if "def live_chat_panels():" in line:
        in_live = True
    if in_live and not patched and line.strip() == "conn.close()":
        out.append(notify_block)
        patched = True
        continue
    out.append(line)

assert patched, "Could not patch live_chat_panels"
with open(path, "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
print("SILENT_NOTIFICATIONS_SUCCESS")
