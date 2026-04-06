from __future__ import annotations

import logging
from typing import Any

import requests


logger = logging.getLogger(__name__)


class BinanceFuturesClient:
    def __init__(self, base_url: str, timeout: int = 20) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()

    def _get(self, path: str, params: dict[str, Any]) -> Any:
        url = f"{self.base_url}{path}"
        response = self.session.get(url, params=params, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def get_klines(self, symbol: str, interval: str, limit: int = 150) -> list[dict[str, Any]]:
        raw = self._get(
            "/fapi/v1/klines",
            {"symbol": symbol, "interval": interval, "limit": min(limit, 1500)},
        )
        candles: list[dict[str, Any]] = []
        for row in raw:
            candles.append(
                {
                    "open_time": int(row[0]),
                    "open": float(row[1]),
                    "high": float(row[2]),
                    "low": float(row[3]),
                    "close": float(row[4]),
                    "volume": float(row[5]),
                    "close_time": int(row[6]),
                    "quote_asset_volume": float(row[7]),
                    "trades": int(row[8]),
                    "taker_buy_base_volume": float(row[9]),
                    "taker_buy_quote_volume": float(row[10]),
                }
            )
        return candles

    def get_open_interest_hist(self, symbol: str, period: str = "5m", limit: int = 30) -> list[dict[str, Any]]:
        try:
            raw = self._get(
                "/futures/data/openInterestHist",
                {"symbol": symbol, "period": period, "limit": min(limit, 500)},
            )
        except requests.HTTPError as exc:
            logger.warning("Open interest endpoint failed: %s", exc)
            return []

        output: list[dict[str, Any]] = []
        for item in raw:
            output.append(
                {
                    "symbol": item.get("symbol", symbol),
                    "sum_open_interest": float(item.get("sumOpenInterest", 0.0)),
                    "sum_open_interest_value": float(item.get("sumOpenInterestValue", 0.0)),
                    "timestamp": int(item.get("timestamp", 0)),
                }
            )
        return output
