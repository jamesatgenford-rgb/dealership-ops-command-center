app_path = "app.py"
with open(app_path, "r", encoding="utf-8") as f:
    lines = f.read().splitlines()

start_i = next(i for i, l in enumerate(lines) if 'price_line = f"${car[\'price\']:,}"' in l)
end_i = next(i for i in range(start_i, len(lines)) if 'st.text_input(f"Marketplace Title' in lines[i])

new_lines = [
    '        est_mo = int((car["price"] * 0.90) / 68) if car["price"] > 0 else 0',
    '        price_line = f"${car[\'price\']:,} (Est. ~${est_mo:,}/mo w/ approved credit)" if car["price"] > 0 else "DM for Today\'s Special Internet Price!"',
    '        if car["badge"] == "ROUSH":',
    '            hook = f"🚨 RARE ALERT: {car[\'year\']} ROUSH {car[\'model\']} — WV\'S ONLY AUTHORIZED ROUSH DEALER! 🔥"',
    '        elif car["badge"] == "Shelby":',
    '            hook = f"🏁 TRACK-BRED BEAST: {car[\'year\']} {car[\'make\']} {car[\'model\']} Just Hit the Lot! 🔥"',
    '        elif car["condition"] == "New":',
    '            hook = f"✨ FRESH OFF THE TRUCK: Brand-New {car[\'year\']} {car[\'make\']} {car[\'model\']} Ready for WV Roads! 🚘"',
    '        else:',
    '            hook = f"🔥 CLEAN TRADE-IN ALERT: {car[\'year\']} {car[\'make\']} {car[\'model\']} — Priced to Move Fast! ⚡"',
    '        fb_title = f"🔥 {car[\'year\']} {car[\'make\']} {car[\'model\']} | Generations Ford (I-64 Exit 34)"',
    '        fb_desc = f"""{hook}',
    '',
    'Looking for a head-turner ready for work, weekend trips, or daily driving in the Tri-State? Check out this {car[\'year\']} {car[\'make\']} {car[\'model\']} ({car[\'trim\']}) before someone else parks it in their driveway!',
    '',
    '💵 Price: {price_line}',
    '🏷️ Stock #: {car[\'stock\']} | Condition: {car[\'condition\']}',
    '📍 Generations Ford — 201 Orchard Park Rd, Hurricane, WV (I-64 Exit 34)',
    '',
    'Why buy local at Generations Ford?',
    '✔️ Full Multi-Point Safety Inspection & Local WV Service Department',
    '✔️ TOP DOLLAR for your trade — save 6% WV Sales Tax on trade-in value!',
    '✔️ Fast, transparent Out-The-Door numbers & flexible lender options',
    '',
    '👇 Drop a comment or message me directly to lock in a VIP test drive!',
    '📲 Call/Text {rep_name}: {cell_phone}"""',
    '        if st.button(f"✨ AI Spice Up Post #{i+1}", key=f"ai_fb_{i}", use_container_width=True):',
    '            ai_p = f"Rewrite this Facebook Marketplace car listing to be super eye-catching and conversational for WV buyers. Keep exact price, stock #, Hurricane WV I-64 Exit 34, and {rep_name} {cell_phone}:\\n\\n{fb_desc}"',
    '            st.session_state[f"fbd_{i}"] = ask_sales_ai(ai_p, "You are a top automotive social media copywriter in West Virginia.", fb_desc)',
]

out = lines[:start_i] + new_lines + lines[end_i:]
with open(app_path, "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
print(f"FB_POSTS_UPGRADED ({start_i+1}..{end_i})")
