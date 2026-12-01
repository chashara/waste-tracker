from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import require_admin
from ..database import get_db
from ..schemas_ingredients import IngredientCreate, IngredientUpdate

router = APIRouter(prefix="/api/ingredients", tags=["ingredients"])


def find_by_name(db: Session, name: str, exclude_id: Optional[int] = None):
    query = select(models.Ingredient).where(func.lower(models.Ingredient.name) == name.lower())
    if exclude_id is not None:
        query = query.where(models.Ingredient.id != exclude_id)
    return db.scalars(query).first()


@router.get("", response_model=list[schemas.IngredientOut])
def list_ingredients(search: Optional[str] = None, db: Session = Depends(get_db)):
    query = select(models.Ingredient).order_by(models.Ingredient.name)
    if search:
        query = query.where(models.Ingredient.name.ilike(f"%{search}%"))
    return db.scalars(query).all()


@router.post("", response_model=schemas.IngredientOut, status_code=201, dependencies=[Depends(require_admin)])
def create_ingredient(payload: IngredientCreate, db: Session = Depends(get_db)):
    if find_by_name(db, payload.name):
        raise HTTPException(status_code=409, detail=f'"{payload.name}" already exists.')

    ingredient = models.Ingredient(
        name=payload.name,
        category=payload.category,
        price_per_kg=payload.price_per_kg,
        grams_per_piece=payload.grams_per_piece,
    )
    db.add(ingredient)
    db.commit()
    db.refresh(ingredient)
    return ingredient


@router.patch("/{ingredient_id}", response_model=schemas.IngredientOut, dependencies=[Depends(require_admin)])
def update_ingredient(ingredient_id: int, payload: IngredientUpdate, db: Session = Depends(get_db)):
    ingredient = db.get(models.Ingredient, ingredient_id)
    if ingredient is None:
        raise HTTPException(status_code=404, detail="Ingredient not found")

    changes = payload.model_dump(exclude_unset=True)
    # name, category and price can't be set to null; only grams_per_piece can be cleared
    for field in ("name", "category", "price_per_kg"):
        if field in changes and changes[field] is None:
            raise HTTPException(status_code=422, detail=f"{field} can't be empty.")

    if "name" in changes and find_by_name(db, changes["name"], exclude_id=ingredient_id):
        raise HTTPException(status_code=409, detail=f'"{changes["name"]}" already exists.')

    # Old waste entries keep the price they were saved with, so this only affects new entries
    for field, value in changes.items():
        setattr(ingredient, field, value)
    db.commit()
    db.refresh(ingredient)
    return ingredient


@router.delete("/{ingredient_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_ingredient(ingredient_id: int, db: Session = Depends(get_db)):
    ingredient = db.get(models.Ingredient, ingredient_id)
    if ingredient is None:
        raise HTTPException(status_code=404, detail="Ingredient not found")

    used = db.scalar(
        select(func.count(models.WasteEntry.id)).where(models.WasteEntry.ingredient_id == ingredient_id)
    )
    if used:
        raise HTTPException(
            status_code=409,
            detail=f"{ingredient.name} has {used} waste entries, so it can't be deleted. Edit it instead.",
        )

    db.delete(ingredient)
    db.commit()