from enum import Enum

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared.db import Base


class ApplicationStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    IN_CHECK = "IN_CHECK"
    SCORING = "SCORING"
    CLARIFICATION = "CLARIFICATION"
    PENDING_DOCUMENTS = "PENDING_DOCUMENTS"
    APPROVED = "APPROVED"
    DEPOSIT_LOAN = "DEPOSIT_LOAN"
    REJECTED = "REJECTED"
    REJECTED_BY_USER = "REJECTED_BY_USER"


class ClarificationType(str, Enum):
    WORK_PROOF = "WORK_PROOF"
    NDFL_2 = "NDFL_2"
    OBLIGATIONS = "OBLIGATIONS"
    COLLATERAL_EGRN = "COLLATERAL_EGRN"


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
    stage_due_at: Mapped[str | None] = mapped_column(String(64), nullable=True)
    clarification_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    clarification_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    clarification_satisfied: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    clarification_monthly_payments: Mapped[str | None] = mapped_column(String(32), nullable=True)
    clarification_obligations_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[str | None] = mapped_column(String(64), nullable=True)
    offer_snapshot: Mapped[str | None] = mapped_column(Text, nullable=True)

    status_events: Mapped[list["ApplicationStatusEventModel"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
        order_by="ApplicationStatusEventModel.at",
    )
    clarification_files: Mapped[list["ApplicationClarificationFileModel"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
    )


class ApplicationStatusEventModel(Base):
    __tablename__ = "application_status_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id"), nullable=False, index=True
    )
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    at: Mapped[str] = mapped_column(String(64), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    application: Mapped["ApplicationModel"] = relationship(back_populates="status_events")


class ApplicationClarificationFileModel(Base):
    __tablename__ = "application_clarification_files"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    original_name: Mapped[str] = mapped_column(String(256), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(512), nullable=False)
    content_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    uploaded_at: Mapped[str] = mapped_column(String(64), nullable=False)

    application: Mapped["ApplicationModel"] = relationship(back_populates="clarification_files")
