from datetime import datetime, timezone
from io import BytesIO
from xml.sax.saxutils import escape

from sqlalchemy import func

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from extensions import db
from models.trail import Trail
from models.trail_crossing import TrailCrossing

from services.author_cache_service import get_top_authors


def get_report_statistics():

    total_crossings = db.session.query(
        func.count(TrailCrossing.id)
    ).scalar() or 0

    most_visited = (
        db.session.query(
            Trail.mountain_massif,
            func.count(TrailCrossing.id).label("crossings")
        )
        .join(
            TrailCrossing,
            TrailCrossing.trail_id == Trail.id
        )
        .group_by(Trail.mountain_massif)
        .order_by(
            func.count(TrailCrossing.id).desc(),
            Trail.mountain_massif.asc()
        )
        .first()
    )

    return {
        "top_authors": get_top_authors(),
        "total_crossings": total_crossings,
        "most_visited_massif": (
            most_visited[0] if most_visited else None
        ),
        "massif_crossings": (
            most_visited[1] if most_visited else 0
        )
    }


def generate_pdf_report():

    statistics = get_report_statistics()

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
        title="TRAG - Administrativni izvještaj",
        author="TRAG"
    )

    forest = colors.HexColor("#192e29")
    copper = colors.HexColor("#d9ac73")
    paper = colors.HexColor("#f3efe5")

    pdfmetrics.registerFont(
        TTFont(
            "DejaVu",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        )
    )

    pdfmetrics.registerFont(
        TTFont(
            "DejaVu-Bold",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        )
    )

    styles = getSampleStyleSheet()

    styles["Normal"].fontName = "DejaVu"
    styles["Normal"].fontSize = 10
    styles["Normal"].leading = 15

    styles["Title"].fontName = "DejaVu-Bold"
    styles["Title"].textColor = forest

    styles["Heading2"].fontName = "DejaVu-Bold"
    styles["Heading2"].textColor = forest

    elements = []

    elements.append(
        Paragraph(
            "TRAG",
            styles["Title"]
        )
    )

    elements.append(
        Paragraph(
            "Administrativni izvještaj",
            styles["Title"]
        )
    )

    generated_at = datetime.now(timezone.utc).strftime(
        "%d.%m.%Y. %H:%M UTC"
    )

    elements.append(
        Paragraph(
            f"Datum generisanja: {generated_at}",
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 25))

    elements.append(
        Paragraph(
            "1. Pet najbolje ocijenjenih autora",
            styles["Heading2"]
        )
    )

    elements.append(Spacer(1, 10))

    table_data = [
        [
            "Rang",
            "Autor",
            "Prosječna ocjena",
            "Broj ocjena"
        ]
    ]

    for index, author in enumerate(
        statistics["top_authors"],
        start=1
    ):

        full_name = (
            f"{author['first_name']} "
            f"{author['last_name']}"
        )

        table_data.append([
            str(index),
            Paragraph(
                escape(full_name),
                styles["Normal"]
            ),
            f"{author['average_rating']:.2f}",
            str(author["rating_count"])
        ])

    if not statistics["top_authors"]:

        table_data.append([
            "-",
            "Nema ocijenjenih autora",
            "-",
            "-"
        ])

    table = Table(
        table_data,
        colWidths=[45, 195, 125, 100],
        repeatRows=1
    )

    table.setStyle(
        TableStyle([
            (
                "FONTNAME",
                (0, 0),
                (-1, -1),
                "DejaVu"
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "DejaVu-Bold"
            ),
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                forest
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                copper
            ),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [paper, colors.white]
            ),
            (
                "ALIGN",
                (0, 0),
                (-1, -1),
                "CENTER"
            ),
            (
                "ALIGN",
                (1, 1),
                (1, -1),
                "LEFT"
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                10
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                10
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                10
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#d5d5d5")
            )
        ])
    )

    elements.append(table)

    elements.append(Spacer(1, 25))

    elements.append(
        Paragraph(
            "2. Najposjećeniji planinski masiv",
            styles["Heading2"]
        )
    )

    elements.append(Spacer(1, 8))

    if statistics["most_visited_massif"]:

        massif = escape(
            statistics["most_visited_massif"]
        )

        elements.append(
            Paragraph(
                f"Planinski masiv: {massif}",
                styles["Normal"]
            )
        )

        elements.append(
            Paragraph(
                f"Broj prelazaka: "
                f"{statistics['massif_crossings']}",
                styles["Normal"]
            )
        )

    else:

        elements.append(
            Paragraph(
                "Još nema evidentiranih prelazaka.",
                styles["Normal"]
            )
        )

    elements.append(Spacer(1, 25))

    elements.append(
        Paragraph(
            "3. Ukupan broj prelazaka",
            styles["Heading2"]
        )
    )

    elements.append(Spacer(1, 8))

    elements.append(
        Paragraph(
            f"Ukupan broj evidentiranih prelazaka: "
            f"{statistics['total_crossings']}",
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 35))

    elements.append(
        Paragraph(
            "Izvještaj je automatski generisan "
            "u okviru sistema TRAG.",
            styles["Normal"]
        )
    )

    document.build(elements)

    buffer.seek(0)

    return buffer