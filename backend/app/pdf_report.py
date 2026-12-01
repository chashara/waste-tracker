"""Builds the PDF waste report with reportlab. Takes the merged rows from the export router."""
import io
from collections import defaultdict
from datetime import date
from xml.sax.saxutils import escape
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

TEAL = colors.HexColor("#448699")
INK = colors.HexColor("#1b2a30")
MUTED = colors.HexColor("#62747b")
LINE = colors.HexColor("#d9e2e6")
SOFT = colors.HexColor("#f2f5f6")

REASON_LABELS = {
    "expired": "Expired",
    "old": "Old",
    "other": "Other",
    "spoilage": "Spoilage",
    "trimming": "Trimming",
    "overproduction": "Overproduction",
    "plate_waste": "Plate waste",
}


def money(value: float) -> str:
    return f"{value:,.2f}".replace(",", " ").replace(".", ",") + " €"


def kilos(value: float) -> str:
    return f"{value:,.2f}".replace(",", " ").replace(".", ",") + " kg"


def fi_date(value: date) -> str:
    return f"{value.day}.{value.month}.{value.year}"


def period_text(rows, date_from: Optional[date], date_to: Optional[date]) -> str:
    start = date_from or (min(r["date"] for r in rows) if rows else None)
    end = date_to or (max(r["date"] for r in rows) if rows else None)
    if start and end:
        return f"{fi_date(start)} – {fi_date(end)}"
    return "All dates"


def _table(data, col_widths, align_right=(), header=True, zebra=True):
    table = Table(data, colWidths=col_widths, repeatRows=1 if header else 0, hAlign="LEFT")
    style = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (-1, -1), INK),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, LINE),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), TEAL),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]
    if zebra:
        for i in range(2 if header else 1, len(data), 2):
            style.append(("BACKGROUND", (0, i), (-1, i), SOFT))
    for col in align_right:
        style.append(("ALIGN", (col, 0), (col, -1), "RIGHT"))
    table.setStyle(TableStyle(style))
    return table


def build_pdf(rows, restaurant_name: Optional[str], date_from: Optional[date], date_to: Optional[date]) -> bytes:
    styles = getSampleStyleSheet()
    title = ParagraphStyle("Title", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, textColor=INK, alignment=0, spaceAfter=2)
    meta = ParagraphStyle("Meta", parent=styles["Normal"], fontSize=10, textColor=MUTED, leading=14)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=INK, spaceBefore=14, spaceAfter=6)
    cell = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=8.5, leading=10.5, textColor=INK)

    total_cost = sum(r["cost"] for r in rows)
    total_kg = sum(r["kg"] for r in rows)
    entries = sum(r["count"] for r in rows)

    story = [
        Paragraph("Waste report", title),
        Paragraph(
            f"<b>Restaurant:</b> {restaurant_name or 'All restaurants'} &nbsp;&nbsp; "
            f"<b>Period:</b> {period_text(rows, date_from, date_to)} &nbsp;&nbsp; "
            f"<b>Created:</b> {fi_date(date.today())}",
            meta,
        ),
        Spacer(1, 8),
    ]

    # Summary tiles
    tiles = Table(
        [[money(total_cost), kilos(total_kg), str(entries)], ["Total waste cost", "Total weight", "Entries"]],
        colWidths=[60 * mm, 60 * mm, 40 * mm],
        hAlign="LEFT",
    )
    tiles.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 16),
                ("LEADING", (0, 0), (-1, 0), 20),
                ("LEADING", (0, 1), (-1, 1), 11),
                ("FONTSIZE", (0, 1), (-1, 1), 9),
                ("TEXTCOLOR", (0, 0), (-1, 0), INK),
                ("TEXTCOLOR", (0, 1), (-1, 1), MUTED),
                ("LINEBELOW", (0, 1), (-1, 1), 0.5, TEAL),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
                ("TOPPADDING", (0, 1), (-1, 1), 0),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 6),
            ]
        )
    )
    story.append(tiles)

    if not rows:
        story += [Spacer(1, 16), Paragraph("No waste entries were found for this period.", styles["Normal"])]
    else:
        # By restaurant (only useful when more than one restaurant is included)
        per_restaurant = defaultdict(lambda: [0.0, 0.0])
        for r in rows:
            per_restaurant[r["restaurant"]][0] += r["kg"]
            per_restaurant[r["restaurant"]][1] += r["cost"]
        if len(per_restaurant) > 1:
            story.append(Paragraph("By restaurant", h2))
            data = [["Restaurant", "Weight", "Waste cost", "Share"]]
            for name, (kg, cost) in sorted(per_restaurant.items(), key=lambda kv: -kv[1][1]):
                share = f"{cost / total_cost * 100:.1f} %".replace(".", ",") if total_cost else "-"
                data.append([name, kilos(kg), money(cost), share])
            story.append(_table(data, [70 * mm, 40 * mm, 40 * mm, 25 * mm], align_right=(1, 2, 3)))

        # Top ingredients by cost
        per_ingredient = defaultdict(lambda: [0.0, 0.0])
        for r in rows:
            per_ingredient[r["ingredient"]][0] += r["kg"]
            per_ingredient[r["ingredient"]][1] += r["cost"]
        story.append(Paragraph("Most expensive waste by ingredient (top 10)", h2))
        data = [["Ingredient", "Weight", "Waste cost"]]
        for name, (kg, cost) in sorted(per_ingredient.items(), key=lambda kv: -kv[1][1])[:10]:
            data.append([name, kilos(kg), money(cost)])
        story.append(_table(data, [70 * mm, 40 * mm, 40 * mm], align_right=(1, 2)))

        # Detail rows, same merging as the CSV
        story.append(Paragraph("Details", h2))
        data = [["Date", "Restaurant", "Ingredient", "Weight", "€/kg", "Cost", "Reason"]]
        for r in rows:
            reasons = ", ".join(escape(REASON_LABELS.get(x, x)) for x in r["reasons"])
            data.append(
                [
                    fi_date(r["date"]),
                    Paragraph(r["restaurant"], cell),
                    Paragraph(r["ingredient"], cell),
                    kilos(r["kg"]),
                    f"{r['price_per_kg']:.2f}".replace(".", ","),
                    money(r["cost"]),
                    Paragraph(reasons, cell),
                ]
            )
        story.append(_table(data, [24 * mm, 36 * mm, 56 * mm, 28 * mm, 20 * mm, 28 * mm, 70 * mm], align_right=(3, 4, 5)))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(15 * mm, 8 * mm, "Waste report")
        canvas.drawRightString(landscape(A4)[0] - 15 * mm, 8 * mm, f"Page {doc.page}")
        canvas.restoreState()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
        title="Waste report",
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()