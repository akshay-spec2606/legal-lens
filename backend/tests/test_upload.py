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

from app.main import MAX_BYTES, app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def pdf(text=""):
    d = fitz.open()
    p = d.new_page()
    if text:
        p.insert_text((72, 72), text)
    return d.tobytes()


def docx():
    d = Document()
    d.add_paragraph("Termination clause")
    d.add_table(rows=1, cols=2).rows[0].cells[0].text = "Fee"
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def send(client, name, data):
    return client.post("/api/documents/upload", files={"file": (name, data)})


def test_health_check(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["jurisdiction"] == "India"
    assert body["analysis_engine"] in ("gemini", "offline-heuristic")


def test_pdf_saved_and_fetched(client):
    r = send(client, "a.pdf", pdf("Payment terms"))
    assert r.status_code == 201
    doc_id = r.json()["id"]
    got = client.get(f"/api/documents/{doc_id}").json()
    assert got["status"] == "extracted" and "Payment terms" in got["text"]
    assert got["page_count"] == 1


def test_list_and_delete_document(client):
    r = send(client, "list_me.pdf", pdf("Governing law is India"))
    assert r.status_code == 201
    doc_id = r.json()["id"]

    listing = client.get("/api/documents")
    assert listing.status_code == 200
    assert any(item["id"] == doc_id for item in listing.json())

    deleted = client.delete(f"/api/documents/{doc_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/documents/{doc_id}").status_code == 404


def test_docx_includes_tables(client):
    text = send(client, "a.docx", docx()).json()["text"]
    assert "Termination clause" in text and "Fee" in text


def test_scanned_pdf_flagged(client):
    res = send(client, "s.pdf", pdf())
    assert res.status_code == 201
    body = res.json()
    assert body["status"] == "needs_ocr"
    assert body["ocr_used"] is False


@pytest.mark.parametrize(
    "name,data",
    [("a.exe", b"hi"), ("a.pdf", b"not a pdf"), ("a.docx", b"not a zip")],
)
def test_bad_files_rejected(client, name, data):
    assert send(client, name, data).status_code == 422


def test_txt_upload_supported(client):
    r = send(client, "contract.txt", b"1. Termination\n30 days written notice.")
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "extracted"
    assert body["source_type"] == "text"
    assert body["content_hash"] is not None


def test_too_large(client):
    assert send(client, "a.pdf", b"x" * (MAX_BYTES + 1)).status_code == 413


def test_missing(client):
    assert client.get("/api/documents/nope").status_code == 404
