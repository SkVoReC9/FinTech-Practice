from decimal import ROUND_HALF_UP, Decimal

MONEY_QUANTIZE = Decimal("0.01")
RATE_QUANTIZE = Decimal("0.0001")


def to_decimal(value: Decimal | int | str | float) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def money(value: Decimal | int | str | float) -> Decimal:
    return to_decimal(value).quantize(MONEY_QUANTIZE, rounding=ROUND_HALF_UP)


def rate(value: Decimal | int | str | float) -> Decimal:
    return to_decimal(value).quantize(RATE_QUANTIZE, rounding=ROUND_HALF_UP)
