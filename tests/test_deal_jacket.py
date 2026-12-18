import os
import tempfile
import pymupdf
from core.deal_jacket import DealJacketRepository, mask_ssn
from core.pdf_deal_jacket import generate_official_deal_jacket_pdf

def test_upgrid_crm_privacy_calls_and_official_pdf():
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "upgrid_test.db")
        repo = DealJacketRepository(db)
        lid = repo.create_lead_with_jacket(
            name="Alex Mercer", phone="304-555-0101", phone_alt="304-555-0199",
            email="alex@example.com", vehicle="2026 Ford F-150 ROUSH", source="Walk-In / Lot Up",
            score=85, priority="HOT (<5m)", status="working_deal", next_action="Call today",
            owner_user="rep_a", author="Admin", stock_number="GF2601",
        )
        assert repo.get_jacket(lid, viewer_user="rep_b", allow_all=False) is None
        jk = repo.get_jacket(lid, viewer_user="rep_a", allow_all=False)
        assert jk["stock_number"] == "GF2601"

        repo.log_call(lid, "Rep A", "Primary: 304-555-0101", "Answered", "Confirmed test drive")
        assert repo.get_jacket(lid)["needs_called"] == 0

        masked, _ = mask_ssn("123-45-6789")
        assert masked == "***-**-6789"

        pdf_bytes = generate_official_deal_jacket_pdf(jk, rep_name="Bryce Terry")
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        assert len(doc) == 8
        p8_text = doc[7].get_text()
        assert "Alex Mercer" in p8_text
        assert "GF2601" in p8_text
