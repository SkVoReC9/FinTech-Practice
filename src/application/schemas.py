from decimal import Decimal

from pydantic import BaseModel, Field

from src.application.models import ApplicationStatus, CarCondition, ClarificationType, PropertyKind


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
    events: list[StatusEventOut] = []
    clarification_files: list[ClarificationFileOut] = []

    model_config = {"from_attributes": True}
