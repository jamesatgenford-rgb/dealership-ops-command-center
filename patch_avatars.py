import re

path = "app.py"
with open(path, "r", encoding="utf-8") as f:
    code = f.read()

# Backup original file first
with open(path + ".bak", "w", encoding="utf-8") as f:
    f.write(code)

helper_code = '''import base64
AVATAR_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "avatars")
os.makedirs(AVATAR_DIR, exist_ok=True)

RIDE_IMAGES = {
    "🛻 ROUSH F-150 Supercharged": "https://unsplash.com",
    "🏎️ Shelby GT500 Track Pack": "https://unsplash.com",
    "🚙 Bronco Raptor 4WD": "https://unsplash.com",
    "🛻 F-250 Power Stroke Tremor": "https://unsplash.com",
    "🐎 Mustang Dark Horse V8": "https://unsplash.com",
    "🏁 Ford GT Heritage Edition": "https://unsplash.com",
    "🛻 Maverick Tremor Off-Road": "https://unsplash.com",
    "⚡ F-150 Lightning Platinum": "https://unsplash.com",
    "🚙 Explorer ST Twin-Turbo": "https://unsplash.com",
}

def avatar_img_src(val):
    if val and str(val).startswith("CUSTOM:"):
        fname = str(val).split(":", 1)[1]
        fpath = os.path.join(AVATAR_DIR, fname)
        if os.path.exists(fpath):
            ext = os.path.splitext(fname)[1].lower().lstrip(".") or "png"
            if ext == "jpg":
                ext = "jpeg"
            with open(fpath, "rb") as img_f:
                b64 = base64.b64encode(img_f.read()).decode("utf-8")
            return f"data:image/{ext};base64,{b64}"
    return RIDE_IMAGES.get(val, "https://unsplash.com")

def avatar_html(val, size=48):
    src = avatar_img_src(val)
    return f'<img src="{src}" style="width:{size}px;height:{size}px;border-radius:50%;object-fit:cover;border:2px solid #003478;vertical-align:middle;margin-right:8px;" />'
'''

# 1. Insert helper_code right after MY_AVATAR = get_user_avatar(CUR_USER)
code = code.replace(
    "MY_AVATAR = get_user_avatar(CUR_USER)",
    "MY_AVATAR = get_user_avatar(CUR_USER)\n" + helper_code,
    1
)

# 2. Upgrade Settings avatar picker + add custom photo uploader
old_settings = '''        cur_idx = FORD_RIDES.index(MY_AVATAR) if MY_AVATAR in FORD_RIDES else 0
        new_ride = st.selectbox("My Ford Profile Ride", FORD_RIDES, index=cur_idx)'''

new_settings = '''        cur_idx = FORD_RIDES.index(MY_AVATAR) if MY_AVATAR in FORD_RIDES else 0
        st.markdown(f"{avatar_html(MY_AVATAR, 64)} **Current Profile Picture**", unsafe_allow_html=True)
        new_ride = st.selectbox("Choose Preset Ford Ride Photo", FORD_RIDES, index=cur_idx)
        up_pic = st.file_uploader("Or Upload Your Own Photo (Headshot / Custom Car)", type=["png", "jpg", "jpeg", "webp"], key="up_avatar")
        if up_pic is not None:
            ext = os.path.splitext(up_pic.name)[1].lower() or ".png"
            saved_name = f"{CUR_USER}{ext}"
            with open(os.path.join(AVATAR_DIR, saved_name), "wb") as out_f:
                out_f.write(up_pic.getbuffer())
            new_ride = f"CUSTOM:{saved_name}"'''

code = code.replace(old_settings, new_settings, 1)

# 3. Replace text {MY_AVATAR} in the top header with circular photo
old_header = '''    <h1>🏆 GENERATIONS FORD — TOP SALES COMMAND CENTER</h1>
    <p>{MY_AVATAR} • {rep_name} ({rep_title}) • Cell: {cell_phone} • Work: {work_phone} • WV's Only Authorized ROUSH Dealer</p>'''

new_header = '''    <div style="display:flex;align-items:center;gap:14px;">
        {avatar_html(MY_AVATAR, 58)}
        <div>
            <h1 style="margin:0;">🏆 GENERATIONS FORD — TOP SALES COMMAND CENTER</h1>
            <p style="margin:4px 0 0 0;">{rep_name} ({rep_title}) • Cell: {cell_phone} • Work: {work_phone} • WV's Only Authorized ROUSH Dealer</p>
        </div>
    </div>'''

code = code.replace(old_header, new_header, 1)

# 4. Replace text `[{s_av}]` in Group Chat and DMs with mini circular profile pictures
old_chat_line = '''st.markdown(f"**{s_name}** `[{s_av}]` `({s_time})`: {b_txt}")'''
new_chat_line = '''st.markdown(f"{avatar_html(s_av, 28)} **{s_name}** `({s_time})`: {b_txt}", unsafe_allow_html=True)'''
code = code.replace(old_chat_line, new_chat_line)

with open(path, "w", encoding="utf-8") as f:
    f.write(code)

print("Successfully patched app.py with circular profile pictures!")
