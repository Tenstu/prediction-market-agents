from __future__ import annotations

from decimal import Decimal

from predmarket.analysis.anomaly import AnomalyConfig, detect_anomalies
from predmarket.analysis.filters import ValueFilterConfig, is_value_candidate
from predmarket.analysis.probability_tracker import track_probability_changes
from predmarket.models import CrossExchangeMismatch, MarketSignal, MarketSnapshot

POSITIVE_SIGNALS = {"probability_jump", "volume_spike"}
RISK_FLAGS = {"wide_spread", "low_liquidity"}
MISMATCH_BONUS = Decimal("0.15")


def score_market(
    current: MarketSnapshot,
    previous: MarketSnapshot | None = None,
    filter_config: ValueFilterConfig | None = None,
    anomaly_config: AnomalyConfig | None = None,
    mismatch_pairs: list[CrossExchangeMismatch] | None = None,
) -> MarketSignal:
    anomalies = detect_anomalies(current, previous, anomaly_config, mismatch_pairs)
    signals = [name for name in anomalies if name in POSITIVE_SIGNALS]
    risk_flags = [name for name in anomalies if name in RISK_FLAGS]
    moves = track_probability_changes(current, previous)

    score = Decimal("0.40")
    if is_value_candidate(current, filter_config):
        score += Decimal("0.15")
    score += Decimal("0.15") * Decimal(len(signals))
    score -= Decimal("0.10") * Decimal(len(risk_flags))

    mismatch = _find_mismatch(current, mismatch_pairs)
    if mismatch is not None:
        score += MISMATCH_BONUS
        signals.append(mismatch.signal_label)

    score = max(Decimal("0"), min(Decimal("1"), score))

    return MarketSignal(
        market_id=current.market_id,
        exchange=current.exchange,
        title=current.title,
        score=score.quantize(Decimal("0.01")),
        signals=signals,
        rationale=_rationale(signals, risk_flags),
        risk_flags=risk_flags,
        probability_moves=moves,
        snapshot=current,
    )


def score_markets(
    current_markets: list[MarketSnapshot],
    previous_markets: list[MarketSnapshot] | None = None,
    mismatch_pairs: list[CrossExchangeMismatch] | None = None,
) -> list[MarketSignal]:
    previous_by_id = {market.market_id: market for market in previous_markets or []}
    return [
        score_market(current, previous_by_id.get(current.market_id), mismatch_pairs=mismatch_pairs)
        for current in current_markets
    ]


def _find_mismatch(
    current: MarketSnapshot,
    mismatch_pairs: list[CrossExchangeMismatch] | None,
) -> CrossExchangeMismatch | None:
    if not mismatch_pairs:
        return None
    for mismatch in mismatch_pairs:
        if current.market_id in {mismatch.pair.left.market_id, mismatch.pair.right.market_id}:
            return mismatch
    return None


def _rationale(signals: list[str], risk_flags: list[str]) -> str:
    return f"{len(signals)} signals detected; {len(risk_flags)} risk flags detected."
