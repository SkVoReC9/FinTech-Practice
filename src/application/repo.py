from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from src.application.models import (
    ApplicationClarificationFileModel,
    ApplicationModel,
    ApplicationStatus,
    ApplicationStatusEventModel,
)
from src.shared.errors import NotFoundError


class ApplicationRepo:
    def __init__(self, db: Session):
        self.db = db

    def save(self, application: ApplicationModel) -> ApplicationModel:
        self.db.add(application)
        self.db.commit()
        self.db.refresh(application)
        return application

    def get_by_id(self, application_id: str) -> ApplicationModel:
        row = self.db.execute(
            select(ApplicationModel)
            .where(ApplicationModel.id == application_id)
            .options(
                selectinload(ApplicationModel.status_events),
                selectinload(ApplicationModel.clarification_files),
            )
        ).scalar_one_or_none()
        if row is None:
            raise NotFoundError(
                f"Application {application_id} not found",
                code="application_not_found",
            )
        return row

    def list_by_client_id(self, client_id: str) -> list[ApplicationModel]:
        rows = self.db.execute(
            select(ApplicationModel)
            .where(ApplicationModel.client_id == client_id)
            .options(
                selectinload(ApplicationModel.status_events),
                selectinload(ApplicationModel.clarification_files),
            )
            .order_by(ApplicationModel.created_at.desc())
        ).scalars().all()
        return list(rows)

    def list_due_for_conveyor(self, *, now_iso: str) -> list[ApplicationModel]:
        active = (
            ApplicationStatus.SUBMITTED.value,
            ApplicationStatus.IN_CHECK.value,
            ApplicationStatus.SCORING.value,
        )
        rows = self.db.execute(
            select(ApplicationModel).where(
                ApplicationModel.status.in_(active),
                ApplicationModel.stage_due_at.is_not(None),
                ApplicationModel.stage_due_at <= now_iso,
            )
        ).scalars().all()
        return list(rows)

    def add_status_event(
        self,
        *,
        event_id: str,
        application_id: str,
        from_status: str | None,
        to_status: str,
        note: str | None = None,
    ) -> ApplicationStatusEventModel:
        event = ApplicationStatusEventModel(
            id=event_id,
            application_id=application_id,
            from_status=from_status,
            to_status=to_status,
            at=datetime.now(UTC).isoformat(),
            note=note,
        )
        self.db.add(event)
        return event

    def add_clarification_file(
        self,
        file_row: ApplicationClarificationFileModel,
    ) -> ApplicationClarificationFileModel:
        self.db.add(file_row)
        return file_row
