# 1. Upgrade live_inv.py: remove [:45] limit + extract real Dealer.com prices & mileage
inv_path = "live_inv.py"
with open(inv_path, "r", encoding="utf-8") as f:
    inv_code = f.read()

# Remove [:45] cap and boost worker threads so full lot loads quickly
inv_code = inv_code.replace("target_urls = (priority + others)[:45]", "target_urls = (priority + others)")
inv_code = inv_code.replace("max_workers=10", "max_workers=16")

# Add deep price & mileage extraction right after JSON-LD block
price_fallback = '''    # 1b. Deep Dealer.com embedded JSON / HTML price & mileage fallback
    raw_html = r.text
    if not price or price <= 0:
        for pat in [
            r'"finalPrice"\\s*:\\s*"?\\$?([1-9][0-9,]{3,6})"?',
            r'"internetPrice"\\s*:\\s*"?\\$?([1-9][0-9,]{3,6})"?',
            r'"sellingPrice"\\s*:\\s*"?\\$?([1-9][0-9,]{3,6})"?',
            r'"askingPrice"\\s*:\\s*"?\\$?([1-9][0-9,]{3,6})"?',
            r'"msrp"\\s*:\\s*"?\\$?([1-9][0-9,]{3,6})"?',
            r'data-price=["\\\']\\$?([1-9][0-9,]{3,6})["\\\']',
            r'class="[^"]*(?:final-price|internet-price|price-value)[^"]*"[^>]*>\\s*\\$?([1-9][0-9,]{3,6})',
        ]:
            m_p = re.search(pat, raw_html, re.IGNORECASE)
            if m_p:
                val = int(m_p.group(1).replace(",", ""))
                if 3000 <= val <= 350000:
                    price = val
                    break

    m_mi = re.search(r'"odometer"\\s*:\\s*"?([0-9,]{1,7})"?', raw_html, re.IGNORECASE)
    if m_mi:
        miles = int(m_mi.group(1).replace(",", ""))

    # 2. Fallback to OpenGraph / Page Title if needed'''

assert "# 2. Fallback to OpenGraph / Page Title if needed" in inv_code, "Marker not found in live_inv.py"
inv_code = inv_code.replace("# 2. Fallback to OpenGraph / Page Title if needed", price_fallback, 1)

with open(inv_path, "w", encoding="utf-8") as f:
    f.write(inv_code)

# 2. Upgrade app.py Tab 3 (Eye-Catching Facebook / Marketplace Posts + AI Rewrite button)
app_path = "app.py"
with open(app_path, "r", encoding="utf-8") as f:
    app_code = f.read()

old_fb_block = '''        price_line = f"${car['price']:,}" if car["price"] > 0 else "Contact for Special Pricing"
        roush_line = "🔥 WEST VIRGINIA'S ONLY AUTHORIZED ROUSH DEALER!\\n" if car["badge"] == "ROUSH" else ""
        fb_title = f"{car['year']} {car['make']} {car['model']} {car['trim']} - Generations Ford"
        fb_desc = f"""{roush_line}🚘 {car['year']} {car['make']} {car['model']} {car['trim']}
💰 Price: {price_line} | Stock #: {car['stock']}
📍 Generations Ford — 201 Orchard Park Rd, Hurricane, WV (I-64 Exit 34)

✅ Full Inspection & Local WV Service Support
✅ Top Dollar Paid for All Trades (Save 6% WV Sales Tax on Trade Value!)
✅ Fast, Transparent Out-The-Door Numbers & Flexible Financing

📲 Call or Text {rep_name} directly at {cell_phone} to schedule your test drive before it's gone!"""'''

new_fb_block = '''        est_mo = int((car["price"] * 0.90) / 68) if car["price"] > 0 else 0
        price_line = f"${car['price']:,} (Est. ~${est_mo:,}/mo w/ approved credit)" if car["price"] > 0 else "DM for Today's Special Internet Price!"
        if car["badge"] == "ROUSH":
            hook = f"🚨 RARE ALERT: {car['year']} ROUSH {car['model']} — WV'S ONLY AUTHORIZED ROUSH DEALER! 🔥"
        elif car["badge"] == "Shelby":
            hook = f"🏁 TRACK-BRED BEAST: {car['year']} {car['make']} {car['model']} Just Hit the Lot! 🔥"
        elif car["condition"] == "New":
            hook = f"✨ FRESH OFF THE TRUCK: Brand-New {car['year']} {car['make']} {car['model']} Ready for WV Roads! 🚘"
        else:
            hook = f"🔥 CLEAN TRADE-IN ALERT: {car['year']} {car['make']} {car['model']} — Priced to Move Fast! ⚡"
        fb_title = f"🔥 {car['year']} {car['make']} {car['model']} | Generations Ford (I-64 Exit 34)"
        fb_desc = f"""{hook}

Looking for a head-turner that's ready for work, weekend trips, or daily driving in the Tri-State? Come check out this {car['year']} {car['make']} {car['model']} ({car['trim']}) before someone else parks it in their driveway!

💵 Price: {price_line}
🏷️ Stock #: {car['stock']} | Condition: {car['condition']}
📍 Generations Ford — 201 Orchard Park Rd, Hurricane, WV (Right off I-64 Exit 34)

Why buy local at Generations Ford?
✔️ Full Multi-Point Safety Inspection & Local Service Department
✔️ TOP DOLLAR for your trade — plus save 6% WV Sales Tax on your trade-in value!
✔️ Fast, transparent Out-The-Door numbers & flexible lender options for all credit tiers

👇 Drop a comment or message me directly to lock in a VIP test drive!
📲 Call/Text {rep_name}: {cell_phone}"""
        if st.button(f"✨ AI Spice Up Post #{i+1}", key=f"ai_fb_{i}", use_container_width=True):
            ai_prompt = f"Rewrite this Facebook Marketplace vehicle listing to be super eye-catching, conversational, and high-converting for West Virginia buyers. Keep all exact facts, price, stock #, location (Hurricane WV I-64 Exit 34), and contact ({rep_name} {cell_phone}):\\n\\n{fb_desc}"
            st.session_state[f"fbd_{i}"] = ask_sales_ai(ai_prompt, "You are a top automotive social media copywriter in West Virginia.", fb_desc)'''

assert old_fb_block in app_code, "Could not find old_fb_block in app.py"
app_code = app_code.replace(old_fb_block, new_fb_block, 1)

with open(app_path, "w", encoding="utf-8") as f:
    f.write(app_code)

print("UPGRADE_INV_AND_FB_SUCCESS")
