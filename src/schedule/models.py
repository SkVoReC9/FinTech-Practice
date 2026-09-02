from enum import Enum

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.db import Base


class InstallmentStatus(str, Enum):
    PENDING = "PENDING"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    OVERDUE = "OVERDUE"
    PAID = "PAID"


class ScheduleItemModel(Base):
    __tablename__ = "schedule_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    contract_id: Mapped[str] = mapped_column(String(36), ForeignKey("contracts.id"), nullable=False)
    period_number: Mapped[int] = mapped_column(nullable=False)
    payment_amount: Mapped[str] = mapped_column(String(32), nullable=False)
    principal_amount: Mapped[str] = mapped_column(String(32), nullable=False)
    interest_amount: Mapped[str] = mapped_column(String(32), nullable=False)
    remaining_balance: Mapped[str] = mapped_column(String(32), nullable=False)
    paid_amount: Mapped[str] = mapped_column(String(32), nullable=False, default="0.00")
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=InstallmentStatus.PENDING.value
    )
    due_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    fine_amount: Mapped[str] = mapped_column(String(32), nullable=False, default="0.00")
    penalty_amount: Mapped[str] = mapped_column(String(32), nullable=False, default="0.00")
    penalty_accrued_through: Mapped[str | None] = mapped_column(String(32), nullable=True)
    overdue_since: Mapped[str | None] = mapped_column(String(32), nullable=True)
