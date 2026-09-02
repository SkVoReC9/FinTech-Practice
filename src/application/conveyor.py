"""Async credit conveyor: delayed stage transitions."""

from __future__ import annotations

import asyncio
import os
from datetime import UTC, datetime, timedelta

from src.shared.db import SessionLocal
from src.shared.logging_setup import get_logger

logger = get_logger("conveyor")


def stage_delay_seconds() -> int:
    raw = os.getenv("CONVEYOR_STAGE_DELAY_SEC", "25")
    try:
        return max(0, int(raw))
    except ValueError:
        return 25


def stage_due_iso(*, delay_sec: int | None = None) -> str:
    delay = stage_delay_seconds() if delay_sec is None else delay_sec
    return (datetime.now(UTC) + timedelta(seconds=delay)).isoformat()


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def build_application_service(db):
    from src.application.repo import ApplicationRepo
    from src.application.service import ApplicationService
    from src.client.repo import ClientRepo
    from src.client.service import ClientService
    from src.contract.repo import ContractRepo
    from src.contract.service import ContractService
    from src.product.repo import ProductRepo
    from src.product.service import ProductService
    from src.schedule.repo import ScheduleRepo
    from src.schedule.service import ScheduleService
    from src.underwriting.service import UnderwritingService

    schedule_service = ScheduleService(ScheduleRepo(db))
    contract_service = ContractService(ContractRepo(db), schedule_service)
    return ApplicationService(
        db=db,
        repo=ApplicationRepo(db),
        client_service=ClientService(ClientRepo(db)),
        product_service=ProductService(ProductRepo(db)),
        underwriting_service=UnderwritingService(),
        contract_service=contract_service,
    )


def process_due_applications() -> int:
    """Advance all applications whose stage_due_at has passed. Returns count processed."""
    db = SessionLocal()
    try:
        service = build_application_service(db)
        return service.advance_due_batch()
    except Exception:
        logger.exception("conveyor_batch_failed")
        return 0
    finally:
        db.close()


async def conveyor_loop(stop: asyncio.Event) -> None:
    if os.getenv("TESTING") == "1":
        logger.info("conveyor_loop_skipped testing=1")
        return
    logger.info(
        "conveyor_loop_started delay_sec=%s",
        stage_delay_seconds(),
    )
    while not stop.is_set():
        try:
            await asyncio.to_thread(process_due_applications)
        except Exception:
            logger.exception("conveyor_loop_tick_failed")
        try:
            await asyncio.wait_for(stop.wait(), timeout=1.0)
        except asyncio.TimeoutError:
            continue
    logger.info("conveyor_loop_stopped")
