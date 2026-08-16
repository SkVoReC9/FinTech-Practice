from sqlalchemy.orm import Session

from src.payment.models import PaymentModel


class PaymentRepo:
    def __init__(self, db: Session):
        self.db = db

    def save(self, payment: PaymentModel) -> PaymentModel:
        self.db.add(payment)
        self.db.commit()
        self.db.refresh(payment)
        return payment

    def list_by_contract(self, contract_id: str) -> list[PaymentModel]:
        return list(
            self.db.query(PaymentModel)
            .filter(PaymentModel.contract_id == contract_id)
            .order_by(PaymentModel.id)
            .all()
        )
