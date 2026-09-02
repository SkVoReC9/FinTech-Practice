from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.client.repo import ClientRepo
from src.client.service import ClientService
from src.contract.repo import ContractRepo
from src.contract.service import ContractService
from src.payment.repo import PaymentRepo
from src.payment.schemas import (
    EarlyRepaymentIn,
    EarlyRepaymentOut,
    EarlyRepaymentQuoteOut,
    PaymentCreate,
    PaymentFromBalanceIn,
    PaymentOut,
)
from src.payment.service import PaymentService
from src.schedule.repo import ScheduleRepo
from src.schedule.service import ScheduleService
from src.shared.db import get_db
from src.shared.errors import ConflictError
from src.user.repo import UserRepo
from src.user.service import UserService

router = APIRouter(tags=["payments"])


def get_payment_service(db: Session = Depends(get_db)) -> PaymentService:
    schedule_service = ScheduleService(ScheduleRepo(db))
    contract_service = ContractService(ContractRepo(db), schedule_service)
    return PaymentService(PaymentRepo(db), schedule_service, contract_service)


def get_user_service(db: Session = Depends(get_db)) -> UserService:
    return UserService(UserRepo(db), ClientService(ClientRepo(db)))


@router.post("/contracts/{contract_id}/payments", response_model=PaymentOut, status_code=201)
def create_payment(
    contract_id: str,
    payload: PaymentCreate,
    service: PaymentService = Depends(get_payment_service),
) -> PaymentOut:
    return service.pay(contract_id, payload.amount)


@router.post(
    "/contracts/{contract_id}/payments/from-balance",
    response_model=PaymentOut,
    status_code=201,
)
def create_payment_from_balance(
    contract_id: str,
    payload: PaymentFromBalanceIn,
    payment_service: PaymentService = Depends(get_payment_service),
    user_service: UserService = Depends(get_user_service),
    db: Session = Depends(get_db),
) -> PaymentOut:
    contract = ContractService(
        ContractRepo(db),
        ScheduleService(ScheduleRepo(db)),
    ).get_entity(contract_id)
    user = user_service.get_entity(payload.user_id)
    if user.client_id != contract.client_id:
        raise ConflictError(
            "User does not own this contract",
            code="contract_owner_mismatch",
        )
    user_service.debit_payment_balance(payload.user_id, payload.amount)
    return payment_service.pay(contract_id, payload.amount)


@router.get(
    "/contracts/{contract_id}/early-repayment/quote",
    response_model=EarlyRepaymentQuoteOut,
)
def early_repayment_quote(
    contract_id: str,
    as_of: str | None = None,
    service: PaymentService = Depends(get_payment_service),
) -> EarlyRepaymentQuoteOut:
    parsed = date.fromisoformat(as_of) if as_of else None
    return service.early_repayment_quote(contract_id, as_of=parsed)


@router.post(
    "/contracts/{contract_id}/early-repayment",
    response_model=EarlyRepaymentOut,
    status_code=201,
)
def early_repayment_from_balance(
    contract_id: str,
    payload: EarlyRepaymentIn,
    payment_service: PaymentService = Depends(get_payment_service),
    user_service: UserService = Depends(get_user_service),
    db: Session = Depends(get_db),
) -> EarlyRepaymentOut:
    contract = ContractService(
        ContractRepo(db),
        ScheduleService(ScheduleRepo(db)),
    ).get_entity(contract_id)
    user = user_service.get_entity(payload.user_id)
    if user.client_id != contract.client_id:
        raise ConflictError(
            "User does not own this contract",
            code="contract_owner_mismatch",
        )
    user_service.debit_payment_balance(payload.user_id, payload.amount)
    return payment_service.early_repay(
        contract_id, payload.amount, as_of=payload.as_of
    )
