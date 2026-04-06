from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class MarketSnapshot:
    symbol: str
    interval: str
    latest_price: float
    candles: list[dict[str, Any]]
    open_interest_series: list[dict[str, Any]]


@dataclass
class TriggerSignal:
    name: str
    direction: str
    score: int
    price: float
    summary: str
    reasons: list[str] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)

    def dedupe_key(self) -> str:
        candle_close = self.meta.get("candle_close_time", "na")
        return f"{self.name}:{self.direction}:{candle_close}"
