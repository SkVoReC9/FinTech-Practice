from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.db import Base


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    email: Mapped[str] = mapped_column(String(256), unique=True, nullable=False)
    secret_code_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    full_name: Mapped[str] = mapped_column(String(256), nullable=False)
    age: Mapped[int] = mapped_column(nullable=False)
    income: Mapped[str] = mapped_column(String(32), nullable=False)
    obligations: Mapped[str] = mapped_column(String(32), nullable=False)
    balance: Mapped[str] = mapped_column(String(32), nullable=False, default="0.00")
    payment_balance: Mapped[str] = mapped_column(String(32), nullable=False, default="0.00")
    client_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("clients.id"), unique=True, nullable=False
    )
    created_at: Mapped[str | None] = mapped_column(String(64), nullable=True)
