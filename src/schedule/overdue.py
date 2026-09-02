"""Overdue processing: fines, daily peni, auto-debit payment_balance (may go negative)."""

from __future__ import annotations

import asyncio
import os
import uuid
from datetime import UTC, date, datetime

from sqlalchemy.orm import Session

from src.client.repo import ClientRepo
from src.client.service import ClientService
from src.contract.models import ContractModel, ContractStatus
from src.contract.repo import ContractRepo
from src.contract.service import ContractService
from src.payment.models import PaymentModel
from src.payment.repo import PaymentRepo
from src.schedule.models import InstallmentStatus
from src.schedule.repo import ScheduleRepo
from src.schedule.service import ScheduleService, parse_iso_date
from src.shared.db import SessionLocal
from src.shared.decimal_utils import money, to_decimal
from src.shared.logging_setup import get_logger
from src.user.repo import UserRepo
from src.user.service import UserService

logger = get_logger("overdue")


def process_contract_overdue(
    contract_id: str,
    *,
    today: date | None = None,
    db: Session | None = None,
) -> int:
    """Accrue charges and auto-debit open installments past due. Returns processed count."""
    today = today or datetime.now(UTC).date()
    own_session = db is None
    if db is None:
        db = SessionLocal()
    try:
        schedule_repo = ScheduleRepo(db)
        schedule_service = ScheduleService(schedule_repo)
        contract_repo = ContractRepo(db)
        contract = contract_repo.get_by_id(contract_id)
        if contract.status != ContractStatus.ACTIVE.value:
            return 0

        user_repo = UserRepo(db)
        user = user_repo.find_by_client_id(contract.client_id)
        user_service = UserService(user_repo, ClientService(ClientRepo(db)))
        payment_repo = PaymentRepo(db)

        processed = 0
        for raw in schedule_repo.list_by_contract(contract_id):
            if raw.status == InstallmentStatus.PAID.value:
                continue
            due = parse_iso_date(raw.due_date)
            if due is None or today <= due:
                continue

            item = schedule_service.accrue_overdue_charges(raw, today=today)
            remaining = schedule_service.remaining_due(item)
            if remaining <= 0:
                processed += 1
                continue

            if user is None:
                logger.warning(
                    "overdue_no_user contract_id=%s client_id=%s item_id=%s",
                    contract_id,
                    contract.client_id,
                    item.id,
                )
                processed += 1
                continue

            user_service.debit_payment_balance(
                user.id,
                remaining,
                allow_negative=True,
            )
            item.paid_amount = str(money(to_decimal(item.paid_amount) + remaining))
            item.status = InstallmentStatus.PAID.value
            schedule_repo.save(item)
            payment_repo.save(
                PaymentModel(
                    id=str(uuid.uuid4()),
                    contract_id=contract_id,
                    schedule_item_id=item.id,
                    amount=str(remaining),
                )
            )
            logger.info(
                "overdue_auto_debit contract_id=%s item_id=%s amount=%s",
                contract_id,
                item.id,
                remaining,
            )
            processed += 1

        if schedule_service.all_paid(contract_id):
            ContractService(contract_repo, schedule_service).mark_closed(contract_id)
        return processed
    except Exception:
        logger.exception("overdue_contract_failed contract_id=%s", contract_id)
        return 0
    finally:
        if own_session:
            db.close()


def process_all_overdue(*, today: date | None = None) -> int:
    db = SessionLocal()
    try:
        ids = [
            row.id
            for row in db.query(ContractModel)
            .filter(ContractModel.status == ContractStatus.ACTIVE.value)
            .all()
        ]
    finally:
        db.close()

    total = 0
    for cid in ids:
        total += process_contract_overdue(cid, today=today)
    return total


async def overdue_loop(stop: asyncio.Event) -> None:
    if os.getenv("TESTING") == "1":
        logger.info("overdue_loop_skipped testing=1")
        return
    logger.info("overdue_loop_started")
    while not stop.is_set():
        try:
            await asyncio.to_thread(process_all_overdue)
        except Exception:
            logger.exception("overdue_loop_tick_failed")
        try:
            await asyncio.wait_for(stop.wait(), timeout=5.0)
        except asyncio.TimeoutError:
            continue
    logger.info("overdue_loop_stopped")
