import os, sqlite3, hashlib

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generations_data.db")
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

FORD_RIDES = [
    "🔥 ROUSH F-150 Supercharged",
    "🐍 Shelby GT500 Track Pack",
    "🏜️ Bronco Raptor 4WD",
    "💪 F-250 Power Stroke Tremor",
    "🐎 Mustang Dark Horse V8",
    "🏁 Ford GT Heritage Edition",
    "🌲 Maverick Tremor Off-Road",
    "⚡ F-150 Lightning Platinum",
    "🚙 Explorer ST Twin-Turbo"
]

cols = [r[1] for r in c.execute("PRAGMA table_info(users)").fetchall()]
if "ford_avatar" not in cols:
    c.execute("ALTER TABLE users ADD COLUMN ford_avatar TEXT DEFAULT ''")

users = c.execute("SELECT username, ford_avatar FROM users").fetchall()
for un, fav in users:
    if not fav:
        idx = int(hashlib.md5(un.encode()).hexdigest(), 16) % len(FORD_RIDES)
        c.execute("UPDATE users SET ford_avatar=? WHERE username=?", (FORD_RIDES[idx], un))
conn.commit()
conn.close()

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
t = open(p).read()

# 1. Helper function to fetch a user's Ford avatar + styled badge
avatar_helper = '''CUR_USER = st.session_state.auth_user
FORD_RIDES = [
    "🔥 ROUSH F-150 Supercharged",
    "🐍 Shelby GT500 Track Pack",
    "🏜️ Bronco Raptor 4WD",
    "💪 F-250 Power Stroke Tremor",
    "🐎 Mustang Dark Horse V8",
    "🏁 Ford GT Heritage Edition",
    "🌲 Maverick Tremor Off-Road",
    "⚡ F-150 Lightning Platinum",
    "🚙 Explorer ST Twin-Turbo"
]
def get_user_avatar(un):
    conn = sqlite3.connect(DB_PATH)
    r = conn.execute("SELECT ford_avatar FROM users WHERE username=?", (un,)).fetchone()
    conn.close()
    if r and r[0]:
        return r[0]
    import hashlib
    return FORD_RIDES[int(hashlib.md5(un.encode()).hexdigest(), 16) % len(FORD_RIDES)]
MY_AVATAR = get_user_avatar(CUR_USER)'''

t = t.replace("CUR_USER = st.session_state.auth_user", avatar_helper, 1)

# 2. Assign random Ford ride when a new user signs up
t = t.replace(
    'conn.execute("INSERT INTO users (username, password_hash, full_name, title, cell_phone, work_phone, email, unit_goal, gemini_api_key, created_at, role) VALUES (?, ?, ?, ?, ?, \'304-562-3315\', ?, 15, \'\', ?, ?)"',
    'import random as _rnd\n                        rand_ride = _rnd.choice(["🔥 ROUSH F-150 Supercharged", "🐍 Shelby GT500 Track Pack", "🏜️ Bronco Raptor 4WD", "💪 F-250 Power Stroke Tremor", "🐎 Mustang Dark Horse V8", "🏁 Ford GT Heritage Edition", "🌲 Maverick Tremor Off-Road", "⚡ F-150 Lightning Platinum", "🚙 Explorer ST Twin-Turbo"])\n                        conn.execute("INSERT INTO users (username, password_hash, full_name, title, cell_phone, work_phone, email, unit_goal, gemini_api_key, created_at, role, ford_avatar) VALUES (?, ?, ?, ?, ?, \'304-562-3315\', ?, 15, \'\', ?, ?, ?)"'
)
t = t.replace(
    '_dt.now().strftime("%Y-%m-%d %H:%M"), assigned_role))',
    '_dt.now().strftime("%Y-%m-%d %H:%M"), assigned_role, rand_ride))'
)

# 3. Display Ford Avatar Badge in Sidebar & Header
t = t.replace(
    'st.markdown("### 🚘 Generations Ford")',
    'st.markdown("### 🚘 Generations Ford")\n    st.info(f"**{rep_name}**\\n\\n{MY_AVATAR}")'
)
t = t.replace(
    '<p>{rep_name} • {rep_title}',
    '<p>{MY_AVATAR} • {rep_name} ({rep_title})'
)

# 4. Allow reps to pick/change their Ford Ride Avatar in Rep Profile
old_prof = 'new_goal = st.number_input("Monthly Car Goal", min_value=1, max_value=50, value=goal)'
new_prof = '''new_goal = st.number_input("Monthly Car Goal", min_value=1, max_value=50, value=goal)
        cur_idx = FORD_RIDES.index(MY_AVATAR) if MY_AVATAR in FORD_RIDES else 0
        new_ride = st.selectbox("My Ford Profile Ride", FORD_RIDES, index=cur_idx)'''
t = t.replace(old_prof, new_prof, 1)

t = t.replace(
    'set_setting("unit_goal", new_goal)',
    'set_setting("unit_goal", new_goal)\n            conn = sqlite3.connect(DB_PATH)\n            conn.execute("UPDATE users SET ford_avatar=? WHERE username=?", (new_ride, CUR_USER))\n            conn.commit()\n            conn.close()'
)

# 5. Show sender's Ford Ride Avatar next to every message in Showroom Chat & Private DMs
old_grp_query = 'grp_msgs = conn.execute("SELECT sender_name, body, sent_at FROM messages WHERE recipient_user=\'ALL\' ORDER BY id DESC LIMIT 30").fetchall()'
new_grp_query = 'grp_msgs = conn.execute("SELECT m.sender_name, m.body, m.sent_at, COALESCE(u.ford_avatar, \'🚘 Ford\') FROM messages m LEFT JOIN users u ON m.sender_user = u.username WHERE m.recipient_user=\'ALL\' ORDER BY m.id DESC LIMIT 30").fetchall()'
t = t.replace(old_grp_query, new_grp_query, 1)
t = t.replace(
    'for s_name, b_txt, s_time in reversed(grp_msgs):\n                    st.markdown(f"**{s_name}** `{s_time}`: {b_txt}")',
    'for s_name, b_txt, s_time, s_av in reversed(grp_msgs):\n                    st.markdown(f"**{s_name}** `[{s_av}]` `{s_time}`: {b_txt}")'
)

old_dm_query = 'dm_msgs = conn.execute("SELECT sender_name, body, sent_at FROM messages WHERE (sender_user=? AND recipient_user=?) OR (sender_user=? AND recipient_user=?) ORDER BY id DESC LIMIT 30", (CUR_USER, target_u, target_u, CUR_USER)).fetchall()'
new_dm_query = 'dm_msgs = conn.execute("SELECT m.sender_name, m.body, m.sent_at, COALESCE(u.ford_avatar, \'🚘 Ford\') FROM messages m LEFT JOIN users u ON m.sender_user = u.username WHERE (m.sender_user=? AND m.recipient_user=?) OR (m.sender_user=? AND m.recipient_user=?) ORDER BY m.id DESC LIMIT 30", (CUR_USER, target_u, target_u, CUR_USER)).fetchall()'
t = t.replace(old_dm_query, new_dm_query, 1)
t = t.replace(
    'for s_name, b_txt, s_time in reversed(dm_msgs):\n                        st.markdown(f"**{s_name}** `{s_time}`: {b_txt}")',
    'for s_name, b_txt, s_time, s_av in reversed(dm_msgs):\n                        st.markdown(f"**{s_name}** `[{s_av}]` `{s_time}`: {b_txt}")'
)

open(p, "w").write(t)
print("✅ FORD VEHICLE PROFILE AVATARS ACTIVE!")
