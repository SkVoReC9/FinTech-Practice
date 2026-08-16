from sqlalchemy.orm import Session

from src.contract.models import ContractModel
from src.shared.errors import NotFoundError


class ContractRepo:
    def __init__(self, db: Session):
        self.db = db

    def save(self, contract: ContractModel) -> ContractModel:
        self.db.add(contract)
        self.db.commit()
        self.db.refresh(contract)
        return contract

    def get_by_id(self, contract_id: str) -> ContractModel:
        row = self.db.get(ContractModel, contract_id)
        if row is None:
            raise NotFoundError(f"Contract {contract_id} not found", code="contract_not_found")
        return row

    def get_by_application_id(self, application_id: str) -> ContractModel | None:
        return (
            self.db.query(ContractModel)
            .filter(ContractModel.application_id == application_id)
            .one_or_none()
        )
