from fastapi import APIRouter, HTTPException, Query

from ..schemas import LegalCaseOut
from ..services.cases import get_case_by_id, search_cases

router = APIRouter(prefix="/api/cases", tags=["cases"])


@router.get("/search", response_model=list[LegalCaseOut])
def search_legal_cases(
    q: str | None = Query(default=None),
    domain: str | None = Query(default=None),
    jurisdiction: str | None = Query(default=None),
) -> list[LegalCaseOut]:
    results = search_cases(query=q, domain=domain, jurisdiction=jurisdiction)
    return [
        LegalCaseOut(
            id=c.id,
            title=c.title,
            citation=c.citation,
            court=c.court,
            year=c.year,
            jurisdiction=c.jurisdiction,
            domain=c.domain,
            summary=c.summary,
            holding=c.holding,
            argument_tips=list(c.argument_tips),
            url=c.url,
            score=score,
        )
        for c, score in results
    ]


@router.get("/{case_id}", response_model=LegalCaseOut)
def get_legal_case(case_id: str) -> LegalCaseOut:
    c = get_case_by_id(case_id)
    if not c:
        raise HTTPException(404, "Case not found.")
    return LegalCaseOut(
        id=c.id,
        title=c.title,
        citation=c.citation,
        court=c.court,
        year=c.year,
        jurisdiction=c.jurisdiction,
        domain=c.domain,
        summary=c.summary,
        holding=c.holding,
        argument_tips=list(c.argument_tips),
        url=c.url,
        score=1.0,
    )
