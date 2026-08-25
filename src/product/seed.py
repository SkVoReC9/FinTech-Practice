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
    {
        "code": "CREDIT_CARD",
        "name": "Credit Card",
        "product_type": ProductType.CARD.value,
        "min_amount": "10000.00",
        "max_amount": "500000.00",
        "min_term": 240,
        "max_term": 240,
        "term_unit": TermUnit.MONTH.value,
        "min_annual_rate": "34.0000",
        "max_annual_rate": "45.0000",
    },
    {
        "code": "IPOTEKA",
        "name": "Ipoteka",
        "product_type": ProductType.IPOTEKA.value,
        "min_amount": "500000.00",
        "max_amount": "30000000.00",
        "min_term": 12,
        "max_term": 360,
        "term_unit": TermUnit.MONTH.value,
        "min_annual_rate": "8.0000",
        "max_annual_rate": "20.0000",
    },
    {
        "code": "AUTOCREDIT",
        "name": "Autocredit",
        "product_type": ProductType.AUTOCREDIT.value,
        "min_amount": "250000.00",
        "max_amount": "8000000.00",
        "min_term": 12,
        "max_term": 96,
        "term_unit": TermUnit.MONTH.value,
        "min_annual_rate": "10.0000",
        "max_annual_rate": "25.0000",
    },
]


def seed_products(db: Session) -> None:
    repo = ProductRepo(db)
    for item in SEED_PRODUCTS:
        existing = repo.get_by_code(item["code"])
        if existing is not None:
            existing.name = item["name"]
            existing.product_type = item["product_type"]
            existing.min_amount = item["min_amount"]
            existing.max_amount = item["max_amount"]
            existing.min_term = item["min_term"]
            existing.max_term = item["max_term"]
            existing.term_unit = item["term_unit"]
            existing.min_annual_rate = item["min_annual_rate"]
            existing.max_annual_rate = item["max_annual_rate"]
            continue
        repo.add(
            ProductModel(
                id=str(uuid.uuid4()),
                **item,
            )
        )
    db.commit()
