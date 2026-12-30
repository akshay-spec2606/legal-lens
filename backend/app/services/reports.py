"""Generate executive PDF compliance & risk reports using ReportLab."""
from datetime import datetime, timezone
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .risk import RiskAssessment

FOREST = colors.HexColor("#142320")
BRASS = colors.HexColor("#A67C2E")
SLATE = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F6F4EF")
BORDER = colors.HexColor("#DFDBD0")
EMERALD = colors.HexColor("#047857")
AMBER = colors.HexColor("#B45309")
CRIMSON = colors.HexColor("#B91C1C")


def _band_color(band: str):
    b = band.lower()
    if b == "low":
        return EMERALD
    if b == "moderate":
        return AMBER
    return CRIMSON


def build_risk_report_pdf(
    *,
    filename: str,
    doc_id: str,
    content_hash: str,
    jurisdiction: str,
    assessment: RiskAssessment,
    clauses: list[dict],
    analysis_engine: str,
    ocr_used: bool,
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=f"LegalLens AI Report — {filename}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "LLTitle",
        parent=styles["Heading1"],
        fontName="Times-Bold",
        fontSize=20,
        textColor=FOREST,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "LLSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=SLATE,
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "LLH2",
        parent=styles["Heading2"],
        fontName="Times-Bold",
        fontSize=13,
        textColor=FOREST,
        spaceBefore=14,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "LLBody",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
    )
    small_style = ParagraphStyle(
        "LLSmall",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=SLATE,
    )

    story = []
    story.append(Paragraph("LegalLens AI — Compliance &amp; Risk Report", title_style))
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(
        Paragraph(
            f"Document: <b>{escape(filename)}</b> &nbsp;|&nbsp; Jurisdiction: {escape(jurisdiction)} "
            f"&nbsp;|&nbsp; Generated: {generated_at}",
            subtitle_style,
        )
    )
    story.append(HRFlowable(width="100%", thickness=1.5, color=BRASS, spaceAfter=12))

    # Executive summary card table
    band_col = _band_color(assessment.band)
    summary_data = [
        [
            Paragraph(
                f"<b>RISK SCORE</b><br/><font size='22' color='{band_col.hexval()}'>"
                f"{assessment.score}/100</font><br/>"
                f"<font color='{band_col.hexval()}'><b>{escape(assessment.band)} Risk</b></font>",
                body_style,
            ),
            Paragraph(
                f"<b>Document ID:</b> {escape(doc_id)}<br/>"
                f"<b>SHA-256 Hash:</b> <font size='7'>{escape(content_hash or 'N/A')}</font><br/>"
                f"<b>Clauses Extracted:</b> {len(clauses)} "
                f"({sum(1 for c in clauses if c.get('verified'))} verified)<br/>"
                f"<b>Engine:</b> {escape(analysis_engine)} &nbsp;|&nbsp; "
                f"<b>OCR Used:</b> {'Yes' if ocr_used else 'No'}<br/>"
                f"<b>Missing Essential Clauses:</b> {len(assessment.missing_clauses)}",
                small_style,
            ),
        ]
    ]
    summary_table = Table(summary_data, colWidths=[5.2 * cm, 12.2 * cm])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 8))
    story.append(Paragraph(escape(assessment.summary), body_style))

    # Compliance Checklist
    story.append(Paragraph("Compliance Checklist", h2_style))
    check_rows = [[Paragraph("<b>Control</b>", small_style), Paragraph("<b>Status</b>", small_style)]]
    for item in assessment.compliance_checklist:
        st = item["status"].upper()
        st_color = EMERALD if st == "PASS" else AMBER if st == "WARN" else CRIMSON
        check_rows.append(
            [
                Paragraph(escape(item["item"]), body_style),
                Paragraph(f"<font color='{st_color.hexval()}'><b>{st}</b></font>", small_style),
            ]
        )
    check_tbl = Table(check_rows, colWidths=[14.0 * cm, 3.4 * cm])
    check_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, BORDER),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(check_tbl)

    # Inconsistencies
    if assessment.inconsistencies:
        story.append(Paragraph("Detected Inconsistencies", h2_style))
        for issue in assessment.inconsistencies:
            story.append(Paragraph(f"• {escape(issue)}", body_style))
            story.append(Spacer(1, 3))

    # Risk Findings & Negotiation Recommendations
    story.append(Paragraph("Risk Findings &amp; Negotiation Redlines", h2_style))
    if not assessment.findings:
        story.append(Paragraph("No risk findings flagged by deterministic rules.", body_style))
    else:
        for f in assessment.findings:
            sev_color = _band_color("low" if f.severity == "low" else "moderate" if f.severity == "medium" else "high")
            block = (
                f"<font color='{sev_color.hexval()}'><b>[{f.severity.upper()} · +{f.weight}]</b></font> "
                f"<b>{escape(f.title)}</b><br/>"
                f"{escape(f.explanation)}<br/>"
                f"<i>Recommendation:</i> {escape(f.recommendation)}<br/>"
                f"<i>Suggested Clause / Redline:</i> {escape(f.negotiation_redline)}"
            )
            if f.law_ref:
                block += f"<br/><font size='7.5' color='#475569'>Reference: {escape(f.law_ref)}</font>"
            t = Table([[Paragraph(block, small_style)]], colWidths=[17.4 * cm])
            t.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                        ("LINEBEFORE", (0, 0), (0, -1), 2.5, sev_color),
                        ("LEFTPADDING", (0, 0), (-1, -1), 8),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, -1), 6),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            story.append(t)
            story.append(Spacer(1, 5))

    # Extracted & Verified Clauses
    if clauses:
        story.append(Paragraph("Verified Clause Excerpts", h2_style))
        for c in clauses[:20]:
            status = str(c.get("verification_status", "unverified")).upper()
            st_col = EMERALD if status == "EXACT" else AMBER if status == "NORMALIZED" else CRIMSON
            text = (
                f"<b>{escape(str(c.get('title', '')))}</b> "
                f"<font size='7.5' color='{st_col.hexval()}'>[{status}]</font><br/>"
                f"<i>\"{escape(str(c.get('quote', ''))[:420])}\"</i>"
            )
            if c.get("indian_law_ref"):
                text += f"<br/><font size='7.5' color='#475569'>{escape(str(c['indian_law_ref']))}</font>"
            story.append(Paragraph(text, small_style))
            story.append(Spacer(1, 5))

    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER, spaceAfter=6))
    story.append(
        Paragraph(
            "Disclaimer: LegalLens AI generates automated informational analysis and does not "
            "constitute formal legal advice. Always have material contracts reviewed by a "
            "qualified advocate or solicitor licensed in the relevant jurisdiction. "
            "Risk scores are computed deterministically independent of LLM outputs.",
            small_style,
        )
    )

    doc.build(story)
    return buf.getvalue()
