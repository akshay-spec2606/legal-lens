"""Smart legal document & policy generator tailored by jurisdiction and custom inputs."""
from dataclasses import dataclass
from datetime import date
import io

from docx import Document as DocxDocument

from ..core.config import settings
from .clauses import gemini_ready


@dataclass(frozen=True)
class TemplateSpec:
    id: str
    title: str
    description: str
    category: str
    fields: tuple[str, ...]


TEMPLATES: tuple[TemplateSpec, ...] = (
    TemplateSpec(
        id="nda",
        title="Non-Disclosure Agreement (NDA)",
        description="Mutual or one-way confidentiality agreement protecting proprietary information and trade secrets.",
        category="Confidentiality",
        fields=("party_a", "party_b", "nda_type", "confidentiality_years", "jurisdiction", "city", "effective_date", "term_months", "purpose"),
    ),
    TemplateSpec(
        id="mou",
        title="Memorandum of Understanding (MOU)",
        description="Structured pre-contract framework outlining collaboration scope, milestones, and binding vs non-binding terms.",
        category="Commercial",
        fields=("party_a", "party_b", "jurisdiction", "city", "effective_date", "term_months", "ip_ownership", "purpose"),
    ),
    TemplateSpec(
        id="partnership",
        title="Partnership Agreement",
        description="Defines capital contributions, profit/loss split, decision-making, exit buyout, and dispute resolution.",
        category="Corporate",
        fields=("party_a", "party_b", "profit_share_a", "profit_share_b", "jurisdiction", "city", "effective_date", "purpose", "payment_terms"),
    ),
    TemplateSpec(
        id="msa",
        title="Master Service Agreement (MSA)",
        description="Balanced B2B services contract with IP ownership, liability cap, SLA/payment, privacy, and termination.",
        category="Commercial",
        fields=("party_a", "party_b", "currency", "contract_value", "ip_ownership", "liability_cap", "jurisdiction", "city", "effective_date", "term_months", "purpose", "payment_terms"),
    ),
    TemplateSpec(
        id="privacy_policy",
        title="Data Privacy & Protection Policy",
        description="Compliance policy aligned with India's DPDP Act 2023, EU GDPR, UAE PDPL, or HIPAA notice requirements.",
        category="Compliance",
        fields=("party_a", "contact_email", "jurisdiction", "effective_date", "purpose"),
    ),
)

_JURISDICTION_CLAUSE = {
    "India": {
        "law": "the laws of India (including the Indian Contract Act, 1872)",
        "dispute_arb": (
            "Any dispute arising out of or in connection with this Agreement shall be referred "
            "to a sole arbitrator under the Arbitration and Conciliation Act, 1996. The seat and "
            "venue of arbitration shall be {city}, India, and proceedings shall be conducted in English."
        ),
        "dispute_courts": (
            "Any dispute arising out of or in connection with this Agreement shall be resolved "
            "exclusively before the competent civil courts at {city}, India."
        ),
        "privacy": (
            "Each Party shall process personal data strictly in accordance with the Digital Personal "
            "Data Protection Act, 2023 (DPDP Act) and the Information Technology Act, 2000, implementing "
            "reasonable security safeguards and notifying any breach without undue delay (and within 72 hours of confirmation where feasible)."
        ),
        "stamp": "Applicable stamp duty under the Indian Stamp Act, 1899 (or relevant State Stamp Act) shall be borne by {party_a} unless otherwise agreed in writing.",
    },
    "UAE": {
        "law": "the federal laws of the United Arab Emirates",
        "dispute_arb": (
            "Any dispute arising out of or in connection with this Agreement shall be referred "
            "to arbitration under the rules of the Dubai International Arbitration Centre (DIAC) "
            "with seat in {city}, UAE, conducted in English."
        ),
        "dispute_courts": (
            "Any dispute arising out of or in connection with this Agreement shall be subject to "
            "the exclusive jurisdiction of the competent courts of {city}, United Arab Emirates."
        ),
        "privacy": (
            "Each Party shall process personal data in compliance with UAE Federal Decree-Law "
            "No. 45 of 2021 (PDPL), applying appropriate technical and organizational security controls."
        ),
        "stamp": "Each Party shall bear its own registration, attestation, and corporate tax compliance obligations (including UAE Federal Decree-Law No. 47 of 2022, where applicable).",
    },
    "EU/GDPR": {
        "law": "the laws of Ireland (European Union)",
        "dispute_arb": (
            "Any unresolved dispute shall be finally settled by mediation followed by institutional "
            "arbitration seated in {city}, conducted in English."
        ),
        "dispute_courts": (
            "Any unresolved dispute shall be subject to the exclusive jurisdiction of the competent courts in {city}."
        ),
        "privacy": (
            "Each Party shall comply with the EU General Data Protection Regulation (GDPR, Regulation "
            "(EU) 2016/679), including Article 28 Data Processing obligations, Article 32 security "
            "safeguards, and supervisory authority breach notification within 72 hours (Article 33)."
        ),
        "stamp": "Each Party shall bear its own statutory taxes and regulatory filing obligations.",
    },
    "US/General": {
        "law": "the laws of the State of Delaware, United States (excluding conflict-of-law rules)",
        "dispute_arb": (
            "Any dispute shall be resolved through good-faith executive escalation followed by "
            "binding arbitration in {city}, conducted under applicable commercial arbitration rules."
        ),
        "dispute_courts": (
            "Any dispute shall be brought exclusively in the state or federal courts located in {city}."
        ),
        "privacy": (
            "Each Party shall safeguard personal and confidential data using industry-standard "
            "security measures and execute a Business Associate Agreement (BAA) if Protected Health "
            "Information subject to HIPAA is processed."
        ),
        "stamp": "Each Party shall bear its own applicable federal, state, and local taxes.",
    },
}


def _format_party_line(name: str, role: str, address: str) -> str:
    parts = [name]
    if address.strip():
        parts.append(f"having its principal office at {address.strip()}")
    if role.strip():
        parts.append(f'("{role.strip()}")')
    return ", ".join(parts)


def _ip_text(ip_ownership: str, pa: str, pb: str) -> str:
    mode = (ip_ownership or "client").lower()
    if mode == "provider":
        return (
            f"Each Party retains sole ownership of its pre-existing Background IP. All Deliverables "
            f"created under this Agreement remain owned by {pb}, who grants {pa} a perpetual, "
            f"royalty-free, non-exclusive license to use the Deliverables for internal business purposes."
        )
    if mode == "joint":
        return (
            "Each Party retains sole ownership of its pre-existing Background IP. Any foreground "
            "Deliverables created jointly under this Agreement shall be jointly owned by both Parties "
            "in equal share, subject to any commercial licensing terms signed in writing."
        )
    return (
        f"Each Party retains sole ownership of its pre-existing Background IP. Upon receipt of full "
        f"payment of applicable fees, custom Deliverables created specifically for {pa} are assigned "
        f"in writing to {pa} (satisfying Copyright Act, 1957 Section 19 where Indian law applies), "
        f"with a non-exclusive license to any embedded Background IP required to use the Deliverables."
    )


def _assemble_sections(sections: list[tuple[str, str]]) -> str:
    return "\n\n".join(f"{idx}. {heading}\n{body}" for idx, (heading, body) in enumerate(sections, start=1))


def generate_document_text(
    *,
    template_id: str,
    party_a: str,
    party_b: str = "Counterparty",
    party_a_role: str = "",
    party_a_address: str = "",
    party_a_signatory: str = "",
    party_b_role: str = "",
    party_b_address: str = "",
    party_b_signatory: str = "",
    contact_email: str = "",
    jurisdiction: str = "India",
    city: str = "Bengaluru",
    effective_date: str | None = None,
    term_months: int = 12,
    notice_period_days: int = 30,
    cure_period_days: int = 15,
    auto_renewal: bool = False,
    purpose: str = "evaluating and executing a commercial business collaboration",
    currency: str = "INR",
    contract_value: str = "",
    payment_terms: str = "Net 30 days from valid GST/tax invoice",
    late_interest_rate: str = "",
    profit_share_a: int = 50,
    profit_share_b: int = 50,
    nda_type: str = "mutual",
    confidentiality_years: int = 3,
    ip_ownership: str = "client",
    liability_cap: str = "12 months' fees",
    dispute_mode: str = "arbitration",
    non_solicitation_months: int = 0,
    include_data_protection: bool = True,
    include_force_majeure: bool = True,
    include_stamp_duty: bool = True,
    special_terms: str = "",
    use_gemini: bool = False,
) -> tuple[str, str, str]:
    """Return (title, document_text, engine)."""
    j_key = jurisdiction if jurisdiction in _JURISDICTION_CLAUSE else "India"
    j_cfg = _JURISDICTION_CLAUSE[j_key]
    eff = effective_date or date.today().isoformat()
    pa = party_a.strip() or "Party A"
    pb = party_b.strip() or "Party B"
    ct = city.strip() or "Bengaluru"
    purp = purpose.strip() or "commercial collaboration"
    pay = payment_terms.strip() or "Net 30 days from valid invoice"
    cap = liability_cap.strip() or "12 months' fees"
    notice_email = contact_email.strip() or "legal@example.com"
    dispute_tpl = j_cfg["dispute_courts"] if dispute_mode == "courts" else j_cfg["dispute_arb"]
    dispute = dispute_tpl.format(city=ct)
    stamp = j_cfg["stamp"].format(party_a=pa)
    privacy = j_cfg["privacy"]

    renewal_sentence = (
        f"This Agreement shall renew for successive {term_months}-month terms only upon written reminder sent 45 days prior and absence of written opt-out notice {notice_period_days} days before expiry."
        if auto_renewal
        else "This Agreement does not automatically renew and may be extended only by mutual written consent."
    )

    fee_parts = []
    if contract_value.strip():
        fee_parts.append(f"Total Contract Value: {currency.upper()} {contract_value.strip()}.")
    fee_parts.append(f"Payment Terms: {pay}.")
    if late_interest_rate.strip():
        fee_parts.append(f"Overdue undisputed invoices may accrue interest at {late_interest_rate.strip()}.")
    if j_key == "India":
        fee_parts.append("Applicable GST/TDS shall be handled per law, and MSMED Act, 2006 timelines apply for eligible micro/small enterprise suppliers.")
    payment_body = " ".join(fee_parts)

    sig_a = f"For {pa}" + (f"\nName/Title: {party_a_signatory.strip()}" if party_a_signatory.strip() else "")
    sig_b = f"For {pb}" + (f"\nName/Title: {party_b_signatory.strip()}" if party_b_signatory.strip() else "")
    signatures = f"IN WITNESS WHEREOF, the Parties have executed this document as of {eff}.\n\n___________________________\n{sig_a}\n\n___________________________\n{sig_b}"

    default_role_a = party_a_role.strip() or (
        "Disclosing Party" if (template_id == "nda" and nda_type == "one_way")
        else "Client" if template_id == "msa"
        else "Partner 1" if template_id == "partnership"
        else "Party A"
    )
    default_role_b = party_b_role.strip() or (
        "Receiving Party" if (template_id == "nda" and nda_type == "one_way")
        else "Service Provider" if template_id == "msa"
        else "Partner 2" if template_id == "partnership"
        else "Party B"
    )

    pa_line = _format_party_line(pa, default_role_a, party_a_address)
    pb_line = _format_party_line(pb, default_role_b, party_b_address)
    sections: list[tuple[str, str]] = []

    if template_id == "nda":
        kind_label = "One-Way" if nda_type == "one_way" else "Mutual"
        title = f"{kind_label} Non-Disclosure Agreement — {pa} & {pb}"
        header = f"{kind_label.upper()} NON-DISCLOSURE AGREEMENT\n\nEffective Date: {eff}\nBetween:\n- {pa_line}\n- {pb_line}"
        sections.append(("Purpose", f"The Parties wish to share Confidential Information solely for {purp} (\"Purpose\")."))
        if nda_type == "one_way":
            sections.append(("Confidentiality & Non-Disclosure", f"{pb} shall hold all non-public business, technical, financial, and legal information disclosed by {pa} in strict confidence, restrict access to personnel bound by written confidentiality obligations, and use such information solely for the Purpose."))
        else:
            sections.append(("Confidentiality & Non-Disclosure", "Each Party shall keep all non-public business, technical, financial, and legal information disclosed by the other Party strictly confidential, restrict access to personnel with a need to know bound by written confidentiality obligations, and use such information solely for the Purpose."))
        sections.append(("Exclusions", "Confidential Information excludes information that is publicly available without breach, lawfully possessed prior to disclosure, independently developed, or lawfully received from a third party without restriction."))
        sections.append(("Term & Survival", f"This Agreement remains effective for {term_months} months from the Effective Date. {renewal_sentence} Confidentiality obligations shall survive termination for {confidentiality_years} year(s)."))
        sections.append(("Return or Destruction", "Upon written request or termination, the receiving party shall promptly return or securely destroy all Confidential Information and certify destruction in writing."))
        sections.append(("Limitation of Liability", f"Neither Party shall be liable for indirect, incidental, or consequential damages arising under this Agreement. Direct liability shall not exceed {cap}."))
        sections.append(("Termination & Notice", f"Either Party may terminate this Agreement for convenience upon {notice_period_days} days' prior written notice, or for material breach not cured within {cure_period_days} business days of written notice. Formal notices shall be sent to {notice_email}."))

    elif template_id == "mou":
        title = f"Memorandum of Understanding — {pa} & {pb}"
        header = f"MEMORANDUM OF UNDERSTANDING (MOU)\n\nEffective Date: {eff}\nBetween:\n- {pa_line}\n- {pb_line}"
        sections.append(("Purpose & Scope of Collaboration", f"This MOU sets out the mutual understanding of the Parties for {purp}."))
        sections.append(("Roles & Responsibilities", "Each Party shall dedicate reasonable commercial efforts, nominate a primary point of contact, and share progress updates regularly."))
        if contract_value.strip() or payment_terms.strip():
            sections.append(("Indicative Financial Terms", payment_body))
        sections.append(("Term & Renewal", f"This MOU remains valid for {term_months} months. {renewal_sentence}"))
        sections.append(("Confidentiality", f"All proprietary business plans, pricing, and technical materials exchanged under this MOU shall remain strictly confidential during the term and for {confidentiality_years} year(s) thereafter."))
        sections.append(("Intellectual Property Rights", _ip_text(ip_ownership, pa, pb)))
        sections.append(("Binding vs. Non-Binding Provisions", "Commercial milestones are indicative pending definitive agreements. Clauses covering Confidentiality, IP, Governing Law, and Dispute Resolution are legally binding."))
        sections.append(("Termination & Notice", f"Either Party may terminate this MOU upon {notice_period_days} days' prior written notice without penalty. Notices may be delivered to {notice_email}."))

    elif template_id == "partnership":
        title = f"Partnership Agreement — {pa} & {pb}"
        header = f"PARTNERSHIP AGREEMENT\n\nEffective Date: {eff}\nBetween:\n- {pa_line}\n- {pb_line}"
        sections.append(("Business Purpose", f"The Partners establish a partnership for {purp} (\"Business\")."))
        sections.append(("Capital Contributions & Accounts", f"Each Partner shall contribute agreed capital ({currency.upper()} {contract_value.strip() if contract_value.strip() else 'as recorded in Schedule A'}) and maintain transparent books of account audited annually."))
        sections.append(("Profit, Loss Sharing & Payment Terms", f"Net profits and losses shall be shared {profit_share_a}% ({pa}) and {profit_share_b}% ({pb}) unless modified by signed addendum. {payment_body}"))
        sections.append(("Management & Decision-Making", "Day-to-day operations require mutual consultation. Major commitments, borrowings, related-party contracts, or asset sales require unanimous written consent of both Partners."))
        sections.append(("Intellectual Property Rights", _ip_text(ip_ownership, pa, pb)))
        sections.append(("Confidentiality", f"Partners shall protect Partnership trade secrets and client records strictly during the partnership and for {confidentiality_years} year(s) after exit."))
        sections.append(("Termination, Exit & Buyout", f"Any Partner may withdraw upon {notice_period_days} days' prior written notice, or for material breach uncured within {cure_period_days} business days. Continuing Partners have a right of first refusal to acquire the exiting Partner's share at fair market value."))
        sections.append(("Indemnification & Limitation of Liability", f"Each Partner shall indemnify the Partnership against losses from fraud, gross negligence, or unauthorized acts. Aggregate liability is capped at {cap} and excludes indirect or consequential damages."))

    elif template_id == "privacy_policy":
        title = f"Data Privacy & Protection Policy — {pa}"
        header = f"DATA PRIVACY & PROTECTION POLICY\n\nOrganization: {pa_line}\nJurisdiction Framework: {j_key}\nEffective Date: {eff}\nPrivacy Contact: {notice_email}"
        sections.append(("Scope & Purpose", f"This Policy governs how {pa} collects, stores, uses, and shares personal data in connection with {purp}."))
        sections.append(("Lawful Basis & Consent", f"{privacy} Consent may be withdrawn at any time by contacting {notice_email}, without affecting prior lawful processing."))
        sections.append(("Data Minimization & Categories Collected", "We collect only data reasonably necessary: identity/contact details, account or transactional records, and technical logs required for service delivery and security."))
        sections.append(("Security Safeguards", "We implement role-based access controls, encryption in transit (TLS) and at rest, audit logging, and regular security reviews."))
        sections.append(("Third-Party Processors & Transfers", "Data processors are bound by written data processing agreements imposing equivalent confidentiality, security, and cross-border safeguard requirements (e.g., SCCs where applicable under GDPR)."))
        sections.append(("Breach Notification", "Confirmed personal data breaches will be investigated promptly and notified to applicable regulators and affected individuals within statutory deadlines (including within 72 hours under GDPR Article 33 where applicable)."))
        sections.append(("Retention & Data Subject Rights", f"Personal data is retained only as long as necessary for stated purposes or legal obligations (up to {confidentiality_years} year(s) post-account closure where legally required). Individuals may request access, correction, portability, or erasure via {notice_email}."))
        sections.append(("Policy Updates", f"Material updates will be published with an updated Effective Date and {notice_period_days} days' advance notice where required by law."))
        signatures = f"Approved by: {pa}" + (f" ({party_a_signatory.strip()})" if party_a_signatory.strip() else "") + f"\nEffective Date: {eff}\nContact: {notice_email}"

    else:  # msa
        title = f"Master Service Agreement — {pa} & {pb}"
        header = f"MASTER SERVICE AGREEMENT (MSA)\n\nEffective Date: {eff}\nBetween:\n- {pa_line}\n- {pb_line}"
        sections.append(("Services & Purpose", f"{pb} shall perform professional services described in mutually signed Statements of Work (SOWs) for {purp}."))
        sections.append(("Payment Terms & Taxes", payment_body))
        sections.append(("Intellectual Property Rights", _ip_text(ip_ownership, pa, pb)))
        sections.append(("Confidentiality & Non-Disclosure", f"Each Party shall protect the other Party's Confidential Information in strict confidence during the Agreement and for {confidentiality_years} year(s) following termination."))
        sections.append(("Indemnification", "Each Party shall indemnify, defend, and hold harmless the other Party from third-party claims arising from IP infringement, bodily injury, gross negligence, or willful misconduct, subject to prompt written notice and reasonable cooperation."))
        sections.append(("Limitation of Liability", f"Except for confidentiality breaches, willful misconduct, or IP infringement, neither Party's aggregate liability shall exceed {cap}, nor shall either Party be liable for indirect or consequential damages."))
        sections.append(("Term & Termination", f"This Agreement continues for {term_months} months. {renewal_sentence} Either Party may terminate for convenience upon {notice_period_days} days' prior written notice, or for material breach not cured within {cure_period_days} business days of written notice. Formal notices shall be sent to {notice_email}."))
        sections.append(("Assignment & Subcontracting", "Neither Party may assign or subcontract material obligations without prior written consent of the other Party, not to be unreasonably withheld."))

    # Optional cross-template clauses toggled by user
    if template_id != "privacy_policy" and include_data_protection:
        sections.append(("Data Protection & Privacy", privacy))

    if template_id != "privacy_policy" and include_force_majeure:
        sections.append((
            "Force Majeure",
            "Neither Party shall be liable for failure or delay caused by events beyond its reasonable control (force majeure), provided it gives written notice within 7 days and uses reasonable mitigation efforts. Either Party may terminate without penalty if delay exceeds 60 days.",
        ))

    if non_solicitation_months > 0 and template_id != "privacy_policy":
        sections.append((
            "Non-Solicitation",
            f"For {non_solicitation_months} month(s) following termination, neither Party shall directly induce or solicit the other Party's key employees assigned to this engagement to leave employment, excluding general public job postings. Nothing herein restricts lawful profession or trade contrary to Section 27 of the Indian Contract Act, 1872.",
        ))

    sections.append(("Governing Law & Jurisdiction", f"This document shall be governed by and construed in accordance with {j_cfg['law']}, and the courts at {ct} shall have exclusive jurisdiction."))
    if template_id != "privacy_policy":
        sections.append(("Dispute Resolution", dispute))
    if template_id != "privacy_policy" and include_stamp_duty:
        sections.append(("Stamp Duty & Registration", stamp))
    if template_id != "privacy_policy":
        sections.append(("Amendment & Entire Agreement", "This document constitutes the entire agreement on its subject matter and may be amended only in writing signed by authorized representatives of both Parties."))

    if special_terms.strip():
        sections.append(("Special Conditions & Additional Terms", special_terms.strip()))

    body = f"{header}\n\n{_assemble_sections(sections)}\n\n{signatures}"

    engine = "template-engine"
    if use_gemini and gemini_ready():
        try:
            from google import genai

            client = genai.Client(api_key=settings.gemini_api_key)
            interaction = client.interactions.create(
                model=settings.gemini_model,
                store=False,
                system_instruction=(
                    "You are a senior legal drafting assistant. Polish and tighten the provided "
                    "contract template for clarity and jurisdiction accuracy without removing "
                    "any party details, figures, liability caps, cure periods, privacy terms, "
                    "governing law, or special conditions. Output only the final agreement text."
                ),
                input=f"Jurisdiction: {j_key}\n\n{body}",
            )
            polished = (interaction.output_text or "").strip()
            if len(polished) > 200:
                body = polished
                engine = f"gemini:{settings.gemini_model}"
        except Exception:
            pass

    return title, body, engine


def text_to_docx_bytes(title: str, content: str) -> bytes:
    doc = DocxDocument()
    doc.add_heading(title, level=1)
    for para in content.split("\n\n"):
        clean = para.strip()
        if clean:
            doc.add_paragraph(clean)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
