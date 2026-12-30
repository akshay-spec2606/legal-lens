# LegalLens AI — Legal Assistant for Compliance & Contracts

AI-powered legal and compliance platform supporting **contract analysis**, **local OCR**, **multi-domain compliance chat** (India, Corporate, Labor, GDPR/DPDP, UAE Corporate Tax, IP, Licensing, HIPAA), **deterministic risk scoring**, **PDF reports**, **smart document generation**, **voice/multilingual interaction**, and **landmark case law search**.

## Features
- **Contract Analysis & OCR**: Upload PDF, DOCX, TXT/MD, scanned images (`PNG`, `JPG`, `TIFF`, `WebP`, `BMP`), audio files (`MP3`, `WAV`, `M4A`, `OGG`, `WebM`), or paste text directly. Local **RapidOCR** automatically handles scanned PDFs, mixed PDFs, and images with zero API key needed.
- **Quote Verification**: Every extracted clause quote is checked against the source text (`exact`, `normalized`, `unverified`) with character offsets for click-to-highlight review.
- **Deterministic Risk & Compliance Assessment**: LLM-independent weighted scoring (`0–100`, rounded before banding into Low / Moderate / High / Critical), missing essential clauses, legal inconsistencies, compliance checklist, and copyable **negotiation redlines**.
- **PDF Reports & Integrity Verification**: Download executive **ReportLab PDF** compliance reports and verify document integrity with **SHA-256** hashes.
- **Legal Compliance Chatbot**: Multi-domain RAG chatbot with official statutory citations, prompt-injection hardening, `"insufficient evidence"` replies, **multilingual support** (English, Hindi, Arabic with RTL, Spanish, French), and browser **voice input (STT) + read aloud (TTS)**.
- **Smart Legal Document Generator**: Generate NDAs, MOUs, Partnership Agreements, MSAs, and Privacy Policies for **India**, **UAE**, **EU/GDPR**, and **US/General** jurisdictions. Export as `.docx`, copy, or save straight into the workspace.
- **Case Law & Precedent Search**: NLP/BM25 search across landmark Supreme Court of India, CJEU (GDPR), and common-law precedents with dispute-resolution argument suggestions.

## Run Locally

Backend (Python 3.10+):

    cd backend
    uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt
    .venv/bin/uvicorn app.main:app --reload
    .venv/bin/python -m pytest

Frontend (Node 20.19+), in a second terminal:

    cd frontend
    npm ci
    npm run dev

Optional: copy `backend/.env.example` to `backend/.env` and set `GEMINI_API_KEY` to upgrade from offline RAG/rules/templates to live **Gemini (`gemini-helium`)** reasoning, multilingual replies, and audio transcription.

## Deployment (Vercel + Render/Docker)

1. **Frontend on Vercel**:
   - Import this GitHub repo directly—root [vercel.json](vercel.json) automatically builds `frontend/` and serves `frontend/dist` with SPA routing (avoiding `404 NOT_FOUND`).
   - Once the backend is deployed, add the environment variable `VITE_API_BASE` (e.g., `https://legallens-backend.onrender.com`) in Vercel → **Settings → Environment Variables**, then redeploy.
2. **Backend on Render (or any Docker host)**:
   - Connect the same repo as a **Blueprint** using [render.yaml](render.yaml) (or deploy `backend/` via [backend/Dockerfile](backend/Dockerfile)).
   - Optionally set `GEMINI_API_KEY` and restrict `ALLOWED_ORIGINS` to your Vercel domain.

API docs: http://127.0.0.1:8000/docs
