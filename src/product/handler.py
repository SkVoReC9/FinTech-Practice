from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.product.repo import ProductRepo
from src.product.schemas import ProductOut
from src.product.service import ProductService
from src.shared.db import get_db

router = APIRouter(prefix="/products", tags=["products"])


def get_product_service(db: Session = Depends(get_db)) -> ProductService:
    return ProductService(ProductRepo(db))


@router.get("", response_model=list[ProductOut])
def list_products(service: ProductService = Depends(get_product_service)) -> list[ProductOut]:
    return service.list_products()


@router.get("/{product_id}", response_model=ProductOut)
def get_product(
    product_id: str,
    service: ProductService = Depends(get_product_service),
) -> ProductOut:
    return service.get_product(product_id)
