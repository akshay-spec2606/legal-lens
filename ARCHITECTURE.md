# Architecture

React (Vite, :5173) -> /api proxy -> FastAPI (:8000) -> SQLite

    backend/app/core      config, SQLAlchemy database & additive migrations
    backend/app/api       health, documents, chat, legal, templates, cases routes
    backend/app/services  extract, ocr, clauses, verify, rag, chat, risk, reports,
                          generator, cases, legal_sources
    backend/app/models.py, schemas.py

Design principles:
- Risk scoring (`services/risk.py`) is 100% deterministic and independent of Gemini.
- Every LLM call uses `store=False`, XML prompt-injection boundaries, and quote verification.
- Multi-domain corpus covers India (Contract, Corporate, Labor, Stamp, Copyright, MSMED, DPDP),
  EU/GDPR, UAE (Corporate Tax Decree-Law 47/2022, Labor Law 33/2021, Licensing), and US/HIPAA.

# Checklist

Phase 1: setup and upload
- [x] React + Vite dashboard, clean ivory/forest/brass UI (no purple gradients)
- [x] FastAPI layered structure, SQLite, SQLAlchemy, `.env` loader, security headers
- [x] Upload (PDF, DOCX, TXT, images, audio), paste text, list, get, delete, stats, health
- [x] PDF/DOCX/TXT/image extraction, validation, SHA-256 integrity hash

Phase 2: analysis
- [x] Local & cloud OCR for scanned PDFs, mixed PDFs, and images (RapidOCR / Tesseract / Gemini)
- [x] Clause schema; POST analyze; GET results and clauses (with filters)
- [x] Quote verification against source text (exact, normalized, unverified + offsets)

Phase 3: Gemini and legal RAG
- [x] Gemini client (`google-genai`), structured output, prompt-injection defence
- [x] Multi-domain official sources with section, URL, effective date; GET /api/legal/sources
- [x] Multi-domain, multilingual (EN/HI/AR/ES/FR) voice-enabled chat with "insufficient evidence" reply

Phase 4: risk, reports, generator & case law
- [x] Deterministic risk rating rules, weighted score rounded before banding, missing clauses, inconsistencies, negotiation redlines
- [x] GET /api/documents/{id}/report (ReportLab PDF)
- [x] Smart Legal Document Generator (NDA, MOU, Partnership, MSA, Privacy Policy) + DOCX export
- [x] Case law & precedent search with argument tips (GET /api/cases/search)

Phase 5: integration and polish
- [x] Multi-view workspace (Overview, Contracts, Compliance Chat, Doc Generator, Case Law, Legal Sources)
- [ ] Optional user authentication & cloud deployment configuration
