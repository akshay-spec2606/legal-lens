from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class ClauseCategory(str, Enum):
    governing_law = "governing_law"
    arbitration = "arbitration"
    termination = "termination"
    indemnity = "indemnity"
    liability = "liability"
    liquidated_damages = "liquidated_damages"
    confidentiality = "confidentiality"
    non_compete = "non_compete"
    ip_rights = "ip_rights"
    payment = "payment"
    force_majeure = "force_majeure"
    data_protection = "data_protection"
    stamp_duty = "stamp_duty"
    assignment = "assignment"
    amendment = "amendment"
    auto_renewal = "auto_renewal"
    other = "other"


class HealthOut(BaseModel):
    status: str
    database: str
    jurisdiction: str
    gemini_configured: bool
    gemini_model: str
    ocr_backends: list[str]
    analysis_engine: str
    chat_engine: str = "offline-rag"


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    status: str
    text: str
    page_count: int | None = None
    ocr_used: bool = False
    ocr_engine: str | None = None
    ocr_message: str | None = None
    content_hash: str | None = None
    source_type: str = "document"
    created_at: datetime


class DocumentSummaryOut(BaseModel):
    id: str
    filename: str
    status: str
    page_count: int | None = None
    ocr_used: bool = False
    char_count: int = 0
    has_analysis: bool = False
    clause_count: int = 0
    verified_count: int = 0
    content_hash: str | None = None
    source_type: str = "document"
    created_at: datetime


class PasteDocumentRequest(BaseModel):
    filename: str = Field(default="pasted-contract.txt", max_length=200)
    text: str = Field(min_length=1, max_length=500_000)


class ClauseDraft(BaseModel):
    category: ClauseCategory = Field(
        description="Standard Indian contract clause category."
    )
    title: str = Field(max_length=200, description="Short descriptive title of the clause.")
    quote: str = Field(
        min_length=1,
        description="Exact verbatim quote copied directly from the contract text.",
    )
    summary: str = Field(
        default="",
        description="Concise plain-English explanation of what this clause states.",
    )
    indian_law_ref: str | None = Field(
        default=None,
        description="Relevant Indian statutory reference if applicable (e.g., Indian Contract Act, 1872 — Section 27).",
    )
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)


class AnalysisDraft(BaseModel):
    summary: str = Field(
        default="",
        description="Brief neutral overview of the extracted clauses.",
    )
    clauses: list[ClauseDraft] = Field(default_factory=list)


class ClauseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category: str
    title: str
    quote: str
    summary: str
    indian_law_ref: str | None = None
    verification_status: str
    verified: bool
    start_offset: int | None = None
    end_offset: int | None = None
    confidence: float
    position: int


class AnalysisResultOut(BaseModel):
    id: str
    document_id: str
    jurisdiction: str
    engine: str
    model: str | None = None
    fallback_reason: str | None = None
    summary: str
    total_clauses: int
    verified_clauses: int
    unverified_clauses: int
    created_at: datetime
    clauses: list[ClauseOut]


class LegalSourceOut(BaseModel):
    id: str
    act: str
    section: str
    title: str
    domain: str = "contract"
    jurisdiction: str = "India"
    url: str
    effective_date: str
    summary: str


class ChatCitation(BaseModel):
    kind: str  # document | law
    label: str
    snippet: str
    url: str | None = None
    effective_date: str | None = None
    source_id: str | None = None
    start_offset: int | None = None
    end_offset: int | None = None
    verified: bool = True


class ChatDraft(BaseModel):
    answer: str = Field(description="Clear, concise grounded reply.")
    insufficient_evidence: bool = Field(
        default=False,
        description="True when provided contract passages and statutory sources lack evidence.",
    )
    cited_source_ids: list[str] = Field(
        default_factory=list,
        description="IDs from <official_indian_law> used in the answer.",
    )
    document_quotes: list[str] = Field(
        default_factory=list,
        description="Exact verbatim substrings copied from <contract_passages>.",
    )


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    document_id: str | None = None
    domain: str | None = "all"
    language: str = "en"


class ChatMessageOut(BaseModel):
    id: str
    document_id: str | None = None
    role: str
    content: str
    insufficient_evidence: bool = False
    citations: list[ChatCitation] = Field(default_factory=list)
    engine: str | None = None
    model: str | None = None
    fallback_reason: str | None = None
    created_at: datetime


class ChatResponseOut(BaseModel):
    message_id: str
    document_id: str | None = None
    answer: str
    insufficient_evidence: bool
    citations: list[ChatCitation]
    engine: str
    model: str | None = None
    fallback_reason: str | None = None
    created_at: datetime


class ChatSessionOut(BaseModel):
    key: str
    document_id: str | None = None
    title: str
    message_count: int
    last_message: str
    updated_at: datetime


class ChatEvaluateRequest(BaseModel):
    document_id: str
    prompt: str | None = None


class RiskFindingOut(BaseModel):
    id: str
    severity: str
    weight: int
    category: str
    title: str
    explanation: str
    recommendation: str
    negotiation_redline: str
    law_ref: str | None = None
    clause_quote: str | None = None


class RiskAssessmentOut(BaseModel):
    document_id: str
    filename: str
    jurisdiction: str
    score: int
    raw_score: float
    band: str
    summary: str
    missing_clauses: list[str]
    inconsistencies: list[str]
    compliance_checklist: list[dict[str, str]]
    findings: list[RiskFindingOut]
    content_hash: str | None = None


class VerifyHashOut(BaseModel):
    document_id: str
    stored_hash: str | None
    computed_hash: str
    verified: bool
    algorithm: str = "SHA-256"


class TemplateInfoOut(BaseModel):
    id: str
    title: str
    description: str
    category: str
    fields: list[str]


class GenerateTemplateRequest(BaseModel):
    template_id: str
    party_a: str = Field(min_length=1, max_length=200)
    party_a_role: str = Field(default="", max_length=80)
    party_a_address: str = Field(default="", max_length=300)
    party_a_signatory: str = Field(default="", max_length=150)
    party_b: str = Field(default="Counterparty", max_length=200)
    party_b_role: str = Field(default="", max_length=80)
    party_b_address: str = Field(default="", max_length=300)
    party_b_signatory: str = Field(default="", max_length=150)
    contact_email: str = Field(default="", max_length=150)
    jurisdiction: str = "India"
    city: str = Field(default="Bengaluru", max_length=120)
    effective_date: str | None = None
    term_months: int = Field(default=12, ge=1, le=120)
    notice_period_days: int = Field(default=30, ge=0, le=365)
    cure_period_days: int = Field(default=15, ge=0, le=180)
    auto_renewal: bool = False
    purpose: str = Field(default="evaluating a commercial collaboration", max_length=600)
    currency: str = Field(default="INR", max_length=10)
    contract_value: str = Field(default="", max_length=80)
    payment_terms: str = Field(default="Net 30 days from valid tax invoice", max_length=200)
    late_interest_rate: str = Field(default="", max_length=120)
    profit_share_a: int = Field(default=50, ge=0, le=100)
    profit_share_b: int = Field(default=50, ge=0, le=100)
    nda_type: str = Field(default="mutual", max_length=20)  # mutual | one_way
    confidentiality_years: int = Field(default=3, ge=1, le=20)
    ip_ownership: str = Field(default="client", max_length=20)  # client | provider | joint
    liability_cap: str = Field(default="12 months' fees", max_length=120)
    dispute_mode: str = Field(default="arbitration", max_length=20)  # arbitration | courts
    non_solicitation_months: int = Field(default=0, ge=0, le=60)
    include_data_protection: bool = True
    include_force_majeure: bool = True
    include_stamp_duty: bool = True
    special_terms: str = Field(default="", max_length=2500)
    custom_title: str | None = Field(default=None, max_length=240)
    custom_content: str | None = Field(default=None, max_length=500_000)
    use_gemini: bool = False


class GeneratedDocumentOut(BaseModel):
    template_id: str
    title: str
    content: str
    jurisdiction: str
    engine: str
    content_hash: str


class LegalCaseOut(BaseModel):
    id: str
    title: str
    citation: str
    court: str
    year: int
    jurisdiction: str
    domain: str
    summary: str
    holding: str
    argument_tips: list[str]
    url: str
    score: float = 1.0


class DashboardStatsOut(BaseModel):
    total_documents: int
    analyzed_documents: int
    ocr_documents: int
    total_clauses: int
    verified_clauses: int
    avg_risk_score: int | None
    high_risk_documents: int


class CorrectionChangeOut(BaseModel):
    title: str
    action: str  # rewritten | added | clarified
    reason: str
    before: str | None = None
    after: str


class CorrectionResultOut(BaseModel):
    original_doc_id: str
    original_score: int
    original_band: str
    corrected_document: DocumentOut
    corrected_analysis: AnalysisResultOut
    corrected_risk: RiskAssessmentOut
    changes_made: list[CorrectionChangeOut]
    engine: str
    fallback_reason: str | None = None


