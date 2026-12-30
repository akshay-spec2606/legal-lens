from dataclasses import dataclass
import math
import re

from .clauses import _segment_text
from .legal_sources import LegalSource, OFFICIAL_INDIAN_SOURCES

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")
_STOPWORDS = frozenset(
    {
        "is", "in", "on", "at", "to", "of", "or", "by", "as", "an", "be", "it",
        "no", "if", "so", "up", "do", "we", "my", "me", "us", "he", "am", "go",
        "the", "and", "for", "that", "this", "with", "from", "are", "was", "were",
        "have", "has", "had", "not", "but", "what", "when", "where", "which", "who",
        "why", "how", "can", "could", "should", "would", "will", "shall", "may",
        "might", "about", "into", "over", "under", "does", "did", "any", "all",
        "our", "your", "their", "there", "here", "been", "being", "than", "then",
        "also", "very", "just", "more", "some", "such", "only", "each", "other",
        "she", "him", "her", "his", "its", "they", "them", "you", "one", "two",
        "contract", "agreement", "document", "clause", "clauses", "tell", "explain",
        "please", "give", "show", "india", "indian", "law", "legal",
    }
)


@dataclass(frozen=True)
class RetrievedPassage:
    text: str
    start_offset: int
    end_offset: int
    score: float


@dataclass(frozen=True)
class RetrievedLaw:
    source: LegalSource
    score: float


@dataclass(frozen=True)
class RetrievalResult:
    doc_passages: list[RetrievedPassage]
    law_sources: list[RetrievedLaw]
    is_broad_summary: bool = False

    @property
    def has_evidence(self) -> bool:
        return bool(self.doc_passages or self.law_sources)


def _tokenize(text: str) -> list[str]:
    return [tok for tok in _TOKEN_RE.findall(text.lower()) if tok not in _STOPWORDS]


def _bm25_scores(query_tokens: list[str], docs_tokens: list[list[str]]) -> list[float]:
    if not query_tokens or not docs_tokens:
        return [0.0] * len(docs_tokens)
    n_docs = len(docs_tokens)
    avg_dl = sum(len(d) for d in docs_tokens) / max(n_docs, 1)
    k1, b = 1.2, 0.75

    df: dict[str, int] = {}
    for tok in set(query_tokens):
        df[tok] = sum(1 for d in docs_tokens if tok in d)

    scores: list[float] = []
    for doc_toks in docs_tokens:
        if not doc_toks:
            scores.append(0.0)
            continue
        tf_map: dict[str, int] = {}
        for t in doc_toks:
            tf_map[t] = tf_map.get(t, 0) + 1
        dl = len(doc_toks)
        score = 0.0
        for q_tok in set(query_tokens):
            tf = tf_map.get(q_tok, 0)
            if tf == 0:
                continue
            idf = math.log(1.0 + (n_docs - df[q_tok] + 0.5) / (df[q_tok] + 0.5))
            denom = tf + k1 * (1.0 - b + b * dl / max(avg_dl, 1.0))
            score += idf * (tf * (k1 + 1.0)) / denom
        scores.append(score)
    return scores


_BROAD_SUMMARY_RE = re.compile(
    r"\b(summarize|summary|overview|key points|key terms|main clauses|what is this (?:document|contract)|what does this (?:document|contract) say)\b",
    re.I,
)


def retrieve_context(
    query: str,
    document_text: str | None = None,
    domain: str | None = None,
    top_k_doc: int = 4,
    top_k_law: int = 3,
) -> RetrievalResult:
    """Retrieve relevant contract passages and official legal/compliance sources."""
    q_lower = (query or "").strip().lower()
    q_tokens = _tokenize(query)
    is_summary = bool(_BROAD_SUMMARY_RE.search(q_lower))

    doc_passages: list[RetrievedPassage] = []
    if document_text and document_text.strip():
        segments = _segment_text(document_text)
        if is_summary:
            for start, end, text in segments[:top_k_doc]:
                doc_passages.append(
                    RetrievedPassage(
                        text=text[:700].rstrip(),
                        start_offset=start,
                        end_offset=min(end, start + 700),
                        score=1.0,
                    )
                )
        elif q_tokens:
            seg_tokens = [_tokenize(text) for _, _, text in segments]
            scores = _bm25_scores(q_tokens, seg_tokens)
            ranked = sorted(
                zip(scores, segments), key=lambda pair: pair[0], reverse=True
            )
            for score, (start, end, text) in ranked[:top_k_doc]:
                if score >= 0.45:
                    doc_passages.append(
                        RetrievedPassage(
                            text=text[:700].rstrip(),
                            start_offset=start,
                            end_offset=min(end, start + 700),
                            score=round(score, 3),
                        )
                    )

    law_pool = list(OFFICIAL_INDIAN_SOURCES)
    if domain and domain.lower() != "all":
        filtered = [s for s in law_pool if s.domain.lower() == domain.lower()]
        if filtered:
            law_pool = filtered

    law_sources: list[RetrievedLaw] = []
    if q_tokens or is_summary:
        law_texts = [
            f"{s.act} {s.section} {s.title} {s.domain} {s.jurisdiction} {s.summary} {' '.join(s.keywords)}"
            for s in law_pool
        ]
        law_tokens = [_tokenize(t) for t in law_texts]
        law_scores = _bm25_scores(q_tokens, law_tokens) if q_tokens else [0.0] * len(law_texts)

        for idx, src in enumerate(law_pool):
            bonus = 0.0
            if re.search(rf"\b{re.escape(src.section.lower())}\b", q_lower):
                bonus += 2.5
            for kw in src.keywords:
                if re.search(rf"\b{re.escape(kw)}\b", q_lower):
                    bonus += 1.5
            law_scores[idx] += bonus

        ranked_laws = sorted(
            zip(law_scores, law_pool),
            key=lambda pair: pair[0],
            reverse=True,
        )
        for score, src in ranked_laws[:top_k_law]:
            if score >= 1.35:
                law_sources.append(RetrievedLaw(source=src, score=round(score, 3)))

    return RetrievalResult(
        doc_passages=doc_passages,
        law_sources=law_sources,
        is_broad_summary=is_summary,
    )
