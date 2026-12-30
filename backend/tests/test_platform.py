import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ.setdefault("UPLOAD_DIR", f"{_tmp}/uploads")

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.risk import band_for_score


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


RISKY_CONTRACT = """
1. Governing Law
This Agreement shall be governed by the laws of India.

2. Arbitration
Any dispute shall be resolved by arbitration with seat of arbitration in London.

3. Non-Compete
The Contractor shall not compete with the Client for two years after termination.

4. Liability
Vendor bears unlimited liability without limitation for all damages.

5. Amendment
Client reserves the right to unilaterally amend this agreement at any time.

6. Penalty
Late delivery triggers a penalty of INR 100,000 and forfeiture of all fees.

7. Termination
Client may terminate immediately without notice upon 15 days prior written notice or 30 days prior written notice.
""".strip()


def test_risk_rounding_before_banding():
    assert band_for_score(29.4) == (29, "Low")
    assert band_for_score(29.5) == (30, "Moderate")
    assert band_for_score(59.5) == (60, "High")
    assert band_for_score(79.5) == (80, "Critical")
    assert band_for_score(140.0) == (100, "Critical")


def test_paste_risk_report_and_sha256_verify(client):
    pasted = client.post(
        "/api/documents/paste",
        json={"filename": "risky-vendor.txt", "text": RISKY_CONTRACT},
    )
    assert pasted.status_code == 201
    doc_id = pasted.json()["id"]
    assert len(pasted.json()["content_hash"]) == 64

    # Security headers present on API responses
    assert pasted.headers.get("x-content-type-options") == "nosniff"
    assert pasted.headers.get("x-frame-options") == "DENY"

    an = client.post(f"/api/documents/{doc_id}/analyze")
    assert an.status_code == 201

    risk_res = client.get(f"/api/documents/{doc_id}/risk")
    assert risk_res.status_code == 200
    risk = risk_res.json()
    assert risk["score"] >= 60
    assert risk["band"] in ("High", "Critical")
    assert len(risk["inconsistencies"]) >= 2
    assert len(risk["findings"]) >= 4

    # ReportLab PDF generation
    pdf_res = client.get(f"/api/documents/{doc_id}/report")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")

    # SHA-256 tamper verification
    verify = client.post(f"/api/documents/{doc_id}/verify-hash")
    assert verify.status_code == 200
    assert verify.json()["verified"] is True

    # Dashboard stats endpoint
    stats = client.get("/api/documents/stats")
    assert stats.status_code == 200
    assert stats.json()["total_documents"] >= 1


def test_document_generator_and_docx_export(client):
    templates = client.get("/api/templates")
    assert templates.status_code == 200
    ids = {t["id"] for t in templates.json()}
    assert {"nda", "mou", "partnership", "msa", "privacy_policy"}.issubset(ids)

    gen = client.post(
        "/api/templates/generate",
        json={
            "template_id": "msa",
            "party_a": "Alpha LLC",
            "party_b": "Beta Corp",
            "jurisdiction": "UAE",
            "city": "Dubai",
            "term_months": 24,
        },
    )
    assert gen.status_code == 200
    body = gen.json()
    assert "DIAC" in body["content"]
    assert "Alpha LLC" in body["content"]
    assert len(body["content_hash"]) == 64

    docx_res = client.post(
        "/api/templates/export-docx",
        json={
            "template_id": "nda",
            "party_a": "Alpha Pvt Ltd",
            "party_b": "Beta LLP",
            "jurisdiction": "India",
            "city": "Mumbai",
        },
    )
    assert docx_res.status_code == 200
    assert docx_res.content.startswith(b"PK")  # DOCX zip magic bytes


def test_case_law_search_and_arguments(client):
    res = client.get("/api/cases/search?q=non-compete+section+27")
    assert res.status_code == 200
    cases = res.json()
    assert len(cases) >= 1
    assert any("Zaheer Khan" in c["title"] for c in cases)
    assert len(cases[0]["argument_tips"]) >= 1

    gdpr = client.get("/api/cases/search?q=gdpr&jurisdiction=EU")
    assert gdpr.status_code == 200
    assert any("Schrems" in c["title"] for c in gdpr.json())


def test_multidomain_and_multilingual_chat(client):
    uae = client.post(
        "/api/chat",
        json={
            "question": "What are the UAE corporate tax rates and 375,000 AED threshold?",
            "domain": "tax",
            "language": "en",
        },
    )
    assert uae.status_code == 201
    assert uae.json()["insufficient_evidence"] is False
    assert "9%" in uae.json()["answer"]

    gdpr = client.post(
        "/api/chat",
        json={
            "question": "What does GDPR require for 72 hours breach notification and DPA?",
            "domain": "privacy",
            "language": "hi",
        },
    )
    assert gdpr.status_code == 201
    assert gdpr.json()["insufficient_evidence"] is False
    assert "GDPR" in gdpr.json()["answer"]


def test_audio_upload_graceful_fallback_without_gemini_key(client):
    res = client.post(
        "/api/documents/upload",
        files={"file": ("recording.mp3", b"ID3fakemp3bytes")},
    )
    assert res.status_code == 201
    body = res.json()
    assert body["source_type"] == "audio"
    assert body["status"] in ("needs_ocr", "extracted")


def test_full_document_correction_reduces_risk_and_exports_docx(client):
    pasted = client.post(
        "/api/documents/paste",
        json={"filename": "high-risk-msa.txt", "text": RISKY_CONTRACT},
    )
    assert pasted.status_code == 201
    doc_id = pasted.json()["id"]

    corrected = client.post(f"/api/documents/{doc_id}/correct")
    assert corrected.status_code == 201
    body = corrected.json()

    assert body["original_doc_id"] == doc_id
    assert body["original_score"] >= 60
    assert body["corrected_risk"]["score"] < body["original_score"]
    assert body["corrected_risk"]["score"] <= 20
    assert body["corrected_risk"]["band"] == "Low"
    assert len(body["changes_made"]) >= 6

    corrected_text = body["corrected_document"]["text"]
    assert "Bengaluru, India" in corrected_text
    assert "Section 27" in corrected_text
    assert "genuine pre-estimate" in corrected_text
    assert "Data Protection" in corrected_text
    assert "Force Majeure" in corrected_text

    # Corrected document is persisted, analyzed, and exportable as DOCX & PDF.
    corr_id = body["corrected_document"]["id"]
    docx_res = client.get(f"/api/documents/{corr_id}/download-docx")
    assert docx_res.status_code == 200
    assert docx_res.content.startswith(b"PK")

    pdf_res = client.get(f"/api/documents/{corr_id}/report")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")


def test_corrector_preserves_legal_boilerplate_and_fixes_grammar(client):
    contract = (
        "1. Definitions\n"
        "Confidential Information includes, without limitation, source code and pricing.\n"
        "Violation may attract civil, criminal, or administrative penalties.\n\n"
        "2. Indemnity\n"
        "Vendor shall, without any limitation, indemnify the Client.\n\n"
        "3. Delay\n"
        "Vendor is liable for paying a penalty of INR 50,000 on demand."
    )
    up = client.post(
        "/api/documents/paste",
        json={"filename": "corrected-boilerplate.txt", "text": contract},
    )
    doc_id = up.json()["id"]
    res = client.post(f"/api/documents/{doc_id}/correct").json()

    # Never creates double "corrected-corrected-" filenames.
    assert res["corrected_document"]["filename"] == "corrected-boilerplate.txt"
    text = res["corrected_document"]["text"]
    # Boilerplate untouched.
    assert "includes, without limitation," in text
    assert "civil, criminal, or administrative penalties." in text
    # Real risks fixed cleanly with proper grammar.
    assert "paying a liquidated damages" not in text
    assert "paying liquidated damages" in text
    assert "subject to the aggregate liability cap of this Agreement, indemnify" in text
    # Risk score drops all the way to 0 (Low) in a single pass.
    assert res["corrected_risk"]["score"] == 0
    assert res["corrected_risk"]["band"] == "Low"


def test_generator_respects_all_extended_custom_fields(client):
    gen = client.post(
        "/api/templates/generate",
        json={
            "template_id": "partnership",
            "party_a": "Tata Steels",
            "party_a_role": "Managing Partner",
            "party_a_address": "12 MG Road, Mumbai",
            "party_a_signatory": "R. Mehta, Director",
            "party_b": "Adani Ventures",
            "party_b_address": "45 SG Highway, Ahmedabad",
            "party_b_signatory": "A. Shah, Partner",
            "contact_email": "notices@partner.in",
            "jurisdiction": "India",
            "city": "Mumbai",
            "effective_date": "2026-12-30",
            "term_months": 36,
            "notice_period_days": 60,
            "cure_period_days": 20,
            "auto_renewal": True,
            "currency": "INR",
            "contract_value": "2,50,00,000",
            "late_interest_rate": "1.5% per month",
            "profit_share_a": 60,
            "profit_share_b": 40,
            "confidentiality_years": 5,
            "ip_ownership": "joint",
            "liability_cap": "INR 50,00,000",
            "dispute_mode": "courts",
            "non_solicitation_months": 12,
            "include_data_protection": True,
            "include_force_majeure": True,
            "include_stamp_duty": True,
            "special_terms": "Quarterly board reviews shall occur in Mumbai.",
        },
    )
    assert gen.status_code == 200
    text = gen.json()["content"]
    assert "Managing Partner" in text
    assert "12 MG Road, Mumbai" in text
    assert "R. Mehta, Director" in text
    assert "60% (Tata Steels) and 40% (Adani Ventures)" in text
    assert "INR 2,50,00,000" in text
    assert "1.5% per month" in text
    assert "jointly owned by both Parties" in text
    assert "INR 50,00,000" in text
    assert "competent civil courts at Mumbai, India" in text
    assert "Non-Solicitation" in text
    assert "Quarterly board reviews shall occur in Mumbai." in text
