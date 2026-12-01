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

router = APIRouter(prefix="/api/export", tags=["export"], dependencies=[Depends(require_admin)])

HEADER = ["date", "restaurant", "ingredient", "category", "kg", "price_per_kg", "cost", "reason", "note"]


def number(value: float) -> str:
    # Finnish Excel expects a decimal comma
    return str(round(value, 3)).replace(".", ",")


def safe_text(value: Optional[str]) -> str:
    # A cell starting with = + - @ can run as a formula when opened in Excel
    text = value or ""
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


@router.get("/waste.csv")
def export_waste(
    restaurant_id: Optional[int] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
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

    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")  # semicolon: Finnish Excel opens it in columns
    writer.writerow(HEADER)
    for e in db.scalars(query).all():
        writer.writerow(
            [
                e.waste_date.isoformat(),
                e.restaurant.name,
                e.ingredient.name,
                e.ingredient.category,
                number(e.quantity_kg),
                number(e.price_per_kg),
                number(e.quantity_kg * e.price_per_kg),
                e.reason,
                safe_text(e.note),
            ]
        )

    # utf-8-sig adds a BOM so Excel shows ä and ö correctly
    body = buffer.getvalue().encode("utf-8-sig")
    return Response(
        content=body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="waste-export.csv"'},
    )