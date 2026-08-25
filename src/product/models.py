from enum import Enum

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.db import Base


class ProductType(str, Enum):
    CREDIT = "CREDIT"
    LOAN = "LOAN"
    CARD = "CARD"
    IPOTEKA = "IPOTEKA"
    AUTOCREDIT = "AUTOCREDIT"


class TermUnit(str, Enum):
    MONTH = "MONTH"
    DAY = "DAY"


class ProductModel(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    product_type: Mapped[str] = mapped_column(String(16), nullable=False)
    min_amount: Mapped[str] = mapped_column(String(32), nullable=False)
    max_amount: Mapped[str] = mapped_column(String(32), nullable=False)
    min_term: Mapped[int] = mapped_column(nullable=False)
    max_term: Mapped[int] = mapped_column(nullable=False)
    term_unit: Mapped[str] = mapped_column(String(16), nullable=False)
    min_annual_rate: Mapped[str] = mapped_column(String(32), nullable=False)
    max_annual_rate: Mapped[str] = mapped_column(String(32), nullable=False)
