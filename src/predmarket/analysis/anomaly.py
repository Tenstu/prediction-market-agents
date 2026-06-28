from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from predmarket.analysis.probability_tracker import track_probability_changes
from predmarket.models import CrossExchangeMismatch, MarketSnapshot


@dataclass(frozen=True)
class AnomalyConfig:
    probability_jump: Decimal = Decimal("0.08")
    volume_spike_ratio: Decimal = Decimal("3")
    wide_spread: Decimal = Decimal("0.12")
    low_liquidity: Decimal = Decimal("100")


def detect_anomalies(
    current: MarketSnapshot,
    previous: MarketSnapshot | None = None,
    config: AnomalyConfig | None = None,
    mismatch_pairs: list[CrossExchangeMismatch] | None = None,
) -> list[str]:
    config = config or AnomalyConfig()
    anomalies: list[str] = []

    moves = track_probability_changes(current, previous)
    if any(
        move.abs_delta is not None and move.abs_delta >= config.probability_jump
        for move in moves
    ):
        anomalies.append("probability_jump")

    if _has_volume_spike(current, previous, config):
        anomalies.append("volume_spike")

    widest_spread = current.widest_spread()
    if widest_spread is not None and widest_spread > config.wide_spread:
        anomalies.append("wide_spread")

    if current.liquidity is not None and current.liquidity < config.low_liquidity:
        anomalies.append("low_liquidity")

    if mismatch_pairs:
        for mismatch in mismatch_pairs:
            if current.market_id in {
                mismatch.pair.left.market_id,
                mismatch.pair.right.market_id,
            }:
                anomalies.append(mismatch.signal_label)
                break

    return anomalies


def _has_volume_spike(
    current: MarketSnapshot, previous: MarketSnapshot | None, config: AnomalyConfig
) -> bool:
    if previous is None or current.volume_24h is None or previous.volume_24h is None:
        return False
    if previous.volume_24h <= 0:
        return current.volume_24h > 0
    return current.volume_24h >= previous.volume_24h * config.volume_spike_ratio
