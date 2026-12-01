from typing import Optional

from pydantic import BaseModel, Field, field_validator


def _clean(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    value = " ".join(value.split())
    if not value:
        raise ValueError("can't be empty")
    return value


class IngredientCreate(BaseModel):
    name: str = Field(max_length=100)
    category: str = Field(default="Other", max_length=50)
    price_per_kg: float = Field(gt=0, le=10000)
    grams_per_piece: Optional[float] = Field(default=None, gt=0, le=5000)

    _clean_text = field_validator("name", "category")(_clean)


class IngredientUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=100)
    category: Optional[str] = Field(default=None, max_length=50)
    price_per_kg: Optional[float] = Field(default=None, gt=0, le=10000)
    grams_per_piece: Optional[float] = Field(default=None, gt=0, le=5000)

    _clean_text = field_validator("name", "category")(_clean)