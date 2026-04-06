from __future__ import annotations

import logging
import os

from dotenv import load_dotenv
from flask import Flask, jsonify

from src.clients.binance_client import BinanceFuturesClient
from src.clients.telegram_client import TelegramClient
from src.config import settings
from src.core.engine import SmartMoneyEngine
from src.services.runner import BotState, SmartMoneyBehaviorRunner
from src.utils.logging_utils import setup_logging


load_dotenv()
setup_logging(settings.log_level)
logger = logging.getLogger(__name__)

app = Flask(__name__)
state = BotState()
binance = BinanceFuturesClient(settings.binance_base_url)
telegram = TelegramClient(settings.telegram_bot_token, settings.telegram_chat_id)
engine = SmartMoneyEngine(settings.min_alert_score)
runner = SmartMoneyBehaviorRunner(settings, binance, telegram, engine, state)
runner.start()


@app.get("/")
def index():
    with state.lock:
        return jsonify(
            {
                "app": settings.app_name,
                "status": "running",
                "environment": settings.environment,
                "symbol": settings.symbol,
                "interval": settings.interval,
                "telegram_enabled": settings.telegram_enabled,
                "last_run_at": state.last_run_at,
                "last_price": state.last_price,
                "last_error": state.last_error,
                "last_signals": state.last_signals,
            }
        )


@app.get("/health")
def health():
    return {"ok": True, "app": settings.app_name}


@app.get("/run-now")
def run_now():
    try:
        runner.run_once()
        with state.lock:
            return jsonify({
                "ok": True,
                "last_run_at": state.last_run_at,
                "last_signals": state.last_signals,
            })
    except Exception as exc:  # noqa: BLE001
        logger.exception("Manual run failed")
        return jsonify({"ok": False, "error": str(exc)}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", str(settings.port)))
    app.run(host="0.0.0.0", port=port)
