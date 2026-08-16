from decimal import Decimal

from pydantic import BaseModel, Field


class ClientCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=256)
    age: int = Field(ge=0, le=150)
    income: Decimal = Field(ge=0)
    current_load: Decimal = Field(ge=0)
    credit_rating: int = Field(ge=0, le=1000)


class ClientOut(BaseModel):
    id: str
    full_name: str
    age: int
    income: Decimal
    current_load: Decimal
    credit_rating: int

    model_config = {"from_attributes": True}
