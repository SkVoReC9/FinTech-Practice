from decimal import Decimal

from pydantic import BaseModel

from src.product.models import ProductType, TermUnit


class ProductOut(BaseModel):
    id: str
    code: str
    name: str
    product_type: ProductType
    min_amount: Decimal
    max_amount: Decimal
    min_term: int
    max_term: int
    term_unit: TermUnit
    min_annual_rate: Decimal
    max_annual_rate: Decimal

    model_config = {"from_attributes": True}
