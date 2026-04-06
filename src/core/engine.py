from __future__ import annotations

from src.core.models import MarketSnapshot, TriggerSignal
from src.core.trigger_logic import evaluate_smart_money_behavior


class SmartMoneyEngine:
    def __init__(self, min_alert_score: int) -> None:
        self.min_alert_score = min_alert_score

    def evaluate(self, snapshot: MarketSnapshot) -> list[TriggerSignal]:
        return evaluate_smart_money_behavior(
            candles=snapshot.candles,
            oi_series=snapshot.open_interest_series,
            min_alert_score=self.min_alert_score,
        )
