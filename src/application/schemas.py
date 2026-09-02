from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from src.application.models import ApplicationStatus, CarCondition, ClarificationType, PropertyKind


class OfferSnapshotIn(BaseModel):
    """Снимок предложения банка/МФО и продукта, как видел пользователь на витрине."""

    offer_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    lender_kind: Literal["bank", "mfo"]
    lender_id: str = Field(min_length=1)
    lender_name: str = Field(min_length=1)
    rate_from: Decimal = Field(ge=0)
    rate_to: Decimal = Field(ge=0)
    amount_from: Decimal = Field(gt=0)
    amount_to: Decimal = Field(gt=0)
    term_from: int = Field(gt=0)
    term_to: int = Field(gt=0)
    term_unit: Literal["MONTH", "DAY"]
    note: str | None = None
    badge: str | None = None
    product_code: str = Field(min_length=1)
    product_type: str = Field(min_length=1)
    product_name: str = Field(min_length=1)
    product_description: str = Field(min_length=1)
    product_min_amount: Decimal = Field(gt=0)
    product_max_amount: Decimal = Field(gt=0)
    product_min_term: int = Field(gt=0)
    product_max_term: int = Field(gt=0)
    product_term_unit: Literal["MONTH", "DAY"]
    product_min_annual_rate: Decimal = Field(ge=0)
    product_max_annual_rate: Decimal = Field(ge=0)


class OfferSnapshotOut(OfferSnapshotIn):
    pass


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
    offer_snapshot: OfferSnapshotIn


class ObligationsClarificationIn(BaseModel):
    monthly_payments: Decimal = Field(ge=0)
    obligations_count: int = Field(ge=0)


class StatusEventOut(BaseModel):
    id: str
    from_status: ApplicationStatus | None = None
    to_status: ApplicationStatus
    at: str
    note: str | None = None


class ClarificationFileOut(BaseModel):
    id: str
    role: str
    original_name: str
    content_type: str | None = None
    uploaded_at: str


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
    decision_reasons_ru: list[str] = []
    documents_due_at: str | None = None
    documents_provided: bool = False
    car_condition: CarCondition | None = None
    insurance_osago: bool | None = None
    insurance_kasko: bool | None = None
    grace_period: bool | None = None
    property_amount: Decimal | None = None
    down_payment: Decimal | None = None
    property_kind: PropertyKind | None = None
    stage_due_at: str | None = None
    clarification_type: ClarificationType | None = None
    clarification_message: str | None = None
    clarification_satisfied: bool = False
    clarification_monthly_payments: Decimal | None = None
    clarification_obligations_count: int | None = None
    created_at: str | None = None
    offer_snapshot: OfferSnapshotOut | None = None
    events: list[StatusEventOut] = []
    clarification_files: list[ClarificationFileOut] = []

    model_config = {"from_attributes": True}
