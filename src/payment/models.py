from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.db import Base


class PaymentModel(Base):
    __tablename__ = "payments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    contract_id: Mapped[str] = mapped_column(String(36), ForeignKey("contracts.id"), nullable=False)
    schedule_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("schedule_items.id"), nullable=False
    )
    amount: Mapped[str] = mapped_column(String(32), nullable=False)
