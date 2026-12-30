import base64
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import get_db
from ..models import ChatMessage, Document
from ..schemas import (
    ChatCitation,
    ChatEvaluateRequest,
    ChatMessageOut,
    ChatRequest,
    ChatResponseOut,
    ChatSessionOut,
)
from ..services.chat import answer_question
from ..services.clauses import gemini_ready
from .documents import _run_analysis_internal, _risk_schema_for_doc

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _to_message_out(msg: ChatMessage) -> ChatMessageOut:
    raw = []
    try:
        raw = json.loads(msg.citations_json or "[]")
    except json.JSONDecodeError:
        raw = []
    citations = [ChatCitation.model_validate(item) for item in raw]
    return ChatMessageOut(
        id=msg.id,
        document_id=msg.document_id,
        role=msg.role,
        content=msg.content,
        insufficient_evidence=msg.insufficient_evidence,
        citations=citations,
        engine=msg.engine,
        model=msg.model,
        fallback_reason=msg.fallback_reason,
        created_at=msg.created_at,
    )


@router.post("", response_model=ChatResponseOut, status_code=201)
def send_chat_message(
    payload: ChatRequest, db: Session = Depends(get_db)
) -> ChatResponseOut:
    question = payload.question.strip()
    if not question:
        raise HTTPException(422, "Question cannot be empty.")

    doc_text: str | None = None
    doc_id = payload.document_id or None
    if doc_id:
        doc = db.get(Document, doc_id)
        if not doc:
            raise HTTPException(404, "Document not found.")
        doc_text = doc.text or None

    # Fetch recent turns for conversation continuity.
    hist_stmt = select(ChatMessage).order_by(ChatMessage.created_at.desc()).limit(10)
    if doc_id:
        hist_stmt = hist_stmt.where(ChatMessage.document_id == doc_id)
    else:
        hist_stmt = hist_stmt.where(ChatMessage.document_id.is_(None))
    recent = list(reversed(list(db.scalars(hist_stmt))))
    history_pairs = [(m.role, m.content) for m in recent]

    user_msg = ChatMessage(
        id=uuid.uuid4().hex,
        document_id=doc_id,
        role="user",
        content=question,
    )
    output = answer_question(
        question=question,
        document_text=doc_text,
        history=history_pairs,
        domain=payload.domain,
        language=payload.language,
    )
    assistant_msg = ChatMessage(
        id=uuid.uuid4().hex,
        document_id=doc_id,
        role="assistant",
        content=output.answer,
        insufficient_evidence=output.insufficient_evidence,
        citations_json=json.dumps([c.model_dump() for c in output.citations]),
        engine=output.engine,
        model=output.model,
        fallback_reason=output.fallback_reason,
    )
    db.add(user_msg)
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return ChatResponseOut(
        message_id=assistant_msg.id,
        document_id=assistant_msg.document_id,
        answer=assistant_msg.content,
        insufficient_evidence=assistant_msg.insufficient_evidence,
        citations=output.citations,
        engine=output.engine,
        model=output.model,
        fallback_reason=output.fallback_reason,
        created_at=assistant_msg.created_at,
    )


@router.get("/sessions", response_model=list[ChatSessionOut])
def list_chat_sessions(db: Session = Depends(get_db)) -> list[ChatSessionOut]:
    messages = list(
        db.scalars(select(ChatMessage).order_by(ChatMessage.created_at.desc()))
    )
    if not messages:
        return []

    doc_ids = {m.document_id for m in messages if m.document_id}
    docs_by_id = (
        {
            d.id: d.filename
            for d in db.scalars(select(Document).where(Document.id.in_(doc_ids)))
        }
        if doc_ids
        else {}
    )

    sessions: dict[str, dict] = {}
    for msg in messages:
        key = msg.document_id or "general"
        if key not in sessions:
            preview = " ".join((msg.content or "").split())
            if len(preview) > 110:
                preview = preview[:107].rstrip() + "..."
            title = (
                docs_by_id.get(msg.document_id, "Deleted Document")
                if msg.document_id
                else "General Compliance Chat"
            )
            sessions[key] = {
                "key": key,
                "document_id": msg.document_id,
                "title": title,
                "message_count": 1,
                "last_message": preview,
                "updated_at": msg.created_at,
            }
        else:
            sessions[key]["message_count"] += 1

    ordered = sorted(
        sessions.values(), key=lambda s: s["updated_at"], reverse=True
    )
    return [ChatSessionOut(**s) for s in ordered]


@router.post("/evaluate", response_model=ChatResponseOut, status_code=201)
def evaluate_document_in_chat(
    payload: ChatEvaluateRequest, db: Session = Depends(get_db)
) -> ChatResponseOut:
    doc = db.get(Document, payload.document_id)
    if not doc:
        raise HTTPException(404, "Document not found.")
    if doc.status != "extracted" or not doc.text.strip():
        raise HTTPException(422, "This document has no extracted text yet.")

    analysis = _run_analysis_internal(doc, db)
    risk = _risk_schema_for_doc(doc, db)

    top_risks = [
        f"• [{f.severity.upper()}] {f.title}" for f in risk.findings[:4]
    ]
    has_risks = risk.score > 0 or len(risk.findings) > 0
    lines = [
        f'Evaluation complete for "{doc.filename}"'
        + (f" (extracted via {doc.ocr_engine})" if doc.ocr_used else "")
        + ".",
        f"• Clauses extracted: {analysis.total_clauses} ({analysis.verified_clauses} verified against source text)",
        f"• Risk score: {risk.score}/100 ({risk.band} Risk)",
        f"• Missing essential clauses: {len(risk.missing_clauses)}",
    ]
    if doc.ocr_message:
        lines.append(f"\n⚠ {doc.ocr_message}")
    if top_risks:
        lines.append("\nKey findings:")
        lines.extend(top_risks)
    if has_risks:
        lines.append(
            '\nRisks were detected in this document. Click "Correct Whole Document" below or reply "correct it" if you want me to apply all corrections.'
        )
    else:
        lines.append(
            "\nNo significant risks were flagged. Feel free to ask follow-up questions."
        )

    user_content = (
        f"📎 {doc.filename}\n{payload.prompt.strip()}"
        if payload.prompt and payload.prompt.strip()
        else f"Evaluate attached file: {doc.filename}"
    )
    user_msg = ChatMessage(
        id=uuid.uuid4().hex,
        document_id=doc.id,
        role="user",
        content=user_content,
    )
    assistant_msg = ChatMessage(
        id=uuid.uuid4().hex,
        document_id=doc.id,
        role="assistant",
        content="\n".join(lines),
        insufficient_evidence=False,
        citations_json="[]",
        engine=analysis.engine,
    )
    db.add(user_msg)
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return ChatResponseOut(
        message_id=assistant_msg.id,
        document_id=assistant_msg.document_id,
        answer=assistant_msg.content,
        insufficient_evidence=False,
        citations=[],
        engine=assistant_msg.engine or analysis.engine,
        model=assistant_msg.model,
        fallback_reason=None,
        created_at=assistant_msg.created_at,
    )


@router.get("/history", response_model=list[ChatMessageOut])
def get_chat_history(
    document_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[ChatMessageOut]:
    stmt = select(ChatMessage).order_by(ChatMessage.created_at.asc())
    if document_id:
        stmt = stmt.where(ChatMessage.document_id == document_id)
    else:
        stmt = stmt.where(ChatMessage.document_id.is_(None))
    messages = list(db.scalars(stmt))
    return [_to_message_out(m) for m in messages]


@router.delete("/history", status_code=204)
def clear_chat_history(
    document_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> Response:
    stmt = delete(ChatMessage)
    if document_id:
        stmt = stmt.where(ChatMessage.document_id == document_id)
    else:
        stmt = stmt.where(ChatMessage.document_id.is_(None))
    db.execute(stmt)
    db.commit()
    return Response(status_code=204)


@router.post("/transcribe")
def transcribe_voice(file: UploadFile) -> dict[str, str]:
    """Fallback speech-to-text endpoint using Gemini when browser Speech API is unavailable."""
    data = file.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "Audio recording exceeds 20 MB limit.")
    if not data:
        raise HTTPException(422, "Recorded audio is empty.")
    if not gemini_ready():
        raise HTTPException(
            422,
            "Browser speech recognition is unavailable and GEMINI_API_KEY is not configured in backend/.env for server-side voice transcription. Try Chrome or Edge, or add GEMINI_API_KEY.",
        )

    mime = (file.content_type or "audio/webm").split(";")[0].strip()
    if mime not in ("audio/webm", "audio/ogg", "audio/wav", "audio/mp3", "audio/mp4", "audio/mpeg"):
        mime = "audio/webm"

    try:
        from google import genai

        client = genai.Client(api_key=settings.gemini_api_key)
        interaction = client.interactions.create(
            model=settings.gemini_model,
            store=False,
            input=[
                {
                    "type": "audio",
                    "data": base64.b64encode(data).decode("utf-8"),
                    "mime_type": mime,
                },
                {
                    "type": "text",
                    "text": "Transcribe the spoken words accurately. Output only the transcript.",
                },
            ],
        )
        transcript = (interaction.output_text or "").strip()
        if not transcript:
            raise HTTPException(422, "No speech detected in the recording.")
        return {"text": transcript, "engine": f"gemini:{settings.gemini_model}"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"Voice transcription failed: {exc}")

