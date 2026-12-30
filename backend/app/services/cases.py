from dataclasses import dataclass
import math
import re


@dataclass(frozen=True)
class LegalCase:
    id: str
    title: str
    citation: str
    court: str
    year: int
    jurisdiction: str
    domain: str
    summary: str
    holding: str
    argument_tips: tuple[str, ...]
    url: str
    keywords: tuple[str, ...]


# Verified landmark precedents relevant to contracts, arbitration, damages,
# privacy, non-compete covenants, force majeure, and stamp duty.
LANDMARK_CASES: tuple[LegalCase, ...] = (
    LegalCase(
        id="percept-zaheer-2006",
        title="Percept D'Mark (India) Pvt. Ltd. v. Zaheer Khan & Anr.",
        citation="(2006) 4 SCC 227",
        court="Supreme Court of India",
        year=2006,
        jurisdiction="India",
        domain="contract",
        summary=(
            "A post-contractual restriction prohibiting a celebrity/employee from engaging with "
            "competing agencies after expiry of the agreement was challenged under Section 27 "
            "of the Indian Contract Act, 1872."
        ),
        holding=(
            "Restrictive covenants operating beyond the term of a contract are void under "
            "Section 27 as an unlawful restraint of trade, unlike reasonable restrictions that "
            "operate strictly during the contract term."
        ),
        argument_tips=(
            "If challenging a post-termination non-compete, cite Section 27 and Percept D'Mark to show the clause is void ab initio once the engagement ends.",
            "If protecting legitimate business interests, reframe post-exit terms around confidentiality, trade secrets, and narrowly tailored non-solicitation rather than blanket competition bans.",
        ),
        url="https://indiankanoon.org/doc/1474691/",
        keywords=("non-compete", "restraint of trade", "section 27", "post-termination", "employment", "exclusivity", "compete", "restrictive covenant"),
    ),
    LegalCase(
        id="superintendence-1980",
        title="Superintendence Company of India (P) Ltd. v. Krishan Murgai",
        citation="(1981) 2 SCC 246 / 1980 (3) SCR 1278",
        court="Supreme Court of India",
        year=1980,
        jurisdiction="India",
        domain="labor",
        summary=(
            "Examined whether a post-service restriction preventing a branch manager from joining "
            "a competing business for two years after leaving service was enforceable."
        ),
        holding=(
            "Section 27 strictly bars post-termination restraints in employment contracts "
            "regardless of reasonableness; common-law 'reasonableness' tests do not apply in India."
        ),
        argument_tips=(
            "Distinguish during-term exclusivity (valid) from post-termination bans (void).",
            "Do not rely on UK/US 'reasonable geographic/time duration' arguments under Indian law.",
        ),
        url="https://indiankanoon.org/doc/1624722/",
        keywords=("non-compete", "employment", "labor", "labour", "section 27", "reasonableness", "former employee"),
    ),
    LegalCase(
        id="kailash-nath-2015",
        title="Kailash Nath Associates v. Delhi Development Authority",
        citation="(2015) 4 SCC 136",
        court="Supreme Court of India",
        year=2015,
        jurisdiction="India",
        domain="contract",
        summary=(
            "Clarified the legal standards for forfeiting earnest money and claiming liquidated "
            "damages under Section 74 of the Indian Contract Act, 1872."
        ),
        holding=(
            "A party claiming liquidated damages must prove legal injury or loss occurred; only "
            "reasonable compensation not exceeding the named sum can be awarded, unless loss is "
            "genuinely impossible to prove and the sum is a pre-estimate."
        ),
        argument_tips=(
            "Challenge excessive penalty or forfeiture clauses by demanding proof of actual loss and demonstrating the stipulated sum is punitive.",
            "When drafting LD clauses, expressly document why the formula represents a genuine pre-estimate of loss.",
        ),
        url="https://indiankanoon.org/doc/169581702/",
        keywords=("liquidated damages", "penalty", "section 74", "forfeiture", "reasonable compensation", "actual loss", "breach"),
    ),
    LegalCase(
        id="fateh-chand-1964",
        title="Fateh Chand v. Balkishan Dass",
        citation="1964 (1) SCR 515",
        court="Supreme Court of India",
        year=1964,
        jurisdiction="India",
        domain="contract",
        summary=(
            "Foundational five-judge Constitution Bench ruling interpreting Section 74 on "
            "forfeiture of deposits and stipulations in terrorem (penalties)."
        ),
        holding=(
            "Section 74 eliminates the English distinction between liquidated damages and "
            "penalties: the court may award only reasonable compensation up to the stipulated cap."
        ),
        argument_tips=(
            "Use Fateh Chand as baseline authority whenever an opposing party seeks automatic full forfeiture on technical default.",
        ),
        url="https://indiankanoon.org/doc/608074/",
        keywords=("section 74", "penalty", "liquidated damages", "deposit", "forfeiture", "compensation"),
    ),
    LegalCase(
        id="energy-watchdog-2017",
        title="Energy Watchdog v. Central Electricity Regulatory Commission",
        citation="(2017) 14 SCC 80",
        court="Supreme Court of India",
        year=2017,
        jurisdiction="India",
        domain="contract",
        summary=(
            "Power purchase agreements faced steep price rises due to foreign regulatory changes; "
            "generators claimed force majeure and frustration."
        ),
        holding=(
            "An unexpected rise in cost or commercial hardship does not trigger Section 56 "
            "frustration; force majeure clauses are construed strictly under Section 32."
        ),
        argument_tips=(
            "Distinguish true impossibility (unlawful/physically impossible performance) from mere economic onerousness.",
            "Draft explicit price-escalation or hardship clauses if commercial volatility should excuse performance.",
        ),
        url="https://indiankanoon.org/doc/124372826/",
        keywords=("force majeure", "frustration", "section 56", "section 32", "hardship", "price rise", "impossibility"),
    ),
    LegalCase(
        id="satyabrata-ghose-1954",
        title="Satyabrata Ghose v. Mugneeram Bangur & Co.",
        citation="1954 SCR 310",
        court="Supreme Court of India",
        year=1954,
        jurisdiction="India",
        domain="contract",
        summary=(
            "Landmark ruling defining the scope of 'impossibility' under Section 56 when "
            "wartime requisition temporarily halted land development."
        ),
        holding=(
            "'Impossible' under Section 56 is not limited to literal physical impossibility—it "
            "applies when an untoward event fundamentally destroys the basis of the contract, "
            "though temporary delays alone do not suffice."
        ),
        argument_tips=(
            "Show whether the disrupting event is permanent/fundamental or merely temporary delay.",
        ),
        url="https://indiankanoon.org/doc/1497515/",
        keywords=("frustration", "section 56", "force majeure", "impossibility", "delay", "contract basis"),
    ),
    LegalCase(
        id="balco-2012",
        title="Bharat Aluminium Co. v. Kaiser Aluminium Technical Services Inc. (BALCO)",
        citation="(2012) 9 SCC 552",
        court="Supreme Court of India",
        year=2012,
        jurisdiction="India",
        domain="contract",
        summary=(
            "Five-judge Constitution Bench decision clarifying the distinction between the juridical "
            "'seat' of arbitration and a mere geographic 'venue'."
        ),
        holding=(
            "The chosen juridical seat anchors the supervisory jurisdiction of courts over the "
            "arbitration; Indian courts cannot set aside awards seated outside India (for post-2012 agreements)."
        ),
        argument_tips=(
            "Always specify both 'seat' and 'venue' unambiguously to avoid costly parallel court proceedings.",
            "Note that selecting a foreign seat may still affect interim relief unless tailored under Section 2(2) proviso.",
        ),
        url="https://indiankanoon.org/doc/173015163/",
        keywords=("arbitration", "seat", "venue", "jurisdiction", "balco", "foreign seat", "dispute resolution", "section 20"),
    ),
    LegalCase(
        id="interplay-stamp-2023",
        title="In Re: Interplay Between Arbitration Agreements & Indian Stamp Act, 1899",
        citation="2023 INSC 1066 (7-Judge Bench)",
        court="Supreme Court of India",
        year=2023,
        jurisdiction="India",
        domain="contract",
        summary=(
            "Seven-judge Constitution Bench resolved the conflict regarding whether an arbitration "
            "clause in an unstamped or insufficiently stamped contract can be referred to arbitration."
        ),
        holding=(
            "Unstamped or insufficiently stamped agreements are inadmissible in evidence (curable "
            "defect), NOT void ab initio; courts should still refer disputes to arbitration under "
            "Sections 8/11 and leave stamping adjudication to the tribunal."
        ),
        argument_tips=(
            "Ensure contracts are properly stamped before execution to avoid Section 35 admissibility delays and penalties.",
            "If facing an unstamped objection in arbitration referral, rely on this 7-judge ruling to keep the referral moving.",
        ),
        url="https://main.sci.gov.in/",
        keywords=("stamp duty", "unstamped", "arbitration", "section 35", "admissibility", "indian stamp act"),
    ),
    LegalCase(
        id="puttaswamy-2017",
        title="Justice K.S. Puttaswamy (Retd.) & Anr. v. Union of India",
        citation="(2017) 10 SCC 1",
        court="Supreme Court of India",
        year=2017,
        jurisdiction="India",
        domain="privacy",
        summary=(
            "Nine-judge Constitution Bench decision on informational privacy, forming the "
            "constitutional foundation for India's Digital Personal Data Protection Act, 2023."
        ),
        holding=(
            "Privacy is a fundamental right under Article 21; any interference with personal data "
            "must satisfy legality, legitimate aim, and proportionality."
        ),
        argument_tips=(
            "Ground privacy compliance recommendations in proportionality, purpose limitation, and explicit consent.",
        ),
        url="https://indiankanoon.org/doc/127517806/",
        keywords=("privacy", "data protection", "dpdp", "personal data", "consent", "article 21", "gdpr", "informational privacy"),
    ),
    LegalCase(
        id="trimex-2010",
        title="Trimex International FZE Ltd. v. Vedanta Aluminium Ltd.",
        citation="(2010) 3 SCC 1",
        court="Supreme Court of India",
        year=2010,
        jurisdiction="India",
        domain="corporate",
        summary=(
            "Dispute over whether commercial offers and acceptances exchanged solely via email "
            "without a formally signed hard-copy contract created a binding agreement."
        ),
        holding=(
            "Once commercial terms are unconditionally accepted via email, a binding contract is "
            "formed even before a formal document is signed—consistent with IT Act Section 10A."
        ),
        argument_tips=(
            "Label preliminary term sheets/emails 'subject to formal signed contract' if you do not intend to be bound prematurely.",
        ),
        url="https://indiankanoon.org/doc/1127029/",
        keywords=("electronic contract", "email", "e-sign", "offer acceptance", "formation", "section 10a", "binding"),
    ),
    LegalCase(
        id="hadley-baxendale-1854",
        title="Hadley v. Baxendale",
        citation="(1854) 9 Exch 341",
        court="Court of Exchequer (UK; persuasive basis for ICA s.73)",
        year=1854,
        jurisdiction="Global",
        domain="contract",
        summary=(
            "Classic foreseeability precedent that directly inspired Section 73 of the Indian "
            "Contract Act, 1872 governing general and special damages."
        ),
        holding=(
            "Recoverable damages are those arising naturally from the breach or within the "
            "reasonable contemplation of both parties at contract formation."
        ),
        argument_tips=(
            "Communicate special loss exposure in writing prior to signing if you want consequential losses recoverable.",
            "Include explicit consequential-damages waivers to cap unforeseeable indirect exposure.",
        ),
        url="https://www.bailii.org/ew/cases/EWHC/Exch/1854/J70.html",
        keywords=("damages", "consequential damages", "indirect loss", "section 73", "foreseeability", "limitation of liability"),
    ),
    LegalCase(
        id="schrems-ii-2020",
        title="Data Protection Commissioner v. Facebook Ireland Ltd. & Maximillian Schrems (Schrems II)",
        citation="Case C-311/18 (CJEU)",
        court="Court of Justice of the European Union",
        year=2020,
        jurisdiction="EU/GDPR",
        domain="privacy",
        summary=(
            "Evaluated legality of cross-border personal data transfers from the EU using "
            "Standard Contractual Clauses (SCCs) and Privacy Shield."
        ),
        holding=(
            "Invalidated the EU–US Privacy Shield and held that relying on SCCs requires a "
            "transfer impact assessment and supplementary technical safeguards (such as encryption)."
        ),
        argument_tips=(
            "Whenever a contract involves EU personal data moving outside the EEA, mandate updated SCCs and encryption-in-transit/at-rest safeguards.",
        ),
        url="https://curia.europa.eu/juris/liste.jsf?num=C-311/18",
        keywords=("gdpr", "cross-border", "data transfer", "sccs", "privacy", "schrems", "encryption", "eu"),
    ),
)

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")
_STOPWORDS = frozenset(
    {
        "is", "in", "on", "at", "to", "of", "or", "by", "as", "an", "be", "it",
        "no", "if", "so", "up", "do", "the", "and", "for", "that", "this", "with",
        "from", "are", "was", "were", "have", "has", "had", "not", "but", "what",
        "when", "where", "which", "who", "how", "can", "about", "into", "under",
        "case", "cases", "law", "legal", "find", "search", "show", "about",
    }
)


def _tokens(text: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOPWORDS]


def search_cases(
    query: str | None = None,
    domain: str | None = None,
    jurisdiction: str | None = None,
) -> list[tuple[LegalCase, float]]:
    pool = list(LANDMARK_CASES)
    if domain and domain.lower() != "all":
        d = domain.strip().lower()
        pool = [c for c in pool if c.domain.lower() == d]
    if jurisdiction and jurisdiction.lower() != "all":
        j = jurisdiction.strip().lower()
        pool = [c for c in pool if j in c.jurisdiction.lower()]

    if not query or not query.strip():
        return [(c, 1.0) for c in pool]

    q_lower = query.strip().lower()
    q_toks = _tokens(query)
    if not pool:
        return []

    docs_toks = [
        _tokens(f"{c.title} {c.citation} {c.summary} {c.holding} {' '.join(c.keywords)}")
        for c in pool
    ]
    n_docs = len(pool)
    avg_dl = sum(len(d) for d in docs_toks) / max(n_docs, 1)
    k1, b = 1.2, 0.75

    df = {t: sum(1 for d in docs_toks if t in d) for t in set(q_toks)}
    scored: list[tuple[LegalCase, float]] = []

    for case, d_toks in zip(pool, docs_toks):
        score = 0.0
        tf_map: dict[str, int] = {}
        for t in d_toks:
            tf_map[t] = tf_map.get(t, 0) + 1
        dl = len(d_toks)
        for qt in set(q_toks):
            tf = tf_map.get(qt, 0)
            if tf == 0:
                continue
            idf = math.log(1.0 + (n_docs - df[qt] + 0.5) / (df[qt] + 0.5))
            score += idf * (tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * dl / max(avg_dl, 1.0)))

        for kw in case.keywords:
            if re.search(rf"\b{re.escape(kw)}\b", q_lower):
                score += 1.8
        if q_lower in case.title.lower() or q_lower in case.citation.lower():
            score += 3.0

        if score >= 0.45:
            scored.append((case, round(score, 3)))

    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored


def get_case_by_id(case_id: str) -> LegalCase | None:
    for c in LANDMARK_CASES:
        if c.id == case_id:
            return c
    return None
