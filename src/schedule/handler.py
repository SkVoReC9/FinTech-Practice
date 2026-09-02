from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.schedule.overdue import process_contract_overdue
from src.schedule.repo import ScheduleRepo
from src.schedule.schemas import ScheduleItemOut
from src.schedule.service import ScheduleService
from src.shared.db import get_db

router = APIRouter(tags=["schedule"])


def get_schedule_service(db: Session = Depends(get_db)) -> ScheduleService:
    return ScheduleService(ScheduleRepo(db))


@router.get("/contracts/{contract_id}/schedule", response_model=list[ScheduleItemOut])
def get_schedule(
    contract_id: str,
    service: ScheduleService = Depends(get_schedule_service),
) -> list[ScheduleItemOut]:
    for item in service.repo.list_by_contract(contract_id):
        service.accrue_overdue_charges(item)
    return service.list_for_contract(contract_id)


@router.post("/contracts/{contract_id}/overdue/process")
def process_overdue(
    contract_id: str,
    as_of: date | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict:
    """QA: accrue fine/peni and auto-debit payment_balance (may go negative)."""
    count = process_contract_overdue(contract_id, today=as_of, db=db)
    return {"processed": count}
