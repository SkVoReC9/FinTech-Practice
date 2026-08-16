from decimal import Decimal

from pydantic import BaseModel, Field

from src.application.models import ApplicationStatus


class ApplicationCreate(BaseModel):
    client_id: str
    product_id: str
    amount: Decimal = Field(gt=0)
    term: int = Field(gt=0)


class ApplicationOut(BaseModel):
    id: str
    client_id: str
    product_id: str
    amount: Decimal
    term: int
    status: ApplicationStatus
    annual_rate: Decimal | None = None
    future_monthly: Decimal | None = None
    decision_reasons: list[str] = []

    model_config = {"from_attributes": True}
