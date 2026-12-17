import io
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


def build_evidence_pdf(report):
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    story = []

    def safe(value):
        return escape(str(value if value is not None else ""))

    story.append(
        Paragraph(
            "SecureLand - Digital Evidence Report",
            styles["Title"]
        )
    )

    story.append(Spacer(1, 8))

    story.append(
        Paragraph(
            "Generated: " + datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 14))

    evidence = report.get("evidence") or {}

    if hasattr(evidence, "items"):
        evidence_items = list(evidence.items())
    else:
        evidence_items = []

    story.append(
        Paragraph("Evidence Metadata", styles["Heading2"])
    )

    metadata = [["Field", "Value"]]

    for key, value in evidence_items:
        metadata.append([safe(key), safe(value)])

    if len(metadata) == 1:
        metadata.append([
            "Information",
            "No evidence metadata available"
        ])

    table = Table(
        metadata,
        colWidths=[140, 380],
        repeatRows=1
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#243B53")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 6)
    ]))

    story.append(table)
    story.append(Spacer(1, 14))

    sections = [
        ("custody", "Chain of Custody"),
        ("tool_results", "Forensic Tool Results")
    ]

    for section, heading in sections:

        story.append(
            Paragraph(heading, styles["Heading2"])
        )

        records = report.get(section) or []

        if records:

            columns = list(records[0].keys())

            rows = [[
                Paragraph(safe(column), styles["BodyText"])
                for column in columns
            ]]

            for item in records:
                rows.append([
                    Paragraph(
                        safe(item.get(column, "")),
                        styles["BodyText"]
                    )
                    for column in columns
                ])

            count = max(len(columns), 1)
            widths = [520 / count] * count

            section_table = Table(
                rows,
                colWidths=widths,
                repeatRows=1
            )

            section_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#486581")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5)
            ]))

            story.append(section_table)

        else:
            story.append(
                Paragraph("No records available.", styles["Normal"])
            )

        story.append(Spacer(1, 12))

    notice = report.get(
        "notice",
        "Educational prototype report. Not a legal conclusion."
    )

    story.append(
        Paragraph(safe(notice), styles["Italic"])
    )

    doc.build(story)

    return buffer.getvalue()
