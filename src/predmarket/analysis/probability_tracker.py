from __future__ import annotations

from decimal import Decimal

from predmarket.models import MarketSnapshot, OutcomeQuote, ProbabilityMove

SHARP_MOVE = Decimal("0.10")


def track_probability_changes(
    current: MarketSnapshot, previous: MarketSnapshot | None
) -> list[ProbabilityMove]:
    previous_outcomes = _index_outcomes(previous) if previous else {}
    moves: list[ProbabilityMove] = []

    for outcome in current.outcomes:
        previous_outcome = previous_outcomes.get(outcome.outcome_id) or previous_outcomes.get(
            outcome.name.lower()
        )
        previous_probability = previous_outcome.probability if previous_outcome else None
        current_probability = outcome.probability
        delta = (
            current_probability - previous_probability
            if current_probability is not None and previous_probability is not None
            else None
        )
        abs_delta = abs(delta) if delta is not None else None
        moves.append(
            ProbabilityMove(
                market_id=current.market_id,
                outcome_id=outcome.outcome_id,
                outcome_name=outcome.name,
                previous_probability=previous_probability,
                current_probability=current_probability,
                delta=delta,
                abs_delta=abs_delta,
                direction=_direction(delta),
                momentum_label=_momentum_label(delta),
            )
        )
    return moves


def _index_outcomes(market: MarketSnapshot) -> dict[str, OutcomeQuote]:
    indexed: dict[str, OutcomeQuote] = {}
    for outcome in market.outcomes:
        indexed[outcome.outcome_id] = outcome
        indexed[outcome.name.lower()] = outcome
    return indexed


def _direction(delta: Decimal | None) -> str:
    if delta is None:
        return "unknown"
    if delta > 0:
        return "up"
    if delta < 0:
        return "down"
    return "flat"


def _momentum_label(delta: Decimal | None) -> str:
    if delta is None:
        return "unknown"
    if delta >= SHARP_MOVE:
        return "sharp_up"
    if delta > 0:
        return "up"
    if delta <= -SHARP_MOVE:
        return "sharp_down"
    if delta < 0:
        return "down"
    return "flat"
