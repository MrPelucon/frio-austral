"""Render the TI3043 Markdown report as a paginated PDF using ReportLab."""
from html import escape
from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "entrega" / "informe_tecnico_TI3043.md"
OUTPUT = ROOT / "docs" / "entrega" / "informe_tecnico_TI3043.pdf"


def inline_markup(text):
    value = escape(text, quote=False)
    value = re.sub(r"`([^`]+)`", r'<font name="Courier">\1</font>', value)
    value = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", value)
    value = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", value)
    value = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)",
        r'<link href="\2" color="#0969da">\1</link>',
        value,
    )
    return value


def page_chrome(canvas, document):
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(colors.HexColor("#d0d7de"))
    canvas.line(18 * mm, 15 * mm, width - 18 * mm, 15 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#57606a"))
    canvas.drawString(18 * mm, 10 * mm, "Frio-Austral Track | Informe tecnico TI3043")
    canvas.drawRightString(width - 18 * mm, 10 * mm, str(document.page))
    canvas.restoreState()


def make_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=23, leading=29, textColor=colors.HexColor("#1f2328"),
        alignment=TA_CENTER, spaceAfter=12,
    ))
    styles.add(ParagraphStyle(
        name="ReportH1", parent=styles["Heading1"], fontSize=16, leading=20,
        textColor=colors.HexColor("#0969da"), spaceBefore=13, spaceAfter=7,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="ReportH2", parent=styles["Heading2"], fontSize=12, leading=15,
        textColor=colors.HexColor("#1f2328"), spaceBefore=9, spaceAfter=5,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="ReportH3", parent=styles["Heading3"], fontSize=10.5, leading=13,
        spaceBefore=7, spaceAfter=4, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="ReportBody", parent=styles["BodyText"], fontSize=9, leading=13,
        spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        name="ReportBullet", parent=styles["BodyText"], fontSize=9, leading=12,
        leftIndent=12, firstLineIndent=-8, spaceAfter=3,
    ))
    styles.add(ParagraphStyle(
        name="TableCell", parent=styles["BodyText"], fontSize=7.6, leading=10,
    ))
    styles.add(ParagraphStyle(
        name="TableHeader", parent=styles["BodyText"], fontName="Helvetica-Bold",
        fontSize=7.6, leading=10, textColor=colors.white,
    ))
    styles.add(ParagraphStyle(
        name="ReportQuote", parent=styles["BodyText"], fontSize=8.5, leading=12,
        leftIndent=10, rightIndent=10, textColor=colors.HexColor("#57606a"),
        borderColor=colors.HexColor("#d0d7de"), borderWidth=0.5,
        borderPadding=6, spaceBefore=4, spaceAfter=8,
    ))
    return styles


def split_table_row(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def build_story(markdown, styles):
    lines = markdown.splitlines()
    story = []
    paragraph_lines = []
    index = 0

    def flush_paragraph():
        if paragraph_lines:
            text = " ".join(part.strip() for part in paragraph_lines)
            story.append(Paragraph(inline_markup(text), styles["ReportBody"]))
            paragraph_lines.clear()

    while index < len(lines):
        line = lines[index].strip()
        if not line:
            flush_paragraph()
            index += 1
            continue
        if line.startswith("|") and index + 1 < len(lines) and lines[index + 1].strip().startswith("|"):
            flush_paragraph()
            rows = [split_table_row(line)]
            index += 2
            while index < len(lines) and lines[index].strip().startswith("|"):
                rows.append(split_table_row(lines[index]))
                index += 1
            header = [Paragraph(inline_markup(cell), styles["TableHeader"]) for cell in rows[0]]
            data = [header]
            for row in rows[1:]:
                data.append([
                    Paragraph(inline_markup(cell), styles["TableCell"])
                    for cell in row
                ])
            table = Table(data, repeatRows=1, hAlign="LEFT", splitByRow=1)
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24292f")),
                ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d0d7de")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.extend([table, Spacer(1, 5)])
            continue
        if line.startswith("#"):
            flush_paragraph()
            level = len(line) - len(line.lstrip("#"))
            text = inline_markup(line[level:].strip())
            story.append(Paragraph(text, styles["ReportTitle" if level == 1 else f"ReportH{min(level, 3)}"]))
        elif line.startswith("- "):
            flush_paragraph()
            story.append(Paragraph("&#8226; " + inline_markup(line[2:]), styles["ReportBullet"]))
        elif line.startswith(">"):
            flush_paragraph()
            story.append(Paragraph(inline_markup(line.lstrip("> ")), styles["ReportQuote"]))
        elif line.startswith("---"):
            flush_paragraph()
            story.append(Spacer(1, 6))
        else:
            paragraph_lines.append(line)
        index += 1
    flush_paragraph()
    return story


def main():
    if not SOURCE.is_file():
        raise FileNotFoundError(f"No se encuentra la fuente del informe: {SOURCE}")
    styles = make_styles()
    document = BaseDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title="Informe tecnico Frio-Austral Track - TI3043",
        subject="Arquitectura, seguridad, cumplimiento etico y QA",
        author="Equipo Frio-Austral Track",
    )
    frame = Frame(
        document.leftMargin, document.bottomMargin,
        document.width, document.height, id="normal",
    )
    document.addPageTemplates([
        PageTemplate(id="report", frames=[frame], onPage=page_chrome),
    ])
    document.build(build_story(SOURCE.read_text(encoding="utf-8"), styles))
    print(f"PDF generado: {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
