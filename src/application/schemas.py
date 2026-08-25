from decimal import Decimal

from pydantic import BaseModel, Field

from src.application.models import ApplicationStatus, CarCondition, PropertyKind


class ApplicationCreate(BaseModel):
    client_id: str
    product_id: str
    amount: Decimal = Field(gt=0)
    term: int = Field(gt=0)
    car_condition: CarCondition | None = None
    insurance_osago: bool | None = None
    insurance_kasko: bool | None = None
    grace_period: bool | None = None
    property_amount: Decimal | None = Field(default=None, gt=0)
    down_payment: Decimal | None = Field(default=None, gt=0)
    property_kind: PropertyKind | None = None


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
    documents_due_at: str | None = None
    documents_provided: bool = False
    car_condition: CarCondition | None = None
    insurance_osago: bool | None = None
    insurance_kasko: bool | None = None
    grace_period: bool | None = None
    property_amount: Decimal | None = None
    down_payment: Decimal | None = None
    property_kind: PropertyKind | None = None

    model_config = {"from_attributes": True}
