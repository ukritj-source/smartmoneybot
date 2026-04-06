from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone

from src.clients.binance_client import BinanceFuturesClient
from src.clients.telegram_client import TelegramClient
from src.config import Settings
from src.core.engine import SmartMoneyEngine
from src.core.models import MarketSnapshot, TriggerSignal


logger = logging.getLogger(__name__)


class BotState:
    def __init__(self) -> None:
        self.last_run_at: str | None = None
        self.last_error: str | None = None
        self.last_signals: list[dict] = []
        self.last_price: float | None = None
        self.alert_history: dict[str, float] = {}
        self.lock = threading.Lock()


class SmartMoneyBehaviorRunner:
    def __init__(
        self,
        settings: Settings,
        binance: BinanceFuturesClient,
        telegram: TelegramClient,
        engine: SmartMoneyEngine,
        state: BotState,
    ) -> None:
        self.settings = settings
        self.binance = binance
        self.telegram = telegram
        self.engine = engine
        self.state = state
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        logger.info("Background runner started")

    def stop(self) -> None:
        self._stop_event.set()

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.run_once()
            except Exception as exc:  # noqa: BLE001
                logger.exception("Runner cycle failed")
                with self.state.lock:
                    self.state.last_error = str(exc)
            self._stop_event.wait(self.settings.poll_seconds)

    def run_once(self) -> None:
        candles = self.binance.get_klines(
            symbol=self.settings.symbol,
            interval=self.settings.interval,
            limit=self.settings.lookback_limit,
        )
        oi = self.binance.get_open_interest_hist(self.settings.symbol, period="5m", limit=30)
        latest_price = candles[-1]["close"]

        snapshot = MarketSnapshot(
            symbol=self.settings.symbol,
            interval=self.settings.interval,
            latest_price=latest_price,
            candles=candles,
            open_interest_series=oi,
        )
        signals = self.engine.evaluate(snapshot)

        with self.state.lock:
            self.state.last_run_at = datetime.now(timezone.utc).isoformat()
            self.state.last_error = None
            self.state.last_price = latest_price
            self.state.last_signals = [
                {
                    "name": s.name,
                    "direction": s.direction,
                    "score": s.score,
                    "price": s.price,
                    "summary": s.summary,
                    "reasons": s.reasons,
                    "meta": s.meta,
                }
                for s in signals
            ]

        for signal in signals:
            if self._should_alert(signal):
                message = self._format_telegram_message(signal)
                sent = self.telegram.send_message(message)
                if sent:
                    with self.state.lock:
                        self.state.alert_history[signal.dedupe_key()] = time.time()
                    logger.info("Alert sent: %s", signal.name)
                else:
                    logger.info("Signal detected, but Telegram is disabled: %s", signal.name)

    def _should_alert(self, signal: TriggerSignal) -> bool:
        key = signal.dedupe_key()
        now = time.time()
        cooldown_seconds = self.settings.alert_cooldown_minutes * 60
        with self.state.lock:
            last_sent = self.state.alert_history.get(key)
        return last_sent is None or (now - last_sent) >= cooldown_seconds

    def _format_telegram_message(self, signal: TriggerSignal) -> str:
        reasons = "\n".join(f"• {r}" for r in signal.reasons) if signal.reasons else "• no details"
        return (
            f"<b>{self.settings.app_name}</b>\n"
            f"Symbol: <b>{self.settings.symbol}</b>\n"
            f"Interval: <b>{self.settings.interval}</b>\n"
            f"Signal: <b>{signal.name}</b>\n"
            f"Bias: <b>{signal.direction}</b>\n"
            f"Score: <b>{signal.score}/100</b>\n"
            f"Price: <b>{signal.price:,.2f}</b>\n"
            f"Summary: {signal.summary}\n\n"
            f"Why now:\n{reasons}"
        )
