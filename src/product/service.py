from decimal import Decimal

from src.product.models import ProductModel, ProductType, TermUnit
from src.product.repo import ProductRepo
from src.product.schemas import ProductOut
from src.shared.decimal_utils import money, rate, to_decimal


class ProductService:
    def __init__(self, repo: ProductRepo):
        self.repo = repo

    def list_products(self) -> list[ProductOut]:
        return [self._to_out(p) for p in self.repo.list_all()]

    def get_product(self, product_id: str) -> ProductOut:
        return self._to_out(self.repo.get_by_id(product_id))

    def get_entity(self, product_id: str) -> ProductModel:
        return self.repo.get_by_id(product_id)

    def validate_amount_and_term(
        self,
        product: ProductModel,
        amount: Decimal,
        term: int,
    ) -> None:
        from src.shared.errors import ValidationAppError

        amount = money(amount)
        min_amount = money(product.min_amount)
        max_amount = money(product.max_amount)
        if amount < min_amount or amount > max_amount:
            raise ValidationAppError(
                f"Amount must be between {min_amount} and {max_amount}",
                code="amount_out_of_range",
            )
        if term < product.min_term or term > product.max_term:
            raise ValidationAppError(
                f"Term must be between {product.min_term} and {product.max_term} "
                f"{product.term_unit.lower()}s",
                code="term_out_of_range",
            )

    @staticmethod
    def _to_out(product: ProductModel) -> ProductOut:
        return ProductOut(
            id=product.id,
            code=product.code,
            name=product.name,
            product_type=ProductType(product.product_type),
            min_amount=to_decimal(product.min_amount),
            max_amount=to_decimal(product.max_amount),
            min_term=product.min_term,
            max_term=product.max_term,
            term_unit=TermUnit(product.term_unit),
            min_annual_rate=rate(product.min_annual_rate),
            max_annual_rate=rate(product.max_annual_rate),
        )
