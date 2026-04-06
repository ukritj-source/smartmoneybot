from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "Smart Money Behavior Trigger Bot")
    environment: str = os.getenv("ENVIRONMENT", "production")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    port: int = int(os.getenv("PORT", "8080"))
    timezone: str = os.getenv("TIMEZONE", "Asia/Bangkok")

    symbol: str = os.getenv("SYMBOL", "BTCUSDT").upper()
    interval: str = os.getenv("INTERVAL", "15m")
    lookback_limit: int = int(os.getenv("LOOKBACK_LIMIT", "120"))
    poll_seconds: int = int(os.getenv("POLL_SECONDS", "60"))
    alert_cooldown_minutes: int = int(os.getenv("ALERT_COOLDOWN_MINUTES", "30"))
    min_alert_score: int = int(os.getenv("MIN_ALERT_SCORE", "70"))

    binance_base_url: str = os.getenv("BINANCE_BASE_URL", "https://fapi.binance.com")
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")

    @property
    def telegram_enabled(self) -> bool:
        return bool(self.telegram_bot_token and self.telegram_chat_id)


settings = Settings()
