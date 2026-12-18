import os
from datetime import datetime
from typing import Any, Dict
import pymupdf

MASTER_PDF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates", "dealright_master.pdf")

def _redact_rects(page: pymupdf.Page, rects: list[tuple[float, float, float, float]]) -> None:
    for r in rects:
        page.add_redact_annot(pymupdf.Rect(*r), fill=(1, 1, 1))
    page.apply_redactions()

def _put(page: pymupdf.Page, x: float, y: float, text: str, size: float = 10.0, bold: bool = True) -> None:
    t = str(text or "").strip()
    if t:
        page.insert_text((x, y), t, fontsize=size, fontname=("hebo" if bold else "helv"), color=(0, 0, 0))

def generate_official_deal_jacket_pdf(jk: Dict[str, Any], rep_name: str = "") -> bytes:
    doc = pymupdf.open(MASTER_PDF)
    today = datetime.now().strftime("%m/%d/%Y")
    fn = str(jk.get("name") or "")
    pts = fn.split()
    first_nm = pts[0] if pts else ""
    last_nm = " ".join(pts[1:]) if len(pts) > 1 else ""
    vin = str(jk.get("vin") or "")
    last8 = vin[-8:] if len(vin) >= 8 else vin
    tr_pts = str(jk.get("trade_vehicle") or "").split()
    tr_yr = tr_pts[0] if tr_pts and tr_pts[0].isdigit() else ""
    tr_mk = tr_pts[1] if len(tr_pts) > 1 else ""
    tr_md = " ".join(tr_pts[2:]) if len(tr_pts) > 2 else ""
    rep = str(rep_name or jk.get("owner_user") or "")
    payoff = float(jk.get("trade_payoff") or 0)
    # PAGE 1: Agreement Concerning Trade-In Vehicle Payoff
    p1 = doc[0]
    _redact_rects(p1, [(208, 98, 285, 115), (116, 121, 315, 136), (353, 121, 520, 136), (324, 353, 395, 368), (324, 399, 395, 414), (181, 465, 390, 480), (182, 487, 510, 502), (221, 604, 295, 621)])
    _put(p1, 210, 111, f"${payoff:,.2f}", 10)
    _put(p1, 118, 133, f"{tr_yr}   {tr_mk}   {tr_md or jk.get('trade_vehicle') or ''}", 10)
    _put(p1, 355, 133, str(jk.get("trade_vin") or ""), 10)
    _put(p1, 326, 365, today, 10)
    _put(p1, 326, 411, today, 10)
    _put(p1, 183, 477, fn, 10)
    _put(p1, 184, 499, f"{tr_yr}      {tr_mk}      {tr_md or jk.get('trade_vehicle') or ''}", 10)
    _put(p1, 224, 617, f"${payoff:,.2f}", 10)
    # PAGE 2: Ford Credit Application Statement (Side A)
    p2 = doc[1]
    _redact_rects(p2, [(54, 122, 165, 139), (208, 122, 340, 139), (59, 141, 135, 158), (241, 141, 320, 158), (465, 141, 560, 158), (158, 158, 330, 174), (352, 158, 435, 174), (475, 158, 510, 174), (528, 158, 580, 174), (185, 174, 330, 191), (352, 174, 435, 191), (475, 174, 510, 191), (528, 174, 580, 191), (22, 201, 95, 218), (213, 201, 305, 218), (495, 201, 565, 218), (50, 221, 145, 238), (313, 221, 460, 238), (28, 263, 260, 280), (285, 263, 440, 280), (465, 263, 560, 280), (88, 296, 260, 313), (305, 296, 560, 313), (78, 320, 210, 337), (350, 318, 435, 336), (485, 318, 565, 336), (194, 359, 360, 376), (505, 647, 575, 664), (468, 806, 585, 824)])
    _put(p2, 56, 136, last_nm, 10)
    _put(p2, 210, 136, first_nm, 10)
    _put(p2, 61, 154, str(jk.get("dob") or ""), 10)
    _put(p2, 243, 154, str(jk.get("ssn_masked") or ""), 10)
    _put(p2, 470, 154, str(jk.get("drivers_license") or ""), 9.5)
    _put(p2, 162, 171, str(jk.get("addr1_street") or ""), 9.5)
    _put(p2, 355, 171, str(jk.get("addr1_city") or ""), 9.5)
    _put(p2, 477, 171, str(jk.get("addr1_state") or "WV"), 9.5)
    _put(p2, 530, 171, str(jk.get("addr1_zip") or ""), 9.5)
    _put(p2, 162, 188, str(jk.get("addr1_street") or ""), 9.5)
    _put(p2, 355, 188, str(jk.get("addr1_city") or ""), 9.5)
    _put(p2, 477, 188, str(jk.get("addr1_state") or "WV"), 9.5)
    _put(p2, 530, 188, str(jk.get("addr1_zip") or ""), 9.5)
    _put(p2, 215, 214, str(jk.get("phone") or ""), 9.5)
    _put(p2, 502, 214, f"{jk.get('addr1_yrs') or 0}      {jk.get('addr1_mos') or 0}", 9.5)
    _put(p2, 52, 234, str(jk.get("phone_alt") or jk.get("phone") or ""), 9.5)
    _put(p2, 315, 234, str(jk.get("email") or ""), 9.5)
    _put(p2, 515, 254, f"${float(jk.get('housing_payment') or 0):,.2f}", 9.5)
    _put(p2, 30, 276, str(jk.get("addr2_street") or ""), 9.5)
    _put(p2, 287, 276, str(jk.get("addr2_city") or ""), 9.5)
    _put(p2, 467, 276, f"{jk.get('addr2_state') or ''} {jk.get('addr2_zip') or ''}", 9.5)
    _put(p2, 91, 309, str(jk.get("employer") or ""), 9.5)
    _put(p2, 310, 309, f"{jk.get('emp1_street') or ''} {jk.get('emp1_city') or ''} {jk.get('emp1_state') or ''}", 9.0)
    _put(p2, 80, 333, str(jk.get("emp1_title") or ""), 9.5)
    _put(p2, 215, 333, str(jk.get("emp1_phone") or ""), 9.5)
    _put(p2, 353, 331, f"${float(jk.get('monthly_income') or 0):,.2f}", 9.5)
    _put(p2, 492, 333, f"{jk.get('emp1_yrs') or 0}      {jk.get('emp1_mos') or 0}", 9.5)
    _put(p2, 196, 372, str(jk.get("employer_2") or ""), 9.5)
    _put(p2, 508, 660, today, 9.5)
    _put(p2, 470, 820, str(jk.get("vehicle") or ""), 9.5)
    # PAGE 7: Used Vehicle Inspection Form
    p7 = doc[6]
    _redact_rects(p7, [(86, 83, 250, 100), (332, 83, 430, 100), (102, 105, 280, 123), (338, 105, 530, 123), (82, 127, 280, 159), (340, 127, 540, 145), (210, 160, 440, 191), (53, 195, 175, 212), (190, 195, 310, 212), (328, 195, 480, 212), (200, 218, 310, 235)])
    _put(p7, 88, 96, rep, 10)
    _put(p7, 334, 96, today, 10)
    _put(p7, 104, 118, fn, 10)
    _put(p7, 340, 118, str(jk.get("email") or ""), 10)
    _put(p7, 84, 140, str(jk.get("addr1_street") or ""), 9.5)
    _put(p7, 71, 155, f"{jk.get('addr1_city') or ''}   {jk.get('addr1_state') or ''} {jk.get('addr1_zip') or ''}", 9.5)
    _put(p7, 342, 140, f"{jk.get('phone') or ''}   {jk.get('phone_alt') or ''}", 9.5)
    _put(p7, 216, 183, str(jk.get("trade_vin") or ""), 14)
    _put(p7, 55, 208, tr_yr, 10)
    _put(p7, 192, 208, tr_mk, 10)
    _put(p7, 330, 208, tr_md or str(jk.get("trade_vehicle") or ""), 10)
    _put(p7, 203, 231, str(jk.get("trade_miles") or ""), 10)
    # PAGE 8: Generations Ford Deal Check List
    p8 = doc[7]
    _redact_rects(p8, [(70, 110, 180, 126), (70, 128, 180, 144), (334, 110, 520, 126), (334, 128, 520, 144), (386, 172, 560, 189), (386, 218, 560, 235)])
    _put(p8, 72, 122, str(jk.get("stock_number") or ""), 10)
    _put(p8, 72, 140, str(jk.get("trade_miles") or "15"), 10)
    _put(p8, 336, 122, fn, 10)
    _put(p8, 336, 140, rep, 10)
    _put(p8, 388, 185, str(jk.get("email") or ""), 9.5)
    _put(p8, 388, 231, last8, 10)
    out = doc.tobytes()
    doc.close()
    return out
