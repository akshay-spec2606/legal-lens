from fastapi import APIRouter, Query

from ..schemas import LegalSourceOut
from ..services.legal_sources import list_legal_sources

router = APIRouter(prefix="/api/legal", tags=["legal"])


@router.get("/sources", response_model=list[LegalSourceOut])
def get_legal_sources(
    q: str | None = Query(default=None),
    domain: str | None = Query(default=None),
    jurisdiction: str | None = Query(default=None),
) -> list[LegalSourceOut]:
    sources = list_legal_sources(query=q, domain=domain, jurisdiction=jurisdiction)
    return [
        LegalSourceOut(
            id=s.id,
            act=s.act,
            section=s.section,
            title=s.title,
            domain=s.domain,
            jurisdiction=s.jurisdiction,
            url=s.url,
            effective_date=s.effective_date,
            summary=s.summary,
        )
        for s in sources
    ]
