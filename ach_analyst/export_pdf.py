"""PDF report using standard fonts, so a packaged executable does not need a font file.

The numbers come from the scoring engine. This module only places them on a page.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from ach_analyst import __version__
from ach_analyst.constants import APP_NAME, DISCLAIMER, SCORE_FULL, ZERO_NOTE
from ach_analyst.models import Project
from ach_analyst.scoring import (
    format_points,
    score_gap,
    score_project,
    sensitivity,
)
from ach_analyst.textutil import format_stamp, short_text

PAGE = landscape(letter)

# Close to the on-screen matrix, printed so a black-and-white copy still
# keeps II darker than C.
CELL_COLORS = {
    "CC": colors.Color(0.75, 0.90, 0.80),
    "C": colors.Color(0.86, 0.94, 0.88),
    "N": colors.Color(0.90, 0.92, 0.94),
    "I": colors.Color(0.98, 0.86, 0.72),
    "II": colors.Color(0.93, 0.75, 0.78),
    "NA": colors.Color(0.96, 0.96, 0.97),
}


def write_pdf(path: Path, project: Project) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(
        str(path),
        pagesize=PAGE,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=project.title or "ACH report",
        author=f"{APP_NAME} {__version__}",
    )
    styles = _styles()
    story = _story(project, styles, PAGE[0] - 1.2 * inch)
    document.build(story, onFirstPage=_footer, onLaterPages=_footer)


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "AchTitle",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=colors.HexColor("#1c2430"),
            alignment=TA_LEFT,
            spaceAfter=4,
        ),
        "meta": ParagraphStyle(
            "AchMeta",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#526072"),
            spaceAfter=8,
        ),
        "h": ParagraphStyle(
            "AchH",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=colors.HexColor("#1c2430"),
            spaceBefore=10,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "AchBody",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#1c2430"),
            spaceAfter=4,
        ),
        "small": ParagraphStyle(
            "AchSmall",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#1c2430"),
        ),
        "cell": ParagraphStyle(
            "AchCell",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9,
            textColor=colors.HexColor("#1c2430"),
        ),
        "banner": ParagraphStyle(
            "AchBanner",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#1c2430"),
        ),
    }


def _story(project: Project, styles: dict, width: float) -> list:
    ranked = score_project(project)
    by_id = {item.hypothesis_id: item for item in ranked}
    hypotheses = project.ordered_hypotheses()
    story: list = []
    story.append(Paragraph(escape(project.title or "ACH report"), styles["title"]))
    story.append(
        Paragraph(
            escape(
                f"{APP_NAME} {__version__} · local report · "
                f"created {format_stamp(project.created)} · "
                f"modified {format_stamp(project.modified)}"
            ),
            styles["meta"],
        )
    )
    story.append(Paragraph(escape(DISCLAIMER + " " + ZERO_NOTE), styles["banner"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph("Question", styles["h"]))
    story.append(Paragraph(_paragraph(project.question or "No question recorded."), styles["body"]))

    if project.analyst_notes.strip():
        story.append(Paragraph("Analyst notes", styles["h"]))
        story.append(Paragraph(_paragraph(project.analyst_notes), styles["body"]))

    story.append(Paragraph("Hypotheses and where the points came from", styles["h"]))
    story.append(
        Paragraph(
            "Only inconsistent cells are listed. CC, C, N, and NA add nothing. "
            "Archived evidence is omitted from the totals.",
            styles["body"],
        )
    )
    if not hypotheses:
        story.append(Paragraph("No hypotheses recorded.", styles["body"]))
    for hypothesis in hypotheses:
        score = by_id.get(hypothesis.id)
        heading = escape(hypothesis.title)
        if score is not None:
            heading += (
                f" — rank {score.rank}, raw {score.raw}, weighted {format_points(score.weighted)}"
            )
        story.append(Paragraph(heading, styles["body"]))
        if hypothesis.description.strip():
            story.append(Paragraph(_paragraph(hypothesis.description), styles["small"]))
        if score is not None and score.contributions:
            data = [[
                Paragraph("Evidence", styles["small"]),
                Paragraph("Cell", styles["small"]),
                Paragraph("Added", styles["small"]),
            ]]
            for entry in score.contributions:
                data.append([
                    Paragraph(escape(short_text(entry.description, 140)), styles["cell"]),
                    Paragraph(entry.cell, styles["cell"]),
                    Paragraph(format_points(entry.added), styles["cell"]),
                ])
            table = Table(data, colWidths=[width * 0.72, width * 0.12, width * 0.16])
            table.setStyle(_plain_table())
            story.append(table)
            story.append(Spacer(1, 4))
        elif score is not None:
            story.append(
                Paragraph("No active evidence was scored inconsistent with this hypothesis.", styles["small"])
            )

    story.append(Paragraph("Matrix", styles["h"]))
    evidence = project.ordered_evidence()
    if not hypotheses or not evidence:
        story.append(Paragraph("The matrix needs at least one hypothesis and one evidence item.", styles["body"]))
    else:
        story.append(_matrix_table(project, hypotheses, evidence, styles, width))
        story.append(Spacer(1, 4))
        story.append(
            Paragraph(
                "Cell key: " + escape(", ".join(f"{code} = {label}" for code, label in SCORE_FULL.items())) + ".",
                styles["small"],
            )
        )
        if ranked:
            gap = score_gap(ranked)
            lead = [item.title for item in ranked if item.rank == ranked[0].rank]
            if len(lead) == 1:
                line = (
                    f"Tentative lead: {lead[0]}, "
                    f"{format_points(gap)} weighted points ahead of the next distinct score."
                )
            else:
                line = "The lead is tied: " + ", ".join(lead) + "."
            story.append(Paragraph(escape(line), styles["body"]))

    story.append(Paragraph("Sensitivity", styles["h"]))
    story.append(
        Paragraph(
            "Each line reruns the scores with that one active item set aside. "
            "High means the lead changes.",
            styles["body"],
        )
    )
    notable = [item for item in sensitivity(project) if item.leader_changed or item.max_delta > 0]
    if not notable:
        story.append(Paragraph("No active evidence currently moves a score.", styles["body"]))
    for item in notable[:12]:
        story.append(
            Paragraph(
                f"<b>{item.impact_label}.</b> {escape(item.description)} {escape(item.summary)}",
                styles["small"],
            )
        )

    story.append(Paragraph("Conclusions", styles["h"]))
    story.append(Paragraph(_paragraph(project.conclusions or "No conclusion recorded."), styles["body"]))
    story.append(Paragraph("Indicators to watch", styles["h"]))
    story.append(Paragraph(_paragraph(project.indicators or "No indicators recorded."), styles["body"]))
    return story


def _matrix_table(project, hypotheses, evidence, styles, width):
    ranked = {item.hypothesis_id: item for item in score_project(project)}
    header = [Paragraph("<b>Evidence</b>", styles["cell"])]
    for hypothesis in hypotheses:
        score = ranked[hypothesis.id]
        header.append(
            Paragraph(
                f"<b>{escape(short_text(hypothesis.title, 28))}</b><br/>"
                f"raw {score.raw}<br/>w {format_points(score.weighted)}",
                styles["cell"],
            )
        )
    data = [header]
    score_rows_start = 1
    for item in evidence:
        label = item.description
        if item.archived:
            label = "(archived) " + label
        row = [Paragraph(escape(short_text(label, 90)), styles["cell"])]
        for hypothesis in hypotheses:
            code = project.get_cell(item.id, hypothesis.id)
            row.append(Paragraph(f"<b>{code}</b>", styles["cell"]))
        data.append(row)
        score_rows_start += 1
    evidence_width = min(3.1 * inch, width * 0.34)
    remaining = max(width - evidence_width, inch)
    column_width = remaining / max(len(hypotheses), 1)
    table = Table(data, colWidths=[evidence_width] + [column_width] * len(hypotheses), repeatRows=1)
    style_commands = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6ebf1")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c5ced8")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
    ]
    for row_index, item in enumerate(evidence, start=1):
        if item.archived:
            style_commands.append(("TEXTCOLOR", (0, row_index), (0, row_index), colors.HexColor("#6d7b8c")))
        for column_index, hypothesis in enumerate(hypotheses, start=1):
            code = project.get_cell(item.id, hypothesis.id)
            style_commands.append(
                ("BACKGROUND", (column_index, row_index), (column_index, row_index), CELL_COLORS.get(code, colors.white))
            )
    table.setStyle(TableStyle(style_commands))
    return table


def _plain_table() -> TableStyle:
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6ebf1")),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c5ced8")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]
    )


def _paragraph(text: str) -> str:
    return "<br/>".join(escape(line) for line in text.splitlines()) or " "


def _footer(canvas, document) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#526072"))
    canvas.drawString(0.6 * inch, 0.32 * inch, APP_NAME + " · " + DISCLAIMER)
    canvas.drawRightString(PAGE[0] - 0.6 * inch, 0.32 * inch, f"Page {document.page}")
    canvas.restoreState()
