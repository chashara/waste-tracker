from datetime import date, datetime
from typing import Literal, Optional, get_args

from pydantic import BaseModel, ConfigDict, Field, field_validator

Unit = Literal["kg", "g", "pcs"]
Reason = Literal["spoilage", "trimming", "overproduction", "plate_waste", "other"]
REASONS = list(get_args(Reason))  # the old fixed list: still accepted so older entries stay valid

# The reasons offered in the dropdown. Staff can add more (stored in the custom_reasons table).
DEFAULT_REASONS = ["expired", "old", "other"]


def clean_reason(value: str) -> str:
    return " ".join(value.split())


class ReasonCreate(BaseModel):
    name: str = Field(min_length=1, max_length=30)

    @field_validator("name")
    @classmethod
    def tidy(cls, value: str) -> str:
        value = clean_reason(value)
        if not value:
            raise ValueError("Reason can't be empty")
        return value


class ReasonOut(BaseModel):
    name: str


class RestaurantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class IngredientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    price_per_kg: float
    grams_per_piece: Optional[float] = None


class WasteEntryCreate(BaseModel):
    restaurant_id: int
    ingredient_id: int
    amount: float = Field(gt=0, le=1_000_000)
    unit: Unit = "kg"
    reason: str = Field(min_length=1, max_length=30)
    note: Optional[str] = Field(default=None, max_length=200)
    waste_date: Optional[date] = None  # defaults to today

    @field_validator("reason")
    @classmethod
    def tidy_reason(cls, value: str) -> str:
        value = clean_reason(value)
        if not value:
            raise ValueError("Reason can't be empty")
        return value


class WasteEntryOut(BaseModel):
    id: int
    restaurant_id: int
    restaurant_name: str
    ingredient_id: int
    ingredient_name: str
    category: str
    quantity_kg: float
    price_per_kg: float
    cost: float
    reason: str
    note: Optional[str] = None
    waste_date: date
    created_at: datetime