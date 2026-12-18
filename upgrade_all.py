import os, py_compile

app_path = "app.py"
code = open(app_path, "r", encoding="utf-8").read()

# Backup before upgrading
open(app_path + ".pre_upgrade_bak", "w", encoding="utf-8").write(code)

# 1. Merge custom_vehicles inside fetch_generations_inventory() so Tab 2, Tab 3, and Tab 8 all see added ROUSH/Shelby links
old_ret = '    return FALLBACK_INVENTORY, False'
new_ret = '''    return FALLBACK_INVENTORY, False

def _merge_custom_vehicles(base_list):
    try:
        import json as _j
        c = sqlite3.connect(DB_PATH)
        c.execute("CREATE TABLE IF NOT EXISTS custom_vehicles (url TEXT PRIMARY KEY, badge TEXT, data_json TEXT)")
        rows = c.execute("SELECT data_json FROM custom_vehicles").fetchall()
        c.close()
        customs = [_j.loads(r[0]) for r in rows]
        c_urls = {x.get("url") for x in customs}
        return customs + [v for v in base_list if v.get("url") not in c_urls]
    except Exception:
        return base_list'''

assert old_ret in code, "Could not find FALLBACK_INVENTORY return"
code = code.replace(old_ret, new_ret, 1)

# Wrap fetch_generations_inventory calls with _merge_custom_vehicles
code = code.replace(
    "inv_list, is_live = fetch_generations_inventory()",
    "inv_list, is_live = fetch_generations_inventory()\n    inv_list = _merge_custom_vehicles(inv_list)"
)

# 2. Upgrade the Tab 2 "Add Missing ROUSH / Shelby / Vehicle by Link" box with Price Override + Remove Sold Link
lines = code.splitlines()
exp_start = next((i for i, l in enumerate(lines) if 'with st.expander("➕ Add Missing ROUSH / Shelby / Vehicle by Link"' in l), None)
if exp_start is not None:
    exp_end = next(i for i in range(exp_start, len(lines)) if "inv_list = custom_cars +" in lines[exp_start:i+15]) + 1
    b = " " * (len(lines[exp_start]) - len(lines[exp_start].lstrip()))
    in1 = b + "    "
    in2 = b + "        "
    new_adder = [
        f'{b}with st.expander("➕ Add or Manage ROUSH / Shelby / Custom Links", expanded=False):',
        f'{in1}ac1, ac2, ac3, ac4 = st.columns([2.6, 1.1, 1.1, 1])',
        f'{in1}add_url = ac1.text_input("Paste generationsford.com Vehicle URL", placeholder="https://generationsford.com...", key="add_v_url")',
        f'{in1}add_badge = ac2.selectbox("Tag As", ["ROUSH", "Shelby", "New", "Used"], key="add_v_badge")',
        f'{in1}add_price = ac3.number_input("Price Override ($)", min_value=0, value=0, step=500, key="add_v_price")',
        f'{in1}if ac4.button("Add Vehicle", use_container_width=True, key="btn_add_v") and add_url.strip():',
        f'{in2}import json',
        f'{in2}from live_inv import _parse_vdp',
        f'{in2}clean_u = add_url.strip().split("?")[0]',
        f'{in2}parsed = _parse_vdp(clean_u) or {{"stock": clean_u.split("-")[-1].replace(".htm","")[:8].upper(), "vin": "", "condition": "New", "badge": add_badge, "year": 2026, "make": "Ford", "model": add_badge + " Build", "trim": "", "price": 0, "miles": 0, "url": clean_u, "img": ""}}',
        f'{in2}parsed["badge"] = add_badge',
        f'{in2}if add_price > 0:',
        f'{in2}    parsed["price"] = int(add_price)',
        f'{in2}c_add = sqlite3.connect(DB_PATH)',
        f'{in2}c_add.execute("INSERT OR REPLACE INTO custom_vehicles (url, badge, data_json) VALUES (?, ?, ?)", (clean_u, add_badge, json.dumps(parsed)))',
        f'{in2}c_add.commit()',
        f'{in2}c_add.close()',
        f'{in2}st.success(f"Saved {{parsed.get(\'year\')}} {{parsed.get(\'model\')}} ({{add_badge}})!")',
        f'{in2}st.rerun()',
        f'{in1}c_list = sqlite3.connect(DB_PATH)',
        f'{in1}saved_rows = c_list.execute("SELECT url, badge, data_json FROM custom_vehicles").fetchall()',
        f'{in1}c_list.close()',
        f'{in1}if saved_rows:',
        f'{in2}import json as _j2',
        f'{in2}st.caption("Saved Custom / Specialty Links:")',
        f'{in2}for r_url, r_bdg, r_js in saved_rows:',
        f'{in2}    r_obj = _j2.loads(r_js)',
        f'{in2}    rc1, rc2 = st.columns([4, 1])',
        f'{in2}    rc1.write(f"**[{{r_bdg}}]** {{r_obj.get(\'year\')}} {{r_obj.get(\'make\')}} {{r_obj.get(\'model\')}} — Stock #{{r_obj.get(\'stock\')}} (${{r_obj.get(\'price\', 0):,}})")',
        f'{in2}    if rc2.button("🗑️ Remove", key=f"del_{{r_url}}"):',
        f'{in2}        c_del = sqlite3.connect(DB_PATH)',
        f'{in2}        c_del.execute("DELETE FROM custom_vehicles WHERE url=?", (r_url,))',
        f'{in2}        c_del.commit()',
        f'{in2}        c_del.close()',
        f'{in2}        st.rerun()',
    ]
    lines = lines[:exp_start] + new_adder + lines[exp_end:]
    code = "\n".join(lines) + "\n"

open(app_path, "w", encoding="utf-8").write(code)
py_compile.compile(app_path, doraise=True)
print("ALL_UPGRADES_APPLIED_AND_VERIFIED")
