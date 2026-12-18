def make_human_post(car, idx, rep_name, cell_phone, ask_ai_fn=None, do_ai=False):
    est_mo = int((car["price"] * 0.90) / 68) if car["price"] > 0 else 0
    p_txt = f"${car['price']:,} (around ${est_mo:,}/mo)" if car["price"] > 0 else "shoot me a message for the price"
    v_name = f"{car['year']} {car['make']} {car['model']} {car['trim']}".strip()
    cond = car["condition"].lower()
    if idx == 0:
        title = f"{car['year']} {car['make']} {car['model']} — super clean in person"
        desc = (
            f"Man, this {v_name} is seriously sharp in person.\n\n"
            f"Just walked past it on the lot here in Hurricane and had to share it. "
            f"Photos really do not do it justice — the stance, the interior, everything about how this thing sits is clean.\n\n"
            f"It is a {cond} {v_name} (Stock #{car['stock']}) sitting at {p_txt}. "
            f"If you have a trade, we can put real numbers on it too without any runaround.\n\n"
            f"Want a quick walkaround video or want to take it down the road? Text or call me at {cell_phone} — {rep_name}"
        )
    else:
        title = f"Just hit the lot: {car['year']} {car['make']} {car['model']}"
        desc = (
            f"Okay, if you have been waiting on a {car['year']} {car['make']} {car['model']}, take a look at this {car['trim']}.\n\n"
            f"Honestly one of my favorite rides on the lot right now in Hurricane. "
            f"Clean {cond} setup (Stock #{car['stock']}), priced at {p_txt}, and it drives every bit as good as it looks.\n\n"
            f"No pressure at all — if you want extra pics, the window sticker, or just have a quick question on it, text me at {cell_phone}. — {rep_name}"
        )
    if do_ai and ask_ai_fn:
        prompt = (
            f"Rewrite this Facebook post so it sounds like a real person texting a friend about an awesome ride — "
            f"zero dealership talk, zero bullet points, no cheesy sales lines. Keep {v_name}, {p_txt}, "
            f"Stock #{car['stock']}, Hurricane WV, and {rep_name} {cell_phone}:\n\n{desc}"
        )
        desc = ask_ai_fn(prompt, "You write natural, laid-back person-to-person car posts with zero dealer jargon.", desc)
    return title, desc
