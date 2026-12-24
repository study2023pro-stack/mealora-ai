"""Structured output shared by the chat service and local clients."""

from dataclasses import dataclass

from src.planning.weekly import Week
from src.recommendation.engine import Recommendation
from src.recommendation.repository import Ingredient


@dataclass(frozen=True)
class Response:
    kind: str
    message: str
    recommendations: tuple[Recommendation, ...] = ()
    unverified: tuple[Recommendation, ...] = ()
    plan: Week | None = None
    shopping_list: tuple[Ingredient, ...] = ()
    intent: str | None = None
    confidence: float | None = None
    model_version: str | None = None
    model_unavailable: bool = False
    route: str | None = None
