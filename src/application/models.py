from enum import Enum

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.db import Base


class ApplicationStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ApplicationModel(Base):
    __tablename__ = "applications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    client_id: Mapped[str] = mapped_column(String(36), ForeignKey("clients.id"), nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    amount: Mapped[str] = mapped_column(String(32), nullable=False)
    term: Mapped[int] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=ApplicationStatus.DRAFT.value)
    annual_rate: Mapped[str | None] = mapped_column(String(32), nullable=True)
    future_monthly: Mapped[str | None] = mapped_column(String(32), nullable=True)
    decision_reasons: Mapped[str | None] = mapped_column(Text, nullable=True)
