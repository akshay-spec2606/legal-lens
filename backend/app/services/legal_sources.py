from dataclasses import dataclass


@dataclass(frozen=True)
class LegalSource:
    id: str
    act: str
    section: str
    title: str
    domain: str  # contract | corporate | labor | privacy | tax | ip | licensing | healthcare
    jurisdiction: str  # India | EU/GDPR | UAE | US/HIPAA | Global
    url: str
    effective_date: str
    summary: str
    keywords: tuple[str, ...]


# Official statutory & regulatory sources across contract law, corporate, labor,
# GDPR/DPDP privacy, UAE Corporate Tax, IP, business licensing, and HIPAA.
OFFICIAL_INDIAN_SOURCES: tuple[LegalSource, ...] = (
    # --- Indian Contract & Commercial Law ---
    LegalSource(
        id="ica-10",
        act="Indian Contract Act, 1872",
        section="Section 10",
        title="What agreements are contracts",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2187",
        effective_date="1872-09-01",
        summary=(
            "All agreements are contracts if made by the free consent of parties competent "
            "to contract, for a lawful consideration and with a lawful object, and not "
            "expressly declared void."
        ),
        keywords=("valid contract", "formation", "free consent", "lawful consideration", "lawful object", "enforceable", "competent"),
    ),
    LegalSource(
        id="ica-23",
        act="Indian Contract Act, 1872",
        section="Section 23",
        title="Lawful consideration and objects",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2187",
        effective_date="1872-09-01",
        summary=(
            "An agreement whose consideration or object is forbidden by law, fraudulent, "
            "causes injury to person or property, or is opposed to public policy is unlawful and void."
        ),
        keywords=("unlawful", "void", "public policy", "illegal", "fraudulent", "consideration", "enforceability"),
    ),
    LegalSource(
        id="ica-27",
        act="Indian Contract Act, 1872",
        section="Section 27",
        title="Agreement in restraint of trade, void",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2187",
        effective_date="1872-09-01",
        summary=(
            "Every agreement by which anyone is restrained from exercising a lawful profession, "
            "trade, or business is void to that extent, subject to the narrow statutory exception "
            "for sale of goodwill. Post-termination non-compete clauses are generally unenforceable in India."
        ),
        keywords=("non-compete", "noncompete", "restraint of trade", "post-termination", "non-solicitation", "exclusivity", "compete", "restrictive covenant"),
    ),
    LegalSource(
        id="ica-39",
        act="Indian Contract Act, 1872",
        section="Sections 39, 53–55",
        title="Breach, repudiation, and time as essence of contract",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2187",
        effective_date="1872-09-01",
        summary=(
            "Where a party refuses or disables itself from performing its promise wholly, "
            "the promisee may put an end to the contract (Section 39). Sections 53–55 govern "
            "prevention of performance, reciprocal promises, and missed deadlines when time is of the essence."
        ),
        keywords=("termination", "terminate", "notice", "breach", "material breach", "cure period", "repudiation", "cancel", "cancellation", "deadline", "for convenience"),
    ),
    LegalSource(
        id="ica-40",
        act="Indian Contract Act, 1872",
        section="Sections 40–41",
        title="Assignment, personal performance, and subcontracting",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2187",
        effective_date="1872-09-01",
        summary=(
            "If personal performance is required by the nature of the contract, it must be "
            "performed personally; otherwise it may be delegated to a competent person. "
            "Accepting performance from a third party bars later enforcing it against the original promisor."
        ),
        keywords=("assignment", "assign", "subcontract", "subcontracting", "delegate", "transfer of rights", "third party"),
    ),
    LegalSource(
        id="ica-56",
        act="Indian Contract Act, 1872",
        section="Sections 32 & 56",
        title="Force majeure, contingent contracts, and frustration",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2187",
        effective_date="1872-09-01",
        summary=(
            "Contractual force majeure clauses operate under Section 32 (contingent contracts). "
            "Where an unforeseen event renders performance impossible or unlawful with no express "
            "clause, Section 56 (doctrine of frustration) may render the contract void."
        ),
        keywords=("force majeure", "frustration", "impossibility", "act of god", "pandemic", "epidemic", "natural disaster", "beyond control", "excused"),
    ),
    LegalSource(
        id="ica-62",
        act="Indian Contract Act, 1872",
        section="Section 62",
        title="Effect of novation, rescission, and alteration",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2187",
        effective_date="1872-09-01",
        summary=(
            "If parties agree to substitute a new contract, rescind it, or alter it, the "
            "original contract need not be performed. Unilateral amendments without mutual "
            "consent are generally ineffective under Section 62."
        ),
        keywords=("amendment", "modify", "modification", "novation", "alteration", "rescission", "unilateral", "waiver", "in writing"),
    ),
    LegalSource(
        id="ica-73",
        act="Indian Contract Act, 1872",
        section="Section 73",
        title="Compensation for loss or damage caused by breach",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2187",
        effective_date="1872-09-01",
        summary=(
            "The injured party may recover compensation for direct loss naturally arising from "
            "the breach or contemplated when making the contract; compensation is not given "
            "for remote or indirect loss. Liability may be capped contractually."
        ),
        keywords=("liability", "limitation of liability", "cap", "damages", "consequential", "indirect", "loss", "compensation", "breach"),
    ),
    LegalSource(
        id="ica-74",
        act="Indian Contract Act, 1872",
        section="Section 74",
        title="Liquidated damages and stipulations for penalty",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2187",
        effective_date="1872-09-01",
        summary=(
            "When a contract names a sum payable on breach or stipulates a penalty, the injured "
            "party is entitled only to reasonable compensation not exceeding the amount named—"
            "penal clauses are not automatically enforceable in full."
        ),
        keywords=("liquidated damages", "penalty", "penalties", "pre-estimate", "delay damages", "forfeiture", "reasonable compensation", "fine"),
    ),
    LegalSource(
        id="ica-124",
        act="Indian Contract Act, 1872",
        section="Sections 124–125",
        title="Contract of indemnity and rights of indemnity-holder",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2187",
        effective_date="1872-09-01",
        summary=(
            "Section 124 defines indemnity as a promise to save another from loss caused by "
            "the promisor's or another person's conduct. Section 125 covers recoverable damages, "
            "litigation costs, and sums paid under reasonable compromises."
        ),
        keywords=("indemnity", "indemnification", "indemnify", "hold harmless", "third-party claims", "defense costs", "losses"),
    ),
    LegalSource(
        id="arb-1996",
        act="Arbitration and Conciliation Act, 1996",
        section="Sections 7, 11, 20 & 34",
        title="Arbitration agreement, appointment, seat, and setting aside",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/1978",
        effective_date="1996-08-22",
        summary=(
            "An arbitration agreement must be in writing (Section 7). Parties agree on "
            "arbitrator appointment (Section 11) and juridical seat (Section 20), which determines "
            "supervisory court jurisdiction. Awards face narrow challenge grounds under Section 34."
        ),
        keywords=("arbitration", "arbitrator", "dispute resolution", "seat", "venue", "conciliation", "award", "sole arbitrator"),
    ),
    LegalSource(
        id="cpc-20",
        act="Code of Civil Procedure, 1908",
        section="Section 20",
        title="Territorial jurisdiction of civil courts",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2191",
        effective_date="1909-01-01",
        summary=(
            "Suits may be filed where the defendant resides/carries on business or where the "
            "cause of action arises. Exclusive jurisdiction clauses are valid only if the chosen "
            "court already possesses natural jurisdiction."
        ),
        keywords=("governing law", "jurisdiction", "exclusive jurisdiction", "courts", "forum", "choice of law", "indian law"),
    ),
    LegalSource(
        id="stamp-1899",
        act="Indian Stamp Act, 1899",
        section="Sections 3 & 35",
        title="Chargeability and admissibility of unstamped instruments",
        domain="contract",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2331",
        effective_date="1899-07-01",
        summary=(
            "Instruments executed in India must bear applicable stamp duty (varying by state). "
            "Under Section 35, unstamped instruments are generally inadmissible in evidence until "
            "impounded and cured with duty and penalty."
        ),
        keywords=("stamp duty", "stamp", "e-stamp", "unstamped", "admissible", "registration", "execution", "state stamp act"),
    ),
    # --- Corporate Law & Business Licensing ---
    LegalSource(
        id="companies-2013",
        act="Companies Act, 2013",
        section="Sections 7, 179 & 188",
        title="Incorporation, board authority, and related-party transactions",
        domain="corporate",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2114",
        effective_date="2013-08-29",
        summary=(
            "Covers company registration and incorporation (Section 7), board powers and "
            "authorizations to execute contracts (Section 179), and mandatory approval/disclosure "
            "for related-party contracts (Section 188)."
        ),
        keywords=("corporate law", "incorporation", "business registration", "companies act", "board resolution", "related party", "company", "director", "shareholder", "llp"),
    ),
    LegalSource(
        id="msmed-15",
        act="MSMED Act, 2006",
        section="Sections 15–16",
        title="Payment timelines and compound interest for MSME suppliers",
        domain="licensing",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/2013",
        effective_date="2006-10-02",
        summary=(
            "Where a supplier is a registered micro or small enterprise, payment cannot be agreed "
            "beyond 45 days from acceptance (Section 15). Delayed payment attracts compound interest "
            "at three times the RBI bank rate (Section 16)."
        ),
        keywords=("payment", "invoice", "invoicing", "late payment", "interest", "gst", "tds", "msme", "msmed", "45 days", "net 30", "net 60", "fees", "inr", "rupees"),
    ),
    LegalSource(
        id="gst-2017",
        act="CGST Act, 2017",
        section="Sections 22–24 & 31",
        title="GST registration, tax invoicing, and compliance",
        domain="licensing",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/15689",
        effective_date="2017-07-01",
        summary=(
            "Requires mandatory business GST registration above prescribed turnover thresholds "
            "(or for inter-state/e-commerce supplies) and issuance of compliant tax invoices "
            "stating HSN/SAC codes, place of supply, and applicable GST rate."
        ),
        keywords=("gst", "business registration", "business licensing", "tax invoice", "licensing", "registration", "turnover", "compliance", "trade license"),
    ),
    # --- Labor Law ---
    LegalSource(
        id="labor-code-wages",
        act="Payment of Gratuity Act, 1972 & Labour Codes",
        section="Section 4 & Wages Rules",
        title="Employee termination notice, wages, and gratuity obligations",
        domain="labor",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/1587",
        effective_date="1972-09-16",
        summary=(
            "Indian employment agreements must comply with statutory minimum wages, timely wage "
            "payment, working hours, leave entitlements, notice/retrenchment rules, and gratuity "
            "eligibility after 5 years of continuous service (Payment of Gratuity Act, 1972)."
        ),
        keywords=("labor law", "labour law", "employment", "employee", "salary", "wages", "gratuity", "severance", "probation", "notice period", "working hours", "overtime", "hr policy"),
    ),
    LegalSource(
        id="uae-labor-2021",
        act="UAE Federal Decree-Law No. 33 of 2021",
        section="Articles 8, 9, 43 & 51",
        title="Fixed-term employment contracts, notice, and end-of-service gratuity",
        domain="labor",
        jurisdiction="UAE",
        url="https://www.mohre.gov.ae/en/laws-and-regulations.aspx",
        effective_date="2022-02-02",
        summary=(
            "Governs private-sector employment in the UAE: mandates written fixed-term contracts, "
            "caps probation at 6 months, requires 30–90 days' written notice for termination, "
            "and prescribes end-of-service gratuity calculations for expatriate employees."
        ),
        keywords=("uae labor", "uae employment", "mohre", "gratuity", "probation", "fixed-term", "end of service", "notice", "labor law"),
    ),
    # --- Data Privacy: DPDP Act, IT Act, GDPR, HIPAA ---
    LegalSource(
        id="dpdp-2023",
        act="Digital Personal Data Protection Act, 2023",
        section="Sections 4, 6 & 8",
        title="Lawful processing, consent, and data fiduciary obligations",
        domain="privacy",
        jurisdiction="India",
        url="https://www.meity.gov.in/writereaddata/files/Digital%20Personal%20Data%20Protection%20Act%202023.pdf",
        effective_date="2023-08-11",
        summary=(
            "Digital personal data may be processed only for a lawful purpose with valid, free, "
            "specific, informed, and unambiguous consent (Sections 4 & 6). Data Fiduciaries must "
            "maintain reasonable security safeguards, notify breaches, and govern Data Processors "
            "via valid contracts (Section 8)."
        ),
        keywords=("data protection", "privacy", "personal data", "dpdp", "data fiduciary", "data processor", "data breach", "consent", "information security"),
    ),
    LegalSource(
        id="it-2000-10a",
        act="Information Technology Act, 2000",
        section="Sections 10A & 43A",
        title="Electronic contracts and reasonable security practices",
        domain="privacy",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/1999",
        effective_date="2000-10-17",
        summary=(
            "Section 10A confirms contracts formed electronically are valid and enforceable "
            "without wet-ink signatures. Section 43A requires reasonable security practices for "
            "sensitive personal data handled by bodies corporate."
        ),
        keywords=("electronic contract", "e-sign", "digital signature", "it act", "43a", "sensitive personal data", "cybersecurity", "online agreement"),
    ),
    LegalSource(
        id="gdpr-2016",
        act="EU General Data Protection Regulation (GDPR)",
        section="Articles 5, 6, 28, 32 & 33",
        title="Data processing principles, DPA terms, security & 72-hour breach notice",
        domain="privacy",
        jurisdiction="EU/GDPR",
        url="https://eur-lex.europa.eu/eli/reg/2016/679/oj",
        effective_date="2018-05-25",
        summary=(
            "Requires a lawful basis for processing (Art. 6), data minimization/purpose limitation "
            "(Art. 5), mandatory Data Processing Agreements with processors (Art. 28), appropriate "
            "technical/organizational security (Art. 32), and supervisory authority breach notification "
            "within 72 hours (Art. 33)."
        ),
        keywords=("gdpr", "eu privacy", "dpa", "data processing agreement", "72 hours", "controller", "processor", "lawful basis", "data protection", "right to erasure", "sccs"),
    ),
    LegalSource(
        id="hipaa-1996",
        act="HIPAA Privacy & Security Rules (45 CFR Parts 160 & 164)",
        section="§164.504(e) & §164.308",
        title="Protected Health Information (PHI) & Business Associate Agreements",
        domain="healthcare",
        jurisdiction="US/HIPAA",
        url="https://www.hhs.gov/hipaa/for-professionals/privacy/index.html",
        effective_date="2003-04-14",
        summary=(
            "Covered entities and vendors handling Protected Health Information (PHI) must execute "
            "a Business Associate Agreement (BAA) specifying permitted uses, administrative/technical "
            "safeguards, subcontractor flow-down, and breach notification obligations."
        ),
        keywords=("hipaa", "phi", "health data", "healthcare", "baa", "business associate", "medical records", "patient data", "privacy rule"),
    ),
    # --- UAE Corporate Tax & Licensing ---
    LegalSource(
        id="uae-ct-2022",
        act="UAE Federal Decree-Law No. 47 of 2022 (Corporate Tax)",
        section="Articles 3, 18, 21 & 34",
        title="Corporate tax rates, small business relief, free zones & transfer pricing",
        domain="tax",
        jurisdiction="UAE",
        url="https://tax.gov.ae/en/taxes/corporate.tax.aspx",
        effective_date="2023-06-01",
        summary=(
            "Imposes 0% corporate tax on taxable income up to AED 375,000 and 9% above AED 375,000 "
            "(Article 3). Covers Qualifying Free Zone Person 0% conditions on qualifying income "
            "(Article 18), arm's-length transfer pricing for related parties (Article 34), and "
            "mandatory FTA tax registration and annual filing."
        ),
        keywords=("uae corporate tax", "corporate tax", "uae tax", "375,000", "9%", "aed", "free zone", "qfzp", "fta", "transfer pricing", "taxation", "tax"),
    ),
    LegalSource(
        id="uae-mainland-fz",
        act="UAE Federal Decree-Law No. 32 of 2021 (Commercial Companies)",
        section="Articles 8–10 & Free Zone Regime",
        title="Business licensing, mainland vs free zone entities & 100% foreign ownership",
        domain="licensing",
        jurisdiction="UAE",
        url="https://www.moec.gov.ae/en/web/guest/legislations",
        effective_date="2022-01-02",
        summary=(
            "Governs LLCs, branches, and commercial licensing in the UAE. Allows 100% foreign "
            "ownership for most mainland commercial/industrial activities while free zones operate "
            "under dedicated licensing authorities (e.g., DMCC, ADGM, DIFC) with specific trading scopes."
        ),
        keywords=("uae licensing", "business licensing", "trade license", "mainland", "free zone", "llc", "dmcc", "difc", "adgm", "foreign ownership", "business registration"),
    ),
    # --- Intellectual Property ---
    LegalSource(
        id="copyright-19",
        act="Copyright Act, 1957",
        section="Section 19",
        title="Mode of assignment of copyright",
        domain="ip",
        jurisdiction="India",
        url="https://www.indiacode.nic.in/handle/123456789/1367",
        effective_date="1958-01-21",
        summary=(
            "A copyright assignment is valid only in writing signed by the assignor, clearly "
            "identifying the work, rights assigned, duration, and territorial extent (defaulting "
            "to 5 years and India if omitted)."
        ),
        keywords=("intellectual property", "ip", "copyright", "assignment", "work product", "ownership", "patent", "trademark", "license", "source code", "work for hire"),
    ),
)

SUPPORTED_DOMAINS = (
    "all",
    "contract",
    "corporate",
    "labor",
    "privacy",
    "tax",
    "ip",
    "licensing",
    "healthcare",
)


def list_legal_sources(
    query: str | None = None,
    domain: str | None = None,
    jurisdiction: str | None = None,
) -> list[LegalSource]:
    items = list(OFFICIAL_INDIAN_SOURCES)
    if domain and domain.lower() != "all":
        d = domain.strip().lower()
        items = [s for s in items if s.domain.lower() == d]
    if jurisdiction and jurisdiction.lower() != "all":
        j = jurisdiction.strip().lower()
        items = [s for s in items if j in s.jurisdiction.lower()]
    if query and query.strip():
        q = query.strip().lower()
        items = [
            src
            for src in items
            if q in src.act.lower()
            or q in src.section.lower()
            or q in src.title.lower()
            or q in src.summary.lower()
            or q in src.domain.lower()
            or q in src.jurisdiction.lower()
            or any(q in kw for kw in src.keywords)
        ]
    return items
