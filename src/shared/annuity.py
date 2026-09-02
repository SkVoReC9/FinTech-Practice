from decimal import Decimal
from enum import Enum

from src.shared.decimal_utils import money, to_decimal


class PeriodUnit(str, Enum):
    MONTH = "MONTH"
    DAY = "DAY"


def period_rate(annual_rate_percent: Decimal, unit: PeriodUnit) -> Decimal:
    annual = to_decimal(annual_rate_percent) / Decimal("100")
    if unit == PeriodUnit.MONTH:
        return annual / Decimal("12")
    return annual / Decimal("365")


def annuity_payment(
    principal: Decimal,
    annual_rate_percent: Decimal,
    periods: int,
    unit: PeriodUnit,
) -> Decimal:
    """Classic annuity payment for one period, ROUND_HALF_UP to 2 dp."""
    if periods <= 0:
        raise ValueError("periods must be positive")
    principal = to_decimal(principal)
    r = period_rate(annual_rate_percent, unit)
    if r == 0:
        return money(principal / Decimal(periods))
    factor = (Decimal("1") + r) ** periods
    payment = principal * (r * factor) / (factor - Decimal("1"))
    return money(payment)


def day_simple_total(
    principal: Decimal,
    annual_rate_percent: Decimal,
    days: int,
) -> Decimal:
    """Full DAY balloon: principal + simple interest for `days`."""
    principal = to_decimal(principal)
    interest = money(principal * period_rate(annual_rate_percent, PeriodUnit.DAY) * Decimal(days))
    return money(principal + interest)


def future_monthly_obligation(
    principal: Decimal,
    annual_rate_percent: Decimal,
    periods: int,
    unit: PeriodUnit,
) -> Decimal:
    """
    Obligation used for underwriting load (client.current_load).

    MONTH: one annuity installment.
    DAY: full balloon (simple interest over the term) — one repayment, not N daily.
    """
    if unit == PeriodUnit.MONTH:
        return annuity_payment(principal, annual_rate_percent, periods, unit)

    return day_simple_total(principal, annual_rate_percent, periods)


def build_annuity_schedule(
    principal: Decimal,
    annual_rate_percent: Decimal,
    periods: int,
    unit: PeriodUnit,
) -> list[dict]:
    from src.shared.schedule_builder import build_annuity_schedule as _build

    return _build(principal, annual_rate_percent, periods, unit)
