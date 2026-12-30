import hashlib

from fastapi import APIRouter, HTTPException, Response

from ..schemas import (
    GeneratedDocumentOut,
    GenerateTemplateRequest,
    TemplateInfoOut,
)
from ..services.generator import TEMPLATES, generate_document_text, text_to_docx_bytes

router = APIRouter(prefix="/api/templates", tags=["templates"])


@router.get("", response_model=list[TemplateInfoOut])
def list_templates() -> list[TemplateInfoOut]:
    return [
        TemplateInfoOut(
            id=t.id,
            title=t.title,
            description=t.description,
            category=t.category,
            fields=list(t.fields),
        )
        for t in TEMPLATES
    ]


def _build_kwargs(payload: GenerateTemplateRequest) -> dict:
    return payload.model_dump(exclude={"custom_title", "custom_content"})


@router.post("/generate", response_model=GeneratedDocumentOut)
def generate_template(payload: GenerateTemplateRequest) -> GeneratedDocumentOut:
    valid_ids = {t.id for t in TEMPLATES}
    if payload.template_id not in valid_ids:
        raise HTTPException(404, f"Unknown template '{payload.template_id}'.")

    title, content, engine = generate_document_text(**_build_kwargs(payload))
    content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return GeneratedDocumentOut(
        template_id=payload.template_id,
        title=title,
        content=content,
        jurisdiction=payload.jurisdiction,
        engine=engine,
        content_hash=content_hash,
    )


@router.post("/export-docx")
def export_template_docx(payload: GenerateTemplateRequest) -> Response:
    valid_ids = {t.id for t in TEMPLATES}
    if payload.template_id not in valid_ids:
        raise HTTPException(404, f"Unknown template '{payload.template_id}'.")

    if payload.custom_content and payload.custom_content.strip():
        title = (payload.custom_title or f"{payload.template_id.upper()} Document").strip()
        content = payload.custom_content.strip()
    else:
        title, content, _ = generate_document_text(**_build_kwargs(payload))

    data = text_to_docx_bytes(title, content)
    safe_name = f"{payload.template_id}-{payload.jurisdiction.lower().replace('/', '-')}.docx"
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )
