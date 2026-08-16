from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.contract.repo import ContractRepo
from src.contract.service import ContractService
from src.payment.repo import PaymentRepo
from src.payment.schemas import PaymentCreate, PaymentOut
from src.payment.service import PaymentService
from src.schedule.repo import ScheduleRepo
from src.schedule.service import ScheduleService
from src.shared.db import get_db

router = APIRouter(tags=["payments"])


def get_payment_service(db: Session = Depends(get_db)) -> PaymentService:
    schedule_service = ScheduleService(ScheduleRepo(db))
    contract_service = ContractService(ContractRepo(db), schedule_service)
    return PaymentService(PaymentRepo(db), schedule_service, contract_service)


@router.post("/contracts/{contract_id}/payments", response_model=PaymentOut, status_code=201)
def create_payment(
    contract_id: str,
    payload: PaymentCreate,
    service: PaymentService = Depends(get_payment_service),
) -> PaymentOut:
    return service.pay(contract_id, payload.amount)
