from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.contract.repo import ContractRepo
from src.contract.schemas import ContractOut
from src.contract.service import ContractService
from src.schedule.repo import ScheduleRepo
from src.schedule.service import ScheduleService
from src.shared.db import get_db

router = APIRouter(prefix="/contracts", tags=["contracts"])


def get_contract_service(db: Session = Depends(get_db)) -> ContractService:
    return ContractService(ContractRepo(db), ScheduleService(ScheduleRepo(db)))


@router.get("/{contract_id}", response_model=ContractOut)
def get_contract(
    contract_id: str,
    service: ContractService = Depends(get_contract_service),
) -> ContractOut:
    return service.get(contract_id)
