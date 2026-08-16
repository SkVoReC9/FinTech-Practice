from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.db import Base


class ClientModel(Base):
    __tablename__ = "clients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(256), nullable=False)
    age: Mapped[int] = mapped_column(nullable=False)
    income: Mapped[str] = mapped_column(String(32), nullable=False)
    current_load: Mapped[str] = mapped_column(String(32), nullable=False)
    credit_rating: Mapped[int] = mapped_column(nullable=False)
