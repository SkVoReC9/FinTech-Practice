from sqlalchemy.orm import Session

from src.application.models import ApplicationModel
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
        row = self.db.get(ApplicationModel, application_id)
        if row is None:
            raise NotFoundError(
                f"Application {application_id} not found",
                code="application_not_found",
            )
        return row
