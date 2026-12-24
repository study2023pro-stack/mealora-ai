"""Compute transparent MAD estimates using compatible ingredient units."""

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Literal

from src.ai.artifacts import ROOT
from src.recommendation.ingredient_normalization import UNITS
from src.recommendation.repository import Ingredient


def decimal_value(value, *, positive=False) -> Decimal:
    try:
        amount = Decimal(str(value))
    except (ValueError, InvalidOperation) as exc:
        raise ValueError("Use a finite numeric amount.") from exc
    if not amount.is_finite() or amount < 0 or (positive and amount == 0):
        raise ValueError("Use a finite positive amount." if positive else
                         "Use a finite nonnegative amount.")
    if amount > Decimal("1000000000") or (amount and amount < Decimal("0.000000001")):
        raise ValueError("Amount is outside the supported range.")
    return amount


@dataclass(frozen=True)
class Budget:
    mad: Decimal
    period: Literal["meal", "week"]

    def __post_init__(self):
        object.__setattr__(self, "mad", decimal_value(self.mad))
        if self.period not in {"meal", "week"}:
            raise ValueError("Budget period must be per meal or per week.")


@dataclass(frozen=True)
class Price:
    ingredient: str
    mad: Decimal
    quantity: Decimal
    unit: str
    source: str = "user"

    def __post_init__(self):
        object.__setattr__(self, "mad", decimal_value(self.mad))
        object.__setattr__(self, "quantity", decimal_value(self.quantity, positive=True))
        if not self.ingredient or self.unit not in UNITS or not self.source:
            raise ValueError("Provide an ingredient, supported price unit and source.")


def base_unit(unit: str) -> tuple[str, Decimal]:
    if unit in {"kg", "l"}:
        return ("g" if unit == "kg" else "ml"), Decimal(1000)
    return unit, Decimal(1)


@dataclass(frozen=True)
class CostLine:
    ingredient: str
    used: Decimal
    unit: str
    price: Price
    subtotal: Decimal


@dataclass(frozen=True)
class Cost:
    status: Literal["known", "partial", "unknown"]
    subtotal: Decimal | None
    missing: tuple[str, ...] = ()
    lines: tuple[CostLine, ...] = ()


@lru_cache(maxsize=4)
def documented_prices(root: Path = ROOT) -> tuple[Price, ...]:
    with (root / "data/reference/ingredient_prices_mad.csv").open(
        encoding="utf-8", newline="",
    ) as stream:
        prices = []
        for row in csv.DictReader(stream):
            if row["price_type"] != "observed":
                continue
            if not row["source_id"] or not row["location"]:
                raise ValueError("Observed price needs a source and location.")
            date.fromisoformat(row["observed_date"])
            prices.append(Price(
                row["ingredient_name"], row["price_mad"], row["price_quantity"],
                row["price_unit"], f"{row['source_id']} / {row['location']} / {row['observed_date']}",
            ))
    return tuple(prices)


def estimate_cost(items: Iterable[Ingredient], prices: Iterable[Price]) -> Cost:
    table = {(p.ingredient, base_unit(p.unit)[0]): p for p in prices}
    lines, missing = [], set()
    for item in items:
        if item.unit is None or item.amount is None:
            missing.add(item.key)
            continue
        unit, factor = base_unit(item.unit)
        price = table.get((item.key, unit))
        if price is None:
            missing.add(item.key)
            continue
        used = item.amount * factor
        reference = price.quantity * base_unit(price.unit)[1]
        subtotal = (price.mad * used / reference).quantize(Decimal("0.01"), rounding=ROUND_CEILING)
        lines.append(CostLine(item.key, item.amount, item.unit, price, subtotal))
    if not lines:
        return Cost("unknown", None, tuple(sorted(missing)))
    return Cost("partial" if missing else "known", sum((line.subtotal for line in lines), Decimal(0)),
                tuple(sorted(missing)), tuple(lines))
