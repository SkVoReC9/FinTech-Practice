from enum import Enum

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.db import Base


class ApplicationStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    PENDING_DOCUMENTS = "PENDING_DOCUMENTS"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class CarCondition(str, Enum):
    NEW = "NEW"
    USED = "USED"
    ANY = "ANY"


class PropertyKind(str, Enum):
    SECONDARY = "SECONDARY"
    NEWBUILD = "NEWBUILD"


class ApplicationModel(Base):
    __tablename__ = "applications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    client_id: Mapped[str] = mapped_column(String(36), ForeignKey("clients.id"), nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    amount: Mapped[str] = mapped_column(String(32), nullable=False)
    term: Mapped[int] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default=ApplicationStatus.DRAFT.value)
    annual_rate: Mapped[str | None] = mapped_column(String(32), nullable=True)
    future_monthly: Mapped[str | None] = mapped_column(String(32), nullable=True)
    decision_reasons: Mapped[str | None] = mapped_column(Text, nullable=True)
    documents_due_at: Mapped[str | None] = mapped_column(String(64), nullable=True)
    documents_provided: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    car_condition: Mapped[str | None] = mapped_column(String(16), nullable=True)
    insurance_osago: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    insurance_kasko: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    grace_period: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    property_amount: Mapped[str | None] = mapped_column(String(32), nullable=True)
    down_payment: Mapped[str | None] = mapped_column(String(32), nullable=True)
    property_kind: Mapped[str | None] = mapped_column(String(16), nullable=True)
