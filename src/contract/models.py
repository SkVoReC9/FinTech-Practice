from enum import Enum

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.db import Base


class ContractStatus(str, Enum):
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"


class ContractModel(Base):
    __tablename__ = "contracts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    application_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("applications.id"), unique=True, nullable=False
    )
    client_id: Mapped[str] = mapped_column(String(36), ForeignKey("clients.id"), nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    amount: Mapped[str] = mapped_column(String(32), nullable=False)
    term: Mapped[int] = mapped_column(nullable=False)
    term_unit: Mapped[str] = mapped_column(String(16), nullable=False)
    annual_rate: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=ContractStatus.ACTIVE.value)
    created_at: Mapped[str | None] = mapped_column(String(64), nullable=True)
    remaining_principal: Mapped[str] = mapped_column(String(32), nullable=False, default="0.00")
    unpaid_interest: Mapped[str] = mapped_column(String(32), nullable=False, default="0.00")
    last_payment_at: Mapped[str | None] = mapped_column(String(32), nullable=True)
