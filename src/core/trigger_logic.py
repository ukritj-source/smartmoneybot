from __future__ import annotations

from statistics import mean

from src.core.models import TriggerSignal


def _safe_pct_change(current: float, previous: float) -> float:
    if previous == 0:
        return 0.0
    return (current - previous) / abs(previous)


def evaluate_smart_money_behavior(candles: list[dict], oi_series: list[dict], min_alert_score: int) -> list[TriggerSignal]:
    if len(candles) < 25:
        return []

    latest = candles[-1]
    prev = candles[-2]
    recent = candles[-20:]
    closes = [c["close"] for c in recent]
    highs = [c["high"] for c in recent[:-1]]
    lows = [c["low"] for c in recent[:-1]]
    volumes = [c["volume"] for c in recent[:-1]]

    avg_volume = mean(volumes) if volumes else 0.0
    latest_volume = latest["volume"]
    latest_range = latest["high"] - latest["low"]
    body = abs(latest["close"] - latest["open"])
    upper_wick = latest["high"] - max(latest["open"], latest["close"])
    lower_wick = min(latest["open"], latest["close"]) - latest["low"]

    taker_buy_ratio = 0.0
    if latest["volume"] > 0:
        taker_buy_ratio = latest["taker_buy_base_volume"] / latest["volume"]

    oi_change_pct = 0.0
    if len(oi_series) >= 2:
        oi_change_pct = _safe_pct_change(
            oi_series[-1]["sum_open_interest"],
            oi_series[-2]["sum_open_interest"],
        )

    signals: list[TriggerSignal] = []

    # Long trap / rejection above prior highs
    long_trap_score = 0
    long_trap_reasons: list[str] = []
    if latest["high"] > max(highs):
        long_trap_score += 30
        long_trap_reasons.append("swept above recent highs")
    if latest["close"] < latest["open"]:
        long_trap_score += 15
        long_trap_reasons.append("bearish close after expansion")
    if upper_wick > body * 1.2:
        long_trap_score += 20
        long_trap_reasons.append("long upper wick shows rejection")
    if latest_volume > avg_volume * 1.3:
        long_trap_score += 15
        long_trap_reasons.append("volume expanded during rejection")
    if oi_change_pct > 0.003:
        long_trap_score += 10
        long_trap_reasons.append("open interest increased into the move")
    if taker_buy_ratio > 0.56 and latest["close"] < prev["close"]:
        long_trap_score += 10
        long_trap_reasons.append("aggressive buyers failed to hold gains")

    if long_trap_score >= min_alert_score:
        signals.append(
            TriggerSignal(
                name="LONG TRAP DETECTED",
                direction="SHORT_BIAS",
                score=long_trap_score,
                price=latest["close"],
                summary="Liquidity grab above highs, then rejection.",
                reasons=long_trap_reasons,
                meta={
                    "candle_close_time": latest["close_time"],
                    "taker_buy_ratio": round(taker_buy_ratio, 4),
                    "oi_change_pct": round(oi_change_pct, 5),
                },
            )
        )

    # Short trap / rejection below prior lows
    short_trap_score = 0
    short_trap_reasons: list[str] = []
    if latest["low"] < min(lows):
        short_trap_score += 30
        short_trap_reasons.append("swept below recent lows")
    if latest["close"] > latest["open"]:
        short_trap_score += 15
        short_trap_reasons.append("bullish close after expansion")
    if lower_wick > body * 1.2:
        short_trap_score += 20
        short_trap_reasons.append("long lower wick shows rejection")
    if latest_volume > avg_volume * 1.3:
        short_trap_score += 15
        short_trap_reasons.append("volume expanded during rejection")
    if oi_change_pct > 0.003:
        short_trap_score += 10
        short_trap_reasons.append("open interest increased into the flush")
    if taker_buy_ratio < 0.44 and latest["close"] > prev["close"]:
        short_trap_score += 10
        short_trap_reasons.append("aggressive sellers failed to press price lower")

    if short_trap_score >= min_alert_score:
        signals.append(
            TriggerSignal(
                name="SHORT TRAP DETECTED",
                direction="LONG_BIAS",
                score=short_trap_score,
                price=latest["close"],
                summary="Liquidity sweep below lows, then reclaim.",
                reasons=short_trap_reasons,
                meta={
                    "candle_close_time": latest["close_time"],
                    "taker_buy_ratio": round(taker_buy_ratio, 4),
                    "oi_change_pct": round(oi_change_pct, 5),
                },
            )
        )

    # Momentum ignition / expansion continuation
    momentum_score = 0
    momentum_reasons: list[str] = []
    avg_close = mean(closes[:-1]) if len(closes) > 1 else latest["close"]
    if latest_range > mean([(c["high"] - c["low"]) for c in recent[:-1]]) * 1.6:
        momentum_score += 25
        momentum_reasons.append("range expansion significantly above average")
    if latest_volume > avg_volume * 1.5:
        momentum_score += 20
        momentum_reasons.append("volume spike confirms expansion")
    if oi_change_pct > 0.004:
        momentum_score += 15
        momentum_reasons.append("open interest increased with momentum")
    if latest["close"] > max(highs) and latest["close"] > avg_close:
        momentum_score += 20
        momentum_reasons.append("closed above structure")
        momentum_direction = "LONG_BIAS"
        momentum_name = "BULLISH MOMENTUM IGNITION"
        momentum_summary = "Expansion breakout with participation."
    elif latest["close"] < min(lows) and latest["close"] < avg_close:
        momentum_score += 20
        momentum_reasons.append("closed below structure")
        momentum_direction = "SHORT_BIAS"
        momentum_name = "BEARISH MOMENTUM IGNITION"
        momentum_summary = "Expansion breakdown with participation."
    else:
        momentum_direction = "NEUTRAL"
        momentum_name = "MOMENTUM IGNITION"
        momentum_summary = "Expansion detected, but structure break is incomplete."
    if abs(taker_buy_ratio - 0.5) > 0.08:
        momentum_score += 10
        momentum_reasons.append("aggressor flow is one-sided")

    if momentum_score >= min_alert_score and momentum_direction != "NEUTRAL":
        signals.append(
            TriggerSignal(
                name=momentum_name,
                direction=momentum_direction,
                score=momentum_score,
                price=latest["close"],
                summary=momentum_summary,
                reasons=momentum_reasons,
                meta={
                    "candle_close_time": latest["close_time"],
                    "taker_buy_ratio": round(taker_buy_ratio, 4),
                    "oi_change_pct": round(oi_change_pct, 5),
                },
            )
        )

    return sorted(signals, key=lambda s: s.score, reverse=True)
