import os
import tempfile
import pymupdf
from core.deal_jacket import DealJacketRepository, mask_ssn
from core.pdf_deal_jacket import generate_official_deal_jacket_pdf

def test_upgrid_crm_privacy_unassigned_bucket_and_official_pdf():
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "upgrid_test.db")
        repo = DealJacketRepository(db)
        lid = repo.create_lead_with_jacket(
            name="Alex Mercer", phone="304-555-0101", phone_alt="304-555-0199",
            email="alex@example.com", vehicle="2026 Ford F-150 ROUSH", source="Website Lead",
            score=85, priority="HOT (<5m)", status="new", next_action="Call today",
            owner_user="unassigned", author="Admin", stock_number="GF2601",
        )
        # Sales reps cannot see unassigned leads until transferred
        assert repo.list_leads("landon", include_all=False) == []
        assert repo.get_jacket(lid, viewer_user="landon", allow_all=False) is None
        assert len(repo.list_leads("unassigned", include_all=False)) == 1

        # Transfer to Landon -> now visible only to Landon (and management)
        repo.transfer_lead(lid, "landon", "Bryce (Admin)")
        assert len(repo.list_leads("landon", include_all=False)) == 1
        jk = repo.get_jacket(lid, viewer_user="landon", allow_all=False)
        assert jk["stock_number"] == "GF2601"

        repo.log_call(lid, "Landon", "Primary: 304-555-0101", "Answered", "Confirmed test drive")
        assert repo.get_jacket(lid)["needs_called"] == 0

        masked, _ = mask_ssn("123-45-6789")
        assert masked == "***-**-6789"

        pdf_bytes = generate_official_deal_jacket_pdf(jk, rep_name="Landon")
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        assert len(doc) == 8
        assert "Alex Mercer" in doc[7].get_text()

        repo.delete_customer_forever(lid)
        assert repo.list_leads("landon", include_all=True) == []
