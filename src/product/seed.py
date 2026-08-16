import uuid

from sqlalchemy.orm import Session

from src.product.models import ProductModel, ProductType, TermUnit
from src.product.repo import ProductRepo


SEED_PRODUCTS = [
    {
        "code": "CONSUMER_CREDIT",
        "name": "Consumer Credit",
        "product_type": ProductType.CREDIT.value,
        "min_amount": "10000.00",
        "max_amount": "2000000.00",
        "min_term": 6,
        "max_term": 60,
        "term_unit": TermUnit.MONTH.value,
        "min_annual_rate": "20.0000",
        "max_annual_rate": "28.0000",
    },
    {
        "code": "MICRO_LOAN",
        "name": "Micro Loan",
        "product_type": ProductType.LOAN.value,
        "min_amount": "2000.00",
        "max_amount": "100000.00",
        "min_term": 7,
        "max_term": 60,
        "term_unit": TermUnit.DAY.value,
        "min_annual_rate": "275.0000",
        "max_annual_rate": "365.0000",
    },
]


def seed_products(db: Session) -> None:
    repo = ProductRepo(db)
    for item in SEED_PRODUCTS:
        if repo.get_by_code(item["code"]) is not None:
            continue
        repo.add(
            ProductModel(
                id=str(uuid.uuid4()),
                **item,
            )
        )
    db.commit()
