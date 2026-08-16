from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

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
    return service.list_for_contract(contract_id)
