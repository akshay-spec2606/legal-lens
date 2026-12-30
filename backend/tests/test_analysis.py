import io
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ.setdefault("UPLOAD_DIR", f"{_tmp}/uploads")

import fitz
import pytest
from docx import Document
from fastapi.testclient import TestClient

from app.main import app
from app.schemas import AnalysisDraft, ClauseCategory, ClauseDraft
from app.services.clauses import AnalysisOutput
from app.services.ocr import OcrResult
from app.services.verify import verify_quote


SAMPLE_INDIAN_CONTRACT = """
1. Governing Law & Jurisdiction
This Agreement shall be governed by and construed in accordance with the laws of India,
and the courts at Bengaluru shall have exclusive jurisdiction.

2. Arbitration
Any dispute arising out of this Agreement shall be referred to a sole arbitrator under
the Arbitration and Conciliation Act, 1996. The seat of arbitration shall be Mumbai.

3. Indemnification
The Vendor agrees to indemnify and hold harmless the Client from all losses, claims,
and damages arising from breach of this Agreement.

4. Non-Compete
The Contractor shall not compete with the Client in any competing business for two years
after termination.

5. Liquidated Damages
In case of delay, the Vendor shall pay liquidated damages as a genuine pre-estimate of loss.

6. Termination
Either party may terminate this Agreement upon 30 days' prior written notice for convenience.

7. Data Protection
The Processor shall safeguard all personal data in compliance with the Digital Personal Data
Protection Act, 2023 and the IT Act, 2000.

8. Stamp Duty
Stamp duty payable on this Agreement under the Indian Stamp Act, 1899 shall be borne equally.
""".strip()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def make_docx(text: str) -> bytes:
    d = Document()
    for para in text.split("\n\n"):
        d.add_paragraph(para)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def make_blank_pdf() -> bytes:
    d = fitz.open()
    d.new_page()
    return d.tobytes()


def test_verify_quote_exact():
    source = "This Agreement shall be governed by the laws of India."
    res = verify_quote("governed by the laws of India.", source)
    assert res.status == "exact"
    assert res.verified is True
    assert source[res.start_offset : res.end_offset] == "governed by the laws of India."


def test_verify_quote_normalized_whitespace_and_quotes():
    source = "Either party may terminate upon 30 days\u2019\nprior   written notice."
    quote = "Either party may terminate upon 30 days' prior written notice."
    res = verify_quote(quote, source)
    assert res.status == "normalized"
    assert res.verified is True
    assert res.start_offset == 0
    assert res.end_offset == len(source)


def test_verify_quote_unverified():
    res = verify_quote("Invented clause never in the contract.", "Payment due in 30 days.")
    assert res.status == "unverified"
    assert res.verified is False
    assert res.start_offset is None
    assert res.end_offset is None


def test_analyze_and_fetch_results_and_clauses(client):
    up = client.post(
        "/api/documents/upload",
        files={"file": ("services.docx", make_docx(SAMPLE_INDIAN_CONTRACT))},
    )
    assert up.status_code == 201
    doc_id = up.json()["id"]

    # Before analysis, results/clauses return 404.
    assert client.get(f"/api/documents/{doc_id}/results").status_code == 404
    assert client.get(f"/api/documents/{doc_id}/clauses").status_code == 404

    an = client.post(f"/api/documents/{doc_id}/analyze")
    assert an.status_code == 201
    result = an.json()
    assert result["jurisdiction"] == "India"
    assert result["total_clauses"] >= 6
    assert result["verified_clauses"] == result["total_clauses"]
    assert result["unverified_clauses"] == 0

    categories = {c["category"] for c in result["clauses"]}
    assert "governing_law" in categories
    assert "arbitration" in categories
    assert "non_compete" in categories
    assert "indemnity" in categories
    assert "data_protection" in categories

    fetched = client.get(f"/api/documents/{doc_id}/results")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == result["id"]

    filtered = client.get(f"/api/documents/{doc_id}/clauses?category=non_compete")
    assert filtered.status_code == 200
    nc = filtered.json()
    assert len(nc) == 1
    assert "Section 27" in (nc[0]["indian_law_ref"] or "")


def test_analyze_flags_hallucinated_quote_as_unverified(client, monkeypatch):
    from app.api import documents as documents_api

    up = client.post(
        "/api/documents/upload",
        files={"file": ("short.docx", make_docx("Payment terms: Net 30 days in INR."))},
    )
    doc_id = up.json()["id"]

    def fake_analyze(_text: str) -> AnalysisOutput:
        return AnalysisOutput(
            engine="gemini",
            model="gemini-helium",
            draft=AnalysisDraft(
                summary="Mixed real and fabricated quotes.",
                clauses=[
                    ClauseDraft(
                        category=ClauseCategory.payment,
                        title="Payment Terms",
                        quote="Payment terms: Net 30 days in INR.",
                        summary="Due within 30 days.",
                        confidence=0.95,
                    ),
                    ClauseDraft(
                        category=ClauseCategory.arbitration,
                        title="Fake Arbitration",
                        quote="All disputes go to ICC Paris arbitration.",
                        summary="Fabricated clause.",
                        confidence=0.8,
                    ),
                ],
            ),
        )

    monkeypatch.setattr(documents_api, "analyze_clauses", fake_analyze)

    res = client.post(f"/api/documents/{doc_id}/analyze")
    assert res.status_code == 201
    body = res.json()
    assert body["total_clauses"] == 2
    assert body["verified_clauses"] == 1
    assert body["unverified_clauses"] == 1

    unverified = client.get(f"/api/documents/{doc_id}/clauses?verified=false").json()
    assert len(unverified) == 1
    assert unverified[0]["verification_status"] == "unverified"
    assert unverified[0]["start_offset"] is None


def test_analyze_rejects_needs_ocr_and_retry_ocr_succeeds(client, monkeypatch):
    from app.api import documents as documents_api

    monkeypatch.setattr(
        documents_api,
        "extract_text_with_ocr",
        lambda _bytes, **_kwargs: OcrResult(text="", engine=None, message="OCR unavailable in test."),
    )
    up = client.post(
        "/api/documents/upload",
        files={"file": ("scan.pdf", make_blank_pdf())},
    )
    assert up.status_code == 201
    doc_id = up.json()["id"]
    assert up.json()["status"] == "needs_ocr"

    assert client.post(f"/api/documents/{doc_id}/analyze").status_code == 422

    monkeypatch.setattr(
        documents_api,
        "extract_text_with_ocr",
        lambda _bytes, **_kwargs: OcrResult(
            text="1. Governing Law\nThis Agreement is governed by the laws of India.",
            engine="tesseract",
        ),
    )
    retried = client.post(f"/api/documents/{doc_id}/ocr")
    assert retried.status_code == 200
    assert retried.json()["status"] == "extracted"
    assert retried.json()["ocr_used"] is True
    assert retried.json()["ocr_engine"] == "tesseract"

    analyzed = client.post(f"/api/documents/{doc_id}/analyze")
    assert analyzed.status_code == 201
    assert analyzed.json()["verified_clauses"] >= 1

