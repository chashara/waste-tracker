import csv
import io
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from .. import models
from ..auth import require_admin
from ..database import get_db
from ..pdf_report import build_pdf

router = APIRouter(prefix="/api/export", tags=["export"], dependencies=[Depends(require_admin)])

HEADER = ["date", "restaurant", "ingredient", "category", "kg", "price_per_kg", "cost", "entries", "reasons", "notes"]


def number(value: float) -> str:
    # Finnish Excel expects a decimal comma
    return str(round(value, 3)).replace(".", ",")


def safe_text(value: Optional[str]) -> str:
    # A cell starting with = + - @ can run as a formula when opened in Excel
    text = value or ""
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


def merged_rows(db: Session, restaurant_id: Optional[int], date_from: Optional[date], date_to: Optional[date]):
    """One row per day, restaurant, ingredient and price. Entries that match are added together.

    (The price is part of the key so a price change in the middle of a day keeps its cost right.)
    """
    query = (
        select(models.WasteEntry)
        .options(joinedload(models.WasteEntry.restaurant), joinedload(models.WasteEntry.ingredient))
        .order_by(models.WasteEntry.waste_date, models.WasteEntry.id)
    )
    if restaurant_id is not None:
        query = query.where(models.WasteEntry.restaurant_id == restaurant_id)
    if date_from is not None:
        query = query.where(models.WasteEntry.waste_date >= date_from)
    if date_to is not None:
        query = query.where(models.WasteEntry.waste_date <= date_to)

    groups: dict = {}
    for e in db.scalars(query).all():
        key = (e.waste_date, e.restaurant_id, e.ingredient_id, e.price_per_kg)
        group = groups.setdefault(
            key,
            {
                "date": e.waste_date,
                "restaurant": e.restaurant.name,
                "ingredient": e.ingredient.name,
                "category": e.ingredient.category,
                "price_per_kg": e.price_per_kg,
                "kg": 0.0,
                "cost": 0.0,
                "count": 0,
                "reasons": [],
                "notes": [],
            },
        )
        group["kg"] += e.quantity_kg
        group["cost"] += e.quantity_kg * e.price_per_kg
        group["count"] += 1
        if e.reason not in group["reasons"]:
            group["reasons"].append(e.reason)
        note = (e.note or "").strip()
        if note and note not in group["notes"]:
            group["notes"].append(note)
    return list(groups.values())


@router.get("/waste.csv")
def export_waste(
    restaurant_id: Optional[int] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")  # semicolon: Finnish Excel opens it in columns
    writer.writerow(HEADER)
    for g in merged_rows(db, restaurant_id, date_from, date_to):
        writer.writerow(
            [
                g["date"].isoformat(),
                g["restaurant"],
                g["ingredient"],
                g["category"],
                number(g["kg"]),
                number(g["price_per_kg"]),
                number(g["cost"]),
                g["count"],
                safe_text(", ".join(g["reasons"])),
                safe_text(" | ".join(g["notes"])),
            ]
        )

    # utf-8-sig adds a BOM so Excel shows ä and ö correctly
    body = buffer.getvalue().encode("utf-8-sig")
    return Response(
        content=body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="waste-export.csv"'},
    )


@router.get("/waste.pdf")
def export_waste_pdf(
    restaurant_id: Optional[int] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    restaurant = db.get(models.Restaurant, restaurant_id) if restaurant_id is not None else None
    pdf = build_pdf(
        merged_rows(db, restaurant_id, date_from, date_to),
        restaurant_name=restaurant.name if restaurant else None,
        date_from=date_from,
        date_to=date_to,
    )
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="waste-report.pdf"'},
    )