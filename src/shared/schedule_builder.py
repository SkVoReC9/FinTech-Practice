from decimal import Decimal

from src.shared.decimal_utils import money, to_decimal
from src.shared.annuity import PeriodUnit, period_rate


def build_annuity_schedule(
    principal: Decimal,
    annual_rate_percent: Decimal,
    periods: int,
    unit: PeriodUnit,
) -> list[dict]:
    """
    Build annuity schedule.
    Interest/principal ROUND_HALF_UP to 2 dp.
    Residual kopecks adjusted on the last payment.
    """
    from src.shared.annuity import annuity_payment

    if periods <= 0:
        raise ValueError("periods must be positive")

    principal = to_decimal(principal)
    payment = annuity_payment(principal, annual_rate_percent, periods, unit)
    r = period_rate(annual_rate_percent, unit)
    balance = principal
    rows: list[dict] = []

    for index in range(1, periods + 1):
        interest = money(balance * r)
        if index == periods:
            principal_part = money(balance)
            total = money(principal_part + interest)
            balance = Decimal("0.00")
        else:
            principal_part = money(payment - interest)
            if principal_part < 0:
                principal_part = Decimal("0.00")
            if principal_part > balance:
                principal_part = money(balance)
                total = money(principal_part + interest)
            else:
                total = payment
            balance = money(balance - principal_part)

        rows.append(
            {
                "period_number": index,
                "payment_amount": total,
                "principal_amount": principal_part,
                "interest_amount": interest,
                "remaining_balance": balance,
            }
        )

    return rows
