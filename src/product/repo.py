from sqlalchemy.orm import Session

from src.product.models import ProductModel
from src.shared.errors import NotFoundError


class ProductRepo:
    def __init__(self, db: Session):
        self.db = db

    def list_all(self) -> list[ProductModel]:
        return list(self.db.query(ProductModel).order_by(ProductModel.code).all())

    def get_by_id(self, product_id: str) -> ProductModel:
        row = self.db.get(ProductModel, product_id)
        if row is None:
            raise NotFoundError(f"Product {product_id} not found", code="product_not_found")
        return row

    def get_by_code(self, code: str) -> ProductModel | None:
        return self.db.query(ProductModel).filter(ProductModel.code == code).one_or_none()

    def add(self, product: ProductModel) -> ProductModel:
        self.db.add(product)
        self.db.flush()
        return product
