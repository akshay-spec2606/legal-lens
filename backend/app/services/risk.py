"""Deterministic risk & compliance assessment engine.

By design (per ARCHITECTURE.md), risk scoring is strictly independent of Gemini
so scores are reproducible, auditable, and explainable.
"""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class RiskFinding:
    id: str
    severity: str  # low | medium | high | critical
    weight: int
    category: str
    title: str
    explanation: str
    recommendation: str
    negotiation_redline: str
    law_ref: str | None = None
    clause_quote: str | None = None


@dataclass(frozen=True)
class RiskAssessment:
    score: int  # 0..100, rounded BEFORE banding
    raw_score: float
    band: str  # Low | Moderate | High | Critical
    findings: list[RiskFinding]
    missing_clauses: list[str]
    inconsistencies: list[str]
    compliance_checklist: list[dict[str, str]]
    summary: str


def band_for_score(raw_score: float) -> tuple[int, str]:
    """Round raw score to nearest integer [0..100] BEFORE assigning the risk band."""
    rounded = max(0, min(100, int(round(raw_score))))
    if rounded < 30:
        return rounded, "Low"
    if rounded < 60:
        return rounded, "Moderate"
    if rounded < 80:
        return rounded, "High"
    return rounded, "Critical"


_ESSENTIAL_CATEGORIES: list[tuple[str, str, int, str, str, str]] = [
    (
        "governing_law",
        "Governing Law & Jurisdiction",
        8,
        "No governing law or court jurisdiction clause was detected.",
        "Specify the governing law and courts with natural territorial jurisdiction.",
        '"This Agreement shall be governed by the laws of India, and the courts at Bengaluru shall have exclusive jurisdiction."',
    ),
    (
        "termination",
        "Termination & Notice",
        10,
        "No termination procedure or notice period was detected.",
        "Add termination for convenience (with notice) and termination for uncured material breach.",
        '"Either Party may terminate this Agreement for convenience upon 30 days\' written notice, or for material breach not cured within 15 business days of notice."',
    ),
    (
        "liability",
        "Limitation of Liability",
        12,
        "No liability cap or exclusion of indirect/consequential damages was detected.",
        "Cap aggregate liability (e.g., 12 months' fees paid) and exclude remote/consequential damages.",
        '"Except for confidentiality or IP infringement, neither Party\'s aggregate liability shall exceed fees paid in the preceding 12 months, nor cover indirect or consequential damages."',
    ),
    (
        "confidentiality",
        "Confidentiality / NDA",
        7,
        "No confidentiality or non-disclosure obligations were detected.",
        "Define Confidential Information, permitted uses, exclusions, and post-termination survival.",
        '"Each Party shall keep the other Party\'s Confidential Information strictly confidential and use it solely to perform obligations under this Agreement for 3 years post-termination."',
    ),
    (
        "data_protection",
        "Data Protection & Privacy",
        8,
        "No data protection clause (DPDP Act 2023 / GDPR / HIPAA) was detected.",
        "If personal data is processed, attach a Data Processing Addendum covering security, consent, and breach notice.",
        '"Each Party shall process personal data strictly in compliance with applicable data protection laws (including DPDP Act, 2023 / GDPR) and notify any personal data breach within 72 hours."',
    ),
    (
        "arbitration",
        "Dispute Resolution / Arbitration",
        6,
        "No structured dispute escalation or arbitration clause was detected.",
        "Specify mediation/escalation followed by arbitration with an unambiguous seat and venue.",
        '"Any unresolved dispute shall be referred to a sole arbitrator under the Arbitration and Conciliation Act, 1996, with the seat and venue at Bengaluru, India."',
    ),
    (
        "force_majeure",
        "Force Majeure",
        5,
        "No force majeure clause allocates risk for extraordinary events.",
        "Define qualifying events, prompt notice obligations, mitigation duties, and exit rights after prolonged delay.",
        '"Neither Party shall be liable for delay caused by events beyond reasonable control (force majeure), provided it notifies the other within 7 days and uses reasonable mitigation."',
    ),
]

# Carefully scoped patterns to avoid false positives on normal legal boilerplate
# such as "including, without limitation" or "civil, criminal, or administrative penalties".
_HIGH_RISK_PATTERNS: list[tuple[str, str, int, str, re.Pattern[str], str, str, str, str]] = [
    (
        "unlimited_liability",
        "high",
        16,
        "liability",
        re.compile(
            r"\bunlimited\s+liability\b"
            r"|\bwithout\s+any\s+limit(?:ation)?\s*,?\s*(?:indemnif\w*|liab\w*|damages)\b"
            r"|\bliability\b.{0,45}\bwithout\s+(?:any\s+)?limit(?:ation)?\b"
            r"|\bin\s+no\s+event\s+shall\s+(?:either|any|the\s+\w+)\s+party(?:'s)?\s+liability\s+be\s+limited\b",
            re.I | re.S,
        ),
        "Potential Unlimited Liability",
        "Language creates uncapped liability or uncapped indemnity exposure, posing severe financial risk on breach.",
        "Negotiate a mutual aggregate cap (typically 12 months' fees) with narrowly defined carve-outs.",
        '"Total aggregate liability of either Party under this Agreement shall not exceed the total fees paid or payable during the 12 months preceding the claim."',
    ),
    (
        "unilateral_amendment",
        "high",
        14,
        "amendment",
        re.compile(
            r"\bunilateral(?:ly)?\s+(?:amend|modify|change|revise)\b"
            r"|\breserves\s+the\s+right\s+to\s+(?:modify|amend|change)\s+(?:this\s+agreement|these\s+terms)\s+at\s+any\s+time\b",
            re.I,
        ),
        "Unilateral Amendment Right",
        "One party claims authority to change contract terms unilaterally without mutual written consent (weakens certainty under Section 62, Indian Contract Act).",
        "Require mutual written amendment signed by authorized representatives of both parties.",
        '"No amendment or modification to this Agreement shall be effective unless made in writing and signed by authorized representatives of both Parties."',
    ),
    (
        "post_term_non_compete",
        "high",
        15,
        "non_compete",
        re.compile(
            r"\b(?:shall\s+not|agrees?\s+not\s+to|must\s+not)\s+compete\b"
            r"|\bnon-?compete\b.{0,120}\b(?:year|years|month|months)\b",
            re.I | re.S,
        ),
        "Restrictive Post-Termination Non-Compete",
        "Post-termination non-compete restrictions are generally void and unenforceable under Section 27 of the Indian Contract Act, 1872 (Percept D'Mark v. Zaheer Khan).",
        "Replace broad non-compete wording with enforceable confidentiality, IP protection, and narrowly scoped non-solicitation obligations.",
        '"For 12 months post-termination, the Contractor shall protect all Confidential Information and refrain from misusing proprietary client lists."',
    ),
    (
        "one_sided_indemnity",
        "medium",
        10,
        "indemnity",
        re.compile(
            r"\b(?:solely|exclusively|entirely)\s+(?:vendor|contractor|supplier|employee)\b.{0,80}\bindemnif",
            re.I | re.S,
        ),
        "Broad One-Sided Indemnity",
        "Indemnity appears shifted heavily onto a single party without mirroring third-party or gross-negligence carve-outs.",
        "Make indemnity mutual for IP infringement and third-party bodily injury/gross negligence, subject to prompt notice and defense control.",
        '"Each Party shall indemnify the other against third-party claims arising from its gross negligence, willful misconduct, or IP infringement, subject to prompt written notice."',
    ),
    (
        "auto_renewal_lockin",
        "medium",
        9,
        "auto_renewal",
        re.compile(
            r"\bautomatically\s+renew(?:s|ed)?\b|\bauto-?renew(?:al|s)?\b",
            re.I,
        ),
        "Auto-Renewal Lock-In Term",
        "Agreement renews automatically unless cancelled ahead of a deadline, risking unintended financial commitments.",
        "Require written renewal confirmation or advance reminder notice before auto-renewal takes effect.",
        '"This Agreement renews for successive 12-month periods only upon written reminder sent 45 days prior and absence of written opt-out notice."',
    ),
    (
        "punitive_penalty",
        "medium",
        10,
        "liquidated_damages",
        re.compile(
            r"\b(?:paying\s+a\s+|pay\s+a\s+)?penalty\s+of\b"
            r"|\bmaximum\s+of\s+penalties\b"
            r"|\bforfeit(?:ure)?\s+of\s+(?:all|entire|100%)\b"
            r"|\bpenal(?:ty)?\s+(?:charge|fee)\b",
            re.I,
        ),
        "Potentially Unenforceable Penalty Clause",
        "Under Section 74 of the Indian Contract Act, punitive sums are not automatically enforceable—courts award only reasonable compensation not exceeding the named cap.",
        "Reframe as a genuine pre-estimate of direct loss with a reasonable cap (e.g., 5–10% of contract value).",
        '"Delay damages of 0.5% per completed week, capped at 10% of the delayed deliverable value, agreed as a genuine pre-estimate of loss."',
    ),
    (
        "perpetual_ip_waiver",
        "medium",
        8,
        "ip_rights",
        re.compile(
            r"\birrevocabl[ey]\s+assigns\b.{0,80}\b(?:worldwide|perpetuity|all\s+rights)\b",
            re.I | re.S,
        ),
        "Broad Irrevocable IP Assignment",
        "Unconditional assignment may sweep in pre-existing background tools, templates, or open-source libraries unless carved out.",
        "Explicitly distinguish Background IP (retained by creator with license-back) from paid Deliverable/Foreground IP.",
        '"Pre-existing Background IP remains owned by the Service Provider; custom Deliverables assign upon full payment of fees."',
    ),
    (
        "short_notice_termination",
        "medium",
        7,
        "termination",
        re.compile(
            r"\bterminate\b.{0,60}\b(?:immediately|without\s+notice|0\s+days|24\s+hours|48\s+hours)\b",
            re.I | re.S,
        ),
        "Abrupt Termination Without Cure Period",
        "Immediate termination without notice or cure opportunity leaves little operational or revenue protection.",
        "Provide a 15–30 day written cure period for remediable breaches prior to termination.",
        '"Termination for breach requires written notice specifying the breach and failure to cure within 15 business days."',
    ),
]


def _detect_inconsistencies(text: str, present_cats: set[str]) -> list[str]:
    issues: list[str] = []
    lower = text.lower()

    # Governing law India vs foreign seat mismatch check
    if "laws of india" in lower or "indian law" in lower:
        for foreign in ("london", "singapore", "new york", "dubai", "paris", "zurich"):
            if re.search(rf"seat of arbitration.{{0,40}}\b{foreign}\b", lower):
                issues.append(
                    f"Governing law references India while the arbitration seat specifies {foreign.title()}—verify enforceability and interim-relief strategy."
                )

    # Notice period conflict check
    notice_days = {
        int(m)
        for m in re.findall(
            r"\b(\d{1,3})\s*days['’]?\s*(?:prior\s*)?(?:written\s*)?notice\b", lower
        )
    }
    if len(notice_days) > 1:
        sorted_days = ", ".join(str(d) for d in sorted(notice_days))
        issues.append(
            f"Multiple distinct notice periods found ({sorted_days} days)—confirm each applies to a clearly separated scenario."
        )

    # Missing stamp duty check for India contracts
    if (
        ("india" in lower or "inr" in lower or "rupees" in lower)
        and "stamp_duty" not in present_cats
        and "stamp duty" not in lower
    ):
        issues.append(
            "Contract appears Indian-law or INR-denominated but contains no Stamp Duty allocation clause (Indian Stamp Act, 1899)."
        )

    # Conflicting liability vs indemnity mention
    if "indemnity" in present_cats and "liability" not in present_cats:
        issues.append(
            "Agreement includes an Indemnification clause with no Limitation of Liability cap—creating uncapped indemnity exposure."
        )

    return issues


def assess_risk(
    text: str,
    clauses: list[dict],
    jurisdiction: str = "India",
) -> RiskAssessment:
    """Compute a deterministic, reproducible risk score and compliance report."""
    findings: list[RiskFinding] = []
    present_cats = {c.get("category", "") for c in clauses}
    raw_score = 0.0

    # 1. Clause-text risk pattern checks
    for (
        fid,
        severity,
        weight,
        category,
        pattern,
        title,
        explanation,
        recommendation,
        redline,
    ) in _HIGH_RISK_PATTERNS:
        match = pattern.search(text or "")
        if match:
            snippet = text[max(0, match.start() - 30) : min(len(text), match.end() + 50)].strip()
            snippet = re.sub(r"\s+", " ", snippet)
            raw_score += weight
            law_ref = None
            if fid == "post_term_non_compete":
                law_ref = "Indian Contract Act, 1872 — Section 27"
            elif fid == "punitive_penalty":
                law_ref = "Indian Contract Act, 1872 — Section 74"
            elif fid == "unilateral_amendment":
                law_ref = "Indian Contract Act, 1872 — Section 62"
            elif fid == "unlimited_liability":
                law_ref = "Indian Contract Act, 1872 — Section 73"

            findings.append(
                RiskFinding(
                    id=fid,
                    severity=severity,
                    weight=weight,
                    category=category,
                    title=title,
                    explanation=explanation,
                    recommendation=recommendation,
                    negotiation_redline=redline,
                    law_ref=law_ref,
                    clause_quote=snippet[:280],
                )
            )

    # 2. Missing essential clauses
    missing_clauses: list[str] = []
    for cat, label, weight, explanation, recommendation, redline in _ESSENTIAL_CATEGORIES:
        if cat not in present_cats:
            missing_clauses.append(label)
            raw_score += weight
            findings.append(
                RiskFinding(
                    id=f"missing_{cat}",
                    severity="medium" if weight >= 8 else "low",
                    weight=weight,
                    category=cat,
                    title=f"Missing: {label}",
                    explanation=explanation,
                    recommendation=recommendation,
                    negotiation_redline=redline,
                )
            )

    # 3. Unverified quote penalty (hallucination safety net)
    unverified_count = sum(1 for c in clauses if not c.get("verified", True))
    if unverified_count > 0:
        penalty = min(15, unverified_count * 5)
        raw_score += penalty
        findings.append(
            RiskFinding(
                id="unverified_quotes",
                severity="high",
                weight=penalty,
                category="verification",
                title=f"{unverified_count} Unverified Clause Quote(s)",
                explanation="One or more extracted quotes could not be matched verbatim in the source document.",
                recommendation="Manually inspect flagged clauses directly in the source document before relying on them.",
                negotiation_redline="N/A — verify original signed document text.",
            )
        )

    # 4. Inconsistency detection
    inconsistencies = _detect_inconsistencies(text or "", present_cats)
    if inconsistencies:
        raw_score += min(12, len(inconsistencies) * 4)

    sev_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    findings.sort(key=lambda f: (sev_order.get(f.severity, 9), -f.weight))

    # ROUND BEFORE BANDING (per ARCHITECTURE.md).
    score, band = band_for_score(raw_score)

    checklist = [
        {
            "item": "Governing law & exclusive jurisdiction",
            "status": "pass" if "governing_law" in present_cats else "fail",
        },
        {
            "item": "Termination & notice mechanism",
            "status": "pass" if "termination" in present_cats else "fail",
        },
        {
            "item": "Limitation of liability cap",
            "status": "pass" if "liability" in present_cats else "fail",
        },
        {
            "item": "Data privacy (DPDP Act 2023 / GDPR / HIPAA)",
            "status": "pass" if "data_protection" in present_cats else "warn",
        },
        {
            "item": "No unenforceable Section 27 non-compete",
            "status": "fail" if any(f.id == "post_term_non_compete" for f in findings) else "pass",
        },
        {
            "item": "Stamp duty allocation (India)",
            "status": "pass" if ("stamp_duty" in present_cats or "stamp duty" in (text or "").lower()) else "warn",
        },
    ]

    summary = (
        f"Deterministic risk assessment ({jurisdiction}): {score}/100 ({band} Risk) — "
        f"{len(findings)} finding(s), {len(missing_clauses)} missing essential clause(s), "
        f"{len(inconsistencies)} inconsistency check(s)."
    )

    return RiskAssessment(
        score=score,
        raw_score=round(raw_score, 2),
        band=band,
        findings=findings,
        missing_clauses=missing_clauses,
        inconsistencies=inconsistencies,
        compliance_checklist=checklist,
        summary=summary,
    )
