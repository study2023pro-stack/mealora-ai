"""Immutable state owned by one chat session."""

from dataclasses import dataclass

from src.planning.weekly import Week
from src.recommendation.budget import Price
from src.recommendation.engine import Preferences


@dataclass(frozen=True)
class PendingChange:
    meal: str | None
    day: str | None
    proposed: Week | None = None
    ingredient_or_title: str | None = None


@dataclass(frozen=True)
class Session:
    preferences: Preferences = Preferences()
    prices: tuple[Price, ...] = ()
    plan: Week | None = None
    pending: PendingChange | None = None
    focus: str | None = None
    duration: int | None = None
    unresolved_allergy: bool = False
    awaiting: str | None = None
