
from io import BytesIO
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

import re


def generate_report(
    result,
    ai_rewrites=None,
    ai_summary=""
):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=42,
        rightMargin=42,
        topMargin=42,
        bottomMargin=48,
        title="ResumeScore Pro Analysis"
    )

    styles = getSampleStyleSheet()

    styles["Title"].textColor = colors.HexColor(
        "#102544"
    )

    styles["Heading2"].textColor = colors.HexColor(
        "#145BB8"
    )

    styles["Normal"].fontSize = 10
    styles["Normal"].leading = 14

    story = []

    def text(value, style="Normal"):

        safe = escape(
            re.sub(
                r"[\x00-\x08\x0b\x0c\x0e-\x1f]",
                "",
                str(value)
            )
        )

        story.extend([
            Paragraph(safe, styles[style]),
            Spacer(1, 5)
        ])

    def table(rows, widths):

        report_table = Table(
            rows,
            colWidths=widths,
            repeatRows=1
        )

        report_table.setStyle(
            TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#145BB8")
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold"
                ),
                (
                    "FONTSIZE",
                    (0, 0),
                    (-1, -1),
                    9
                ),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [
                        colors.white,
                        colors.HexColor("#EAF2FC")
                    ]
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP"
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    7
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    7
                )
            ])
        )

        story.extend([
            report_table,
            Spacer(1, 10)
        ])

    # REPORT HEADER

    text("ResumeScore Pro", "Title")

    text(result["filename"])

    text(
        f"Estimated resume health: "
        f"{result['score']}/100",
        "Heading1"
    )

    text(
        f"{result['earned']:g} of "
        f"{result['assessed']} assessed points; "
        f"{result['maximum']} total possible."
    )

    text(
        "Custom general resume compatibility score, "
        "not an official ATS rating or job match."
    )

    # CATEGORY SCORES

    text("Score Breakdown", "Heading2")

    rows = [
        ["Category", "Earned", "Assessed", "Possible"]
    ]

    for category in result["categories"]:

        rows.append([
            category["name"],
            f"{category['earned']:g}",
            category["assessed"],
            category["maximum"]
        ])

    table(rows, [240, 85, 85, 90])

   
    # PRIORITY ISSUES

    text(
        "Recommended Resume Improvements",
        "Heading2"
    )

    for index, check in enumerate(
        result["issues"],
        start=1
    ):

        text(
            f"{index}. {check['title']}",
            "Heading3"
        )

        text(
            f"Priority: {check['priority']}"
        )

        points_lost = (
            check["weight"]
            - check["earned"]
        )

        text(
            f"Points lost: {points_lost:g}"
        )

        for number, item in enumerate(
            check.get("findings", []),
            start=1
        ):

            text(f"Finding {number}")

            text(
                "Evidence: "
                + item["evidence"]
            )

            text(
                "Issue: "
                + item["problem"]
            )

            text(
                "Specific recommendation: "
                + item["recommendation"]
            )

    if not result["issues"]:

        text(
            "No scored issues flagged for review."
        )


    # ALL CHECKS

    text("Detailed Analysis", "Heading2")

    for check in result["checks"]:

        earned = (
            check["earned"]
            if check["earned"] is not None
            else "N/A"
        )

        text(
            f"{check['title']} — "
            f"{check['status']} "
            f"({earned}/{check['weight']})"
        )

        if check["status"] == "Not assessed":

            for evidence in check["evidence"]:

                text(evidence)

    # PARSING WARNINGS

    if result["notes"]:

        text("Parsing Notes", "Heading2")

        for note in result["notes"]:

            text(note)

    # AI COACHING

    if ai_summary or ai_rewrites:

        text(
            "AI-Powered Writing Coach",
            "Heading2"
        )

        if ai_summary:

            text(
                "Suggested Professional Summary",
                "Heading3"
            )

            text(ai_summary)

        for rewrite in ai_rewrites or []:

            text(
                "Original: "
                + rewrite["original"]
            )

            if rewrite["suggestion"]:

                text(
                    "Suggested: "
                    + rewrite["suggestion"]
                )

            text(
                rewrite["reason"]
            )

        text(
            "Verify all factual claims before "
            "using AI-generated suggestions."
        )

    # DISCLAIMER

    text("Important Information", "Heading2")

    text(
        "This report uses custom heuristic criteria "
        "and does not guarantee acceptance by any "
        "applicant tracking system."
    )

    # PAGE FOOTER

    def footer(canvas, doc):

        canvas.setFont("Helvetica", 8)

        canvas.setFillColor(
            colors.HexColor("#64748B")
        )

        canvas.drawString(
            42,
            22,
            "ResumeScore Pro | Local resume review"
        )

        canvas.drawRightString(
            A4[0] - 42,
            22,
            f"Page {doc.page}"
        )

    document.build(
        story,
        onFirstPage=footer,
        onLaterPages=footer
    )

    return buffer.getvalue()
