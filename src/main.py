import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from src.application.handler import router as application_router
from src.client.handler import router as client_router
from src.contract.handler import router as contract_router
from src.contract.repo import ContractRepo
from src.contract.schemas import ContractOut
from src.contract.service import ContractService
from src.payment.handler import router as payment_router
from src.product.handler import router as product_router
from src.product.seed import seed_products
from src.schedule.handler import router as schedule_router
from src.schedule.repo import ScheduleRepo
from src.schedule.service import ScheduleService
from src.shared.db import SessionLocal, get_db, init_db
from src.shared.errors import AppError, NotFoundError
from src.user.handler import router as user_router


def _cors_origins() -> list[str]:
    raw = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://localhost:80,http://localhost",
    )
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if os.getenv("TESTING") != "1":
        init_db()
        db = SessionLocal()
        try:
            seed_products(db)
        finally:
            db.close()
    yield


app = FastAPI(title="FinTech QA Practice", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(product_router)
app.include_router(client_router)
app.include_router(user_router)
app.include_router(application_router)
app.include_router(contract_router)
app.include_router(schedule_router)
app.include_router(payment_router)


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/applications/{application_id}/contract", response_model=ContractOut)
def get_contract_by_application(
    application_id: str,
    db: Session = Depends(get_db),
) -> ContractOut:
    repo = ContractRepo(db)
    contract = repo.get_by_application_id(application_id)
    if contract is None:
        raise NotFoundError(
            f"Contract for application {application_id} not found",
            code="contract_not_found",
        )
    return ContractService(repo, ScheduleService(ScheduleRepo(db))).get(contract.id)
