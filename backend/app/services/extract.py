from dataclasses import dataclass, field
import io
import zipfile

import pymupdf as fitz
from docx import Document as Docx

from ..core.config import settings
from .ocr import IMAGE_MIME_TYPES

TEXT_EXTENSIONS = ("txt", "md")
AUDIO_EXTENSIONS = ("mp3", "wav", "m4a", "ogg", "webm")
SUPPORTED_EXTENSIONS = ("pdf", "docx", *TEXT_EXTENSIONS, *IMAGE_MIME_TYPES.keys(), *AUDIO_EXTENSIONS)


@dataclass(frozen=True)
class ExtractionResult:
    text: str
    ext: str
    page_count: int | None = None
    page_texts: list[str] = field(default_factory=list)
    empty_pages: list[int] = field(default_factory=list)
    source_type: str = "document"  # document | image | text | audio


def extract(name: str, data: bytes) -> ExtractionResult:
    """Return extracted text and metadata, or raise ValueError with a user-facing message."""
    ext = name.lower().rsplit(".", 1)[-1] if "." in name else ""
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            "Upload a PDF, DOCX, TXT, scanned image (PNG, JPG, TIFF, WebP, BMP), or audio file (MP3, WAV, M4A, OGG)."
        )
    try:
        if ext == "pdf":
            text, page_count, page_texts, empty_pages = _pdf(data)
            return ExtractionResult(
                text=text,
                ext=ext,
                page_count=page_count,
                page_texts=page_texts,
                empty_pages=empty_pages,
                source_type="document",
            )
        if ext == "docx":
            return ExtractionResult(text=_docx(data), ext=ext, page_count=None, source_type="document")
        if ext in TEXT_EXTENSIONS:
            text = data.decode("utf-8", errors="replace").strip()
            if not text:
                raise ValueError("The uploaded text file is empty.")
            return ExtractionResult(text=text, ext=ext, page_count=1, source_type="text")
        if ext in AUDIO_EXTENSIONS:
            return ExtractionResult(text="", ext=ext, page_count=None, source_type="audio")
        _validate_image(data, ext)
        return ExtractionResult(
            text="", ext=ext, page_count=1, page_texts=[""], empty_pages=[0], source_type="image"
        )
    except ValueError:
        raise
    except Exception:
        raise ValueError(f"This {ext.upper()} file is damaged or unreadable.")


def _pdf(data: bytes) -> tuple[str, int, list[str], list[int]]:
    if not data.startswith(b"%PDF-"):
        raise ValueError("The file is not a real PDF.")
    with fitz.open(stream=data, filetype="pdf") as doc:
        if doc.needs_pass:
            raise ValueError("Remove the PDF password and upload again.")
        if doc.page_count > settings.max_pages:
            raise ValueError(f"PDFs are limited to {settings.max_pages} pages.")
        page_texts = [page.get_text().strip() for page in doc]
        empty_pages = [i for i, t in enumerate(page_texts) if not t]
        combined = "\n\n".join(t for t in page_texts if t).strip()
        return combined, doc.page_count, page_texts, empty_pages


def _docx(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if sum(i.file_size for i in z.infolist()) > settings.max_unzipped_bytes:
            raise ValueError("The DOCX is too large when unpacked.")
    lines: list[str] = []
    for block in Docx(io.BytesIO(data)).iter_inner_content():
        if hasattr(block, "rows"):
            lines.extend(" | ".join(c.text for c in row.cells) for row in block.rows)
        else:
            lines.append(block.text)
    return "\n".join(lines).strip()


def _validate_image(data: bytes, ext: str) -> None:
    if len(data) < 12:
        raise ValueError(f"The file is not a valid {ext.upper()} image.")
    valid_magic = (
        (ext == "png" and data.startswith(b"\x89PNG\r\n\x1a\n"))
        or (ext in ("jpg", "jpeg") and data.startswith(b"\xff\xd8\xff"))
        or (ext == "webp" and data.startswith(b"RIFF") and data[8:12] == b"WEBP")
        or (ext == "bmp" and data.startswith(b"BM"))
        or (ext in ("tif", "tiff") and (data.startswith(b"II*\x00") or data.startswith(b"MM\x00*")))
    )
    if not valid_magic:
        raise ValueError(f"The file is not a real {ext.upper()} image.")
