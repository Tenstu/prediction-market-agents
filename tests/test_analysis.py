from decimal import Decimal

from predmarket.analysis.anomaly import detect_anomalies
from predmarket.analysis.filters import (
    ValueFilterConfig,
    filter_value_candidates,
    is_value_candidate,
)
from predmarket.analysis.probability_tracker import track_probability_changes
from predmarket.analysis.scoring import score_market
from predmarket.models import MarketSnapshot, OutcomeQuote


def _market(
    market_id: str = "m-1",
    probability: str = "0.52",
    volume_24h: str = "500",
    liquidity: str = "1000",
    spread: str = "0.04",
) -> MarketSnapshot:
    bid = Decimal(probability) - Decimal(spread) / Decimal("2")
    ask = Decimal(probability) + Decimal(spread) / Decimal("2")
    return MarketSnapshot(
        exchange="kalshi",
        market_id=market_id,
        event_id="event-1",
        title="Will the event happen?",
        status="open",
        volume_24h=Decimal(volume_24h),
        total_volume=Decimal("5000"),
        liquidity=Decimal(liquidity),
        outcomes=[
            OutcomeQuote(
                outcome_id=f"{market_id}:YES",
                name="Yes",
                probability=Decimal(probability),
                best_bid=bid,
                best_ask=ask,
                last_price=Decimal(probability),
                spread=Decimal(spread),
            ),
            OutcomeQuote(
                outcome_id=f"{market_id}:NO",
                name="No",
                probability=Decimal("1") - Decimal(probability),
            ),
        ],
    )


def test_value_filter_keeps_liquid_tight_spread_open_markets():
    config = ValueFilterConfig(min_volume_24h=Decimal("100"), min_liquidity=Decimal("300"))
    good = _market(market_id="good", volume_24h="500", liquidity="1000", spread="0.04")
    low_liquidity = _market(market_id="low-liq", liquidity="20")
    wide_spread = _market(market_id="wide", spread="0.20")

    assert is_value_candidate(good, config) is True
    assert is_value_candidate(low_liquidity, config) is False
    assert is_value_candidate(wide_spread, config) is False
    candidates = filter_value_candidates([good, low_liquidity, wide_spread], config)

    assert [market.market_id for market in candidates] == ["good"]


def test_probability_tracker_reports_delta_direction_and_momentum():
    previous = _market(probability="0.40")
    current = _market(probability="0.53")

    moves = track_probability_changes(current, previous)

    yes_move = next(move for move in moves if move.outcome_name == "Yes")
    assert yes_move.previous_probability == Decimal("0.40")
    assert yes_move.current_probability == Decimal("0.53")
    assert yes_move.delta == Decimal("0.13")
    assert yes_move.abs_delta == Decimal("0.13")
    assert yes_move.direction == "up"
    assert yes_move.momentum_label == "sharp_up"


def test_anomaly_detector_flags_jump_volume_spike_wide_spread_and_low_liquidity():
    previous = _market(probability="0.40", volume_24h="100", liquidity="1000", spread="0.04")
    current = _market(probability="0.52", volume_24h="350", liquidity="50", spread="0.18")

    anomalies = detect_anomalies(current, previous)

    assert anomalies == ["probability_jump", "volume_spike", "wide_spread", "low_liquidity"]


def test_scoring_combines_signals_risks_and_probability_moves():
    previous = _market(probability="0.40", volume_24h="100", liquidity="1000", spread="0.04")
    current = _market(probability="0.52", volume_24h="350", liquidity="50", spread="0.18")

    signal = score_market(current, previous)

    assert signal.market_id == "m-1"
    assert signal.exchange == "kalshi"
    assert "probability_jump" in signal.signals
    assert "volume_spike" in signal.signals
    assert "wide_spread" in signal.risk_flags
    assert "low_liquidity" in signal.risk_flags
    assert signal.score == Decimal("0.50")
    assert signal.probability_moves[0].delta == Decimal("0.12")
    assert "2 signals" in signal.rationale
