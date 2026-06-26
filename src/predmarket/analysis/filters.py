from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from predmarket.models import MarketSnapshot


@dataclass(frozen=True)
class ValueFilterConfig:
    min_volume_24h: Decimal = Decimal("100")
    min_liquidity: Decimal = Decimal("250")
    max_spread: Decimal = Decimal("0.12")
    min_probability: Decimal = Decimal("0.05")
    max_probability: Decimal = Decimal("0.95")


def is_value_candidate(market: MarketSnapshot, config: ValueFilterConfig | None = None) -> bool:
    config = config or ValueFilterConfig()
    if market.status.lower() not in {"open", "active"}:
        return False
    if market.volume_24h is None or market.volume_24h < config.min_volume_24h:
        return False
    if market.liquidity is None or market.liquidity < config.min_liquidity:
        return False

    primary_probability = market.primary_probability()
    if primary_probability is None:
        return False
    if not config.min_probability <= primary_probability <= config.max_probability:
        return False

    widest_spread = market.widest_spread()
    return widest_spread is None or widest_spread <= config.max_spread


def filter_value_candidates(
    markets: list[MarketSnapshot], config: ValueFilterConfig | None = None
) -> list[MarketSnapshot]:
    return [market for market in markets if is_value_candidate(market, config)]
