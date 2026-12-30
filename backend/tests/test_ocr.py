import io
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ.setdefault("UPLOAD_DIR", f"{_tmp}/uploads")

import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _render_text_png(text: str) -> bytes:
    """Render clean high-contrast text to a PNG image using PyMuPDF (no text layer)."""
    doc = fitz.open()
    page = doc.new_page(width=612, height=240)
    page.insert_text((36, 60), text, fontsize=16)
    pix = page.get_pixmap(dpi=200)
    return pix.tobytes("png")


def _make_scanned_pdf(text: str) -> bytes:
    """Embed a rasterized PNG into a PDF so it has zero selectable text."""
    png = _render_text_png(text)
    doc = fitz.open()
    page = doc.new_page(width=612, height=240)
    page.insert_image(page.rect, stream=png)
    return doc.tobytes()


def _make_mixed_pdf(native_text: str, scanned_text: str) -> bytes:
    doc = fitz.open()
    p1 = doc.new_page(width=612, height=240)
    p1.insert_text((36, 60), native_text, fontsize=14)
    p2 = doc.new_page(width=612, height=240)
    p2.insert_image(p2.rect, stream=_render_text_png(scanned_text))
    return doc.tobytes()


def test_health_reports_rapidocr_backend(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert "rapidocr" in res.json()["ocr_backends"]


def test_scanned_pdf_ocr_and_clause_analysis(client):
    pdf_bytes = _make_scanned_pdf(
        "1. Governing Law\nThis Agreement is governed by the laws of India."
    )
    up = client.post(
        "/api/documents/upload",
        files={"file": ("scanned_contract.pdf", pdf_bytes)},
    )
    assert up.status_code == 201
    body = up.json()
    assert body["status"] == "extracted"
    assert body["ocr_used"] is True
    assert body["ocr_engine"] == "rapidocr"
    assert "india" in body["text"].lower()

    analyzed = client.post(f"/api/documents/{body['id']}/analyze")
    assert analyzed.status_code == 201
    assert analyzed.json()["verified_clauses"] >= 1


def test_direct_image_upload_ocr(client):
    png_bytes = _render_text_png("Termination requires 30 days written notice.")
    up = client.post(
        "/api/documents/upload",
        files={"file": ("clause.png", png_bytes)},
    )
    assert up.status_code == 201
    body = up.json()
    assert body["status"] == "extracted"
    assert body["ocr_used"] is True
    assert body["ocr_engine"] == "rapidocr"
    assert "termination" in body["text"].lower()


def test_mixed_pdf_merges_native_and_ocr_pages(client):
    pdf_bytes = _make_mixed_pdf(
        "1. Payment Terms: Net 30 days in INR.",
        "2. Arbitration under Indian Arbitration Act 1996.",
    )
    up = client.post(
        "/api/documents/upload",
        files={"file": ("mixed.pdf", pdf_bytes)},
    )
    assert up.status_code == 201
    body = up.json()
    assert body["status"] == "extracted"
    assert body["ocr_used"] is True
    assert body["page_count"] == 2
    assert "Net 30 days" in body["text"]
    assert "arbitration" in body["text"].lower()


def test_fake_image_rejected(client):
    res = client.post(
        "/api/documents/upload",
        files={"file": ("fake.png", b"not actually a png file")},
    )
    assert res.status_code == 422

