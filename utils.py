from datetime import datetime
import io
import re
from xml.sax.saxutils import escape

from docx import Document
from docx.shared import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer


def _clean_contact_line(line: str) -> str:
    """Remove dangling pipe separators from contact lines."""
    parts = [part.strip() for part in line.split("|") if part.strip()]
    return " | ".join(parts)


def _markdown_inline_to_reportlab(text: str) -> str:
    """Escape XML characters and convert **bold** / *italic* markdown to ReportLab tags."""
    escaped = escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
    escaped = re.sub(r"\*(.+?)\*", r"<i>\1</i>", escaped)
    return escaped


def _parse_lines(content: str) -> list[tuple[str, str]]:
    """Parse markdown-formatted resume/cover-letter text into typed blocks."""
    blocks: list[tuple[str, str]] = []
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# "):
            blocks.append(("title", line[2:].strip()))
        elif line.startswith("## ") or line.startswith("### "):
            heading = re.sub(r"^#{2,3}\s+", "", line).strip()
            blocks.append(("heading", heading))
        elif re.match(r"^[-*•]\s+", line):
            bullet = re.sub(r"^[-*•]\s+", "", line).strip()
            blocks.append(("bullet", bullet))
        elif "|" in line and (not blocks or blocks[-1][0] == "title"):
            blocks.append(("contact", _clean_contact_line(line)))
        else:
            blocks.append(("body", line))
    return blocks


def _add_formatted_runs(paragraph, text: str) -> None:
    """Add inline **bold** segments to a python-docx paragraph."""
    parts = re.split(r"(\*\*.*?\*\*)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        else:
            paragraph.add_run(part)


def build_word_bytes(content: str) -> bytes:
    """Convert markdown-formatted document text into a clean Word (.docx) byte buffer."""
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.55)
        section.bottom_margin = Inches(0.55)
        section.left_margin = Inches(0.65)
        section.right_margin = Inches(0.65)

    for kind, text in _parse_lines(content):
        if kind == "title":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2)
            run = p.add_run(text)
            run.bold = True
            run.font.name = "Calibri"
            run.font.size = Pt(16)
        elif kind == "contact":
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run(text)
            run.font.name = "Calibri"
            run.font.size = Pt(10)
        elif kind == "heading":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            run = p.add_run(text.upper())
            run.bold = True
            run.font.name = "Calibri"
            run.font.size = Pt(11)
        elif kind == "bullet":
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2)
            _add_formatted_runs(p, text)
        else:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(3)
            _add_formatted_runs(p, text)

    byte_io = io.BytesIO()
    doc.save(byte_io)
    return byte_io.getvalue()


def _build_pdf_with_scale(blocks: list[tuple[str, str]], scale: float) -> tuple[bytes, int]:
    """Render parsed document blocks to PDF at a given typography scale."""
    title_style = ParagraphStyle(
        name="TitleStyle",
        fontName="Helvetica-Bold",
        fontSize=15.5 * scale,
        leading=18.5 * scale,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=2 * scale,
    )
    contact_style = ParagraphStyle(
        name="ContactStyle",
        fontName="Helvetica",
        fontSize=9 * scale,
        leading=11.5 * scale,
        textColor=colors.HexColor("#475569"),
        spaceAfter=6 * scale,
    )
    heading_style = ParagraphStyle(
        name="HeadingStyle",
        fontName="Helvetica-Bold",
        fontSize=10 * scale,
        leading=12.5 * scale,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=7 * scale,
        spaceAfter=2 * scale,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        name="BodyStyle",
        fontName="Helvetica",
        fontSize=9.2 * scale,
        leading=12 * scale,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=3 * scale,
    )
    bullet_style = ParagraphStyle(
        name="BulletStyle",
        fontName="Helvetica",
        fontSize=9.2 * scale,
        leading=11.8 * scale,
        textColor=colors.HexColor("#1e293b"),
        leftIndent=12 * scale,
        firstLineIndent=-8 * scale,
        spaceAfter=2 * scale,
    )

    elements = []
    for kind, text in blocks:
        if kind == "title":
            elements.append(Paragraph(_markdown_inline_to_reportlab(text), title_style))
        elif kind == "contact":
            elements.append(Paragraph(_markdown_inline_to_reportlab(text), contact_style))
        elif kind == "heading":
            elements.append(Paragraph(_markdown_inline_to_reportlab(text.upper()), heading_style))
            elements.append(
                HRFlowable(
                    width="100%",
                    thickness=0.6,
                    color=colors.HexColor("#cbd5e1"),
                    spaceBefore=0,
                    spaceAfter=4 * scale,
                )
            )
        elif kind == "bullet":
            elements.append(
                Paragraph(f"&bull;&nbsp;&nbsp;{_markdown_inline_to_reportlab(text)}", bullet_style)
            )
        else:
            elements.append(Paragraph(_markdown_inline_to_reportlab(text), body_style))

    if not elements:
        elements.append(Spacer(1, 1))

    margin_x = 36 * max(0.85, scale)
    margin_y = 28 * max(0.82, scale)

    byte_io = io.BytesIO()
    doc = SimpleDocTemplate(
        byte_io,
        pagesize=letter,
        rightMargin=margin_x,
        leftMargin=margin_x,
        topMargin=margin_y,
        bottomMargin=margin_y,
    )
    doc.build(elements)
    return byte_io.getvalue(), doc.page


def _parse_cover_letter(content: str) -> dict:
    """Split cover letter text into letterhead info, greeting, body paragraphs, and sign-off."""
    lines = [line.strip() for line in content.splitlines() if line.strip()]

    contact_items: list[str] = []
    filtered: list[str] = []
    for line in lines:
        if re.match(r"^(Email|Phone|Website|Portfolio|LinkedIn)\s*:", line, re.IGNORECASE):
            value = line.split(":", 1)[1].strip()
            if value:
                contact_items.append(value)
        else:
            filtered.append(line)

    greeting = ""
    if filtered and re.match(r"^(Dear|To|Hello)\b", filtered[0], re.IGNORECASE):
        greeting = filtered.pop(0)

    sign_off_idx = None
    for idx in range(len(filtered) - 1, -1, -1):
        if re.match(r"^(Sincerely|Best regards|Regards|Warm regards|Yours truly|Respectfully),?$", filtered[idx], re.IGNORECASE):
            sign_off_idx = idx
            break

    sign_off = "Sincerely,"
    sender_name = ""
    if sign_off_idx is not None:
        sign_off = filtered[sign_off_idx]
        trailing = filtered[sign_off_idx + 1 :]
        if trailing:
            sender_name = trailing[0]
        body_lines = filtered[:sign_off_idx]
    else:
        body_lines = filtered

    return {
        "sender_name": sender_name,
        "contact_line": " | ".join(contact_items),
        "date_str": datetime.now().strftime("%B %d, %Y"),
        "greeting": greeting,
        "body": body_lines,
        "sign_off": sign_off,
    }


def _build_cover_letter_pdf_with_scale(parsed: dict, scale: float) -> tuple[bytes, int]:
    """Render a structured, executive 1-page cover letter PDF at a given scale."""
    name_style = ParagraphStyle(
        name="CLNameStyle",
        fontName="Helvetica-Bold",
        fontSize=16 * scale,
        leading=19 * scale,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=2 * scale,
    )
    contact_style = ParagraphStyle(
        name="CLContactStyle",
        fontName="Helvetica",
        fontSize=9.5 * scale,
        leading=12 * scale,
        textColor=colors.HexColor("#475569"),
        spaceAfter=6 * scale,
    )
    date_style = ParagraphStyle(
        name="CLDateStyle",
        fontName="Helvetica",
        fontSize=10 * scale,
        leading=13 * scale,
        textColor=colors.HexColor("#475569"),
        spaceBefore=6 * scale,
        spaceAfter=12 * scale,
    )
    greeting_style = ParagraphStyle(
        name="CLGreetingStyle",
        fontName="Helvetica-Bold",
        fontSize=10.5 * scale,
        leading=14 * scale,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=10 * scale,
    )
    body_style = ParagraphStyle(
        name="CLBodyStyle",
        fontName="Helvetica",
        fontSize=10.2 * scale,
        leading=15 * scale,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=9 * scale,
    )
    sign_off_style = ParagraphStyle(
        name="CLSignOffStyle",
        fontName="Helvetica",
        fontSize=10.2 * scale,
        leading=14 * scale,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=8 * scale,
        spaceAfter=4 * scale,
    )
    signature_style = ParagraphStyle(
        name="CLSignatureStyle",
        fontName="Helvetica-Bold",
        fontSize=10.5 * scale,
        leading=14 * scale,
        textColor=colors.HexColor("#0f172a"),
    )

    elements = []
    if parsed["sender_name"]:
        elements.append(Paragraph(_markdown_inline_to_reportlab(parsed["sender_name"]), name_style))
    if parsed["contact_line"]:
        elements.append(Paragraph(_markdown_inline_to_reportlab(parsed["contact_line"]), contact_style))
    if parsed["sender_name"] or parsed["contact_line"]:
        elements.append(
            HRFlowable(
                width="100%",
                thickness=0.8,
                color=colors.HexColor("#cbd5e1"),
                spaceBefore=2 * scale,
                spaceAfter=6 * scale,
            )
        )

    elements.append(Paragraph(parsed["date_str"], date_style))
    if parsed["greeting"]:
        elements.append(Paragraph(_markdown_inline_to_reportlab(parsed["greeting"]), greeting_style))
    for para in parsed["body"]:
        elements.append(Paragraph(_markdown_inline_to_reportlab(para), body_style))

    elements.append(Paragraph(_markdown_inline_to_reportlab(parsed["sign_off"]), sign_off_style))
    if parsed["sender_name"]:
        elements.append(Paragraph(_markdown_inline_to_reportlab(parsed["sender_name"]), signature_style))

    margin_x = 54 * max(0.85, scale)
    margin_y = 48 * max(0.85, scale)

    byte_io = io.BytesIO()
    doc = SimpleDocTemplate(
        byte_io,
        pagesize=letter,
        rightMargin=margin_x,
        leftMargin=margin_x,
        topMargin=margin_y,
        bottomMargin=margin_y,
    )
    doc.build(elements)
    return byte_io.getvalue(), doc.page


def build_pdf_bytes(content: str, one_page: bool = True, doc_type: str = "resume") -> bytes:
    """Convert markdown-formatted document text into a clean PDF byte buffer.

    When one_page is True, scales typography down incrementally so the document fits on a single page.
    """
    if doc_type == "cover_letter":
        parsed = _parse_cover_letter(content)
        scales = [1.0, 0.94, 0.88, 0.82, 0.76] if one_page else [1.0]
        pdf_bytes = b""
        for scale in scales:
            pdf_bytes, page_count = _build_cover_letter_pdf_with_scale(parsed, scale)
            if not one_page or page_count <= 1:
                return pdf_bytes
        return pdf_bytes

    blocks = _parse_lines(content)
    scales = [1.0, 0.93, 0.87, 0.81, 0.75, 0.70] if one_page else [1.0]

    pdf_bytes = b""
    for scale in scales:
        pdf_bytes, page_count = _build_pdf_with_scale(blocks, scale)
        if not one_page or page_count <= 1:
            return pdf_bytes
    return pdf_bytes
