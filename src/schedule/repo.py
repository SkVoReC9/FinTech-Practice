from sqlalchemy.orm import Session

from src.schedule.models import ScheduleItemModel
from src.shared.errors import NotFoundError


class ScheduleRepo:
    def __init__(self, db: Session):
        self.db = db

    def add_many(self, items: list[ScheduleItemModel]) -> list[ScheduleItemModel]:
        self.db.add_all(items)
        self.db.commit()
        for item in items:
            self.db.refresh(item)
        return items

    def list_by_contract(self, contract_id: str) -> list[ScheduleItemModel]:
        return list(
            self.db.query(ScheduleItemModel)
            .filter(ScheduleItemModel.contract_id == contract_id)
            .order_by(ScheduleItemModel.period_number)
            .all()
        )

    def get_by_id(self, item_id: str) -> ScheduleItemModel:
        row = self.db.get(ScheduleItemModel, item_id)
        if row is None:
            raise NotFoundError(f"Schedule item {item_id} not found", code="schedule_item_not_found")
        return row

    def save(self, item: ScheduleItemModel) -> ScheduleItemModel:
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def next_open_item(self, contract_id: str) -> ScheduleItemModel | None:
        return (
            self.db.query(ScheduleItemModel)
            .filter(
                ScheduleItemModel.contract_id == contract_id,
                ScheduleItemModel.status != "PAID",
            )
            .order_by(ScheduleItemModel.period_number)
            .first()
        )

    def delete_open_items(self, contract_id: str) -> None:
        self.db.query(ScheduleItemModel).filter(
            ScheduleItemModel.contract_id == contract_id,
            ScheduleItemModel.status != "PAID",
        ).delete(synchronize_session=False)
        self.db.commit()
