from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RecordBase(BaseModel):
    amount: float = Field(gt=0)
    type: str
    category: str
    date: date
    description: Optional[str] = None

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        if v not in ("income", "expense"):
            raise ValueError("Type must be either 'income' or 'expense'")
        return v


class RecordCreate(RecordBase):
    pass


class RecordUpdate(BaseModel):
    amount: Optional[float] = None
    type: Optional[str] = None
    category: Optional[str] = None
    date: Optional[date] = None
    description: Optional[str] = None


class RecordResponse(RecordBase):
    id: int
    user_id: int

    model_config = ConfigDict(from_attributes=True)
