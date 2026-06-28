"""Tests for cross-exchange market matching and mismatch detection."""

from __future__ import annotations

from decimal import Decimal

from predmarket.analysis.anomaly import detect_anomalies
from predmarket.analysis.matching import MarketMatcher, MismatchDetector
from predmarket.analysis.scoring import score_market
from predmarket.models import (
    CrossExchangeMismatch,
    MarketSnapshot,
    MatchedMarketPair,
    OutcomeQuote,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _market(
    exchange: str,
    market_id: str,
    title: str,
    close_time: str | None = None,
    probability: str = "0.50",
    liquidity: str = "1000",
    spread: str | None = None,
) -> MarketSnapshot:
    prob = Decimal(probability)
    if spread is not None:
        half = Decimal(spread) / Decimal("2")
        bid = prob - half
        ask = prob + half
    else:
        bid = None
        ask = None
    return MarketSnapshot(
        exchange=exchange,
        market_id=market_id,
        title=title,
        status="open",
        close_time=close_time,
        liquidity=Decimal(liquidity),
        outcomes=[
            OutcomeQuote(
                outcome_id=f"{market_id}:YES",
                name="Yes",
                probability=prob,
                best_bid=bid,
                best_ask=ask,
                last_price=prob,
                spread=Decimal(spread) if spread is not None else None,
            ),
            OutcomeQuote(
                outcome_id=f"{market_id}:NO",
                name="No",
                probability=Decimal("1") - prob,
            ),
        ],
    )


def _pair(
    left_prob: str = "0.55",
    right_prob: str = "0.35",
    left_liq: str = "1000",
    right_liq: str = "1000",
    left_spread: str | None = None,
    right_spread: str | None = None,
) -> tuple[MatchedMarketPair, MarketSnapshot, MarketSnapshot]:
    """Build a matched pair from two markets with same title/close_time."""
    left = _market(
        exchange="polymarket",
        market_id="pm-1",
        title="Will the event happen?",
        close_time="2026-12-31T00:00:00Z",
        probability=left_prob,
        liquidity=left_liq,
        spread=left_spread,
    )
    right = _market(
        exchange="kalshi",
        market_id="KX-1",
        title="Will the event happen?",
        close_time="2026-12-31T00:00:00Z",
        probability=right_prob,
        liquidity=right_liq,
        spread=right_spread,
    )
    matcher = MarketMatcher()
    pairs = matcher.find_pairs([left], [right])
    return pairs[0], left, right


# ---------------------------------------------------------------------------
# Matching tests
# ---------------------------------------------------------------------------


def test_same_event_matches_with_high_confidence():
    pm = _market(
        "polymarket", "pm-1",
        "Will the Fed cut rates by July 2026?",
        close_time="2026-07-31T00:00:00Z",
    )
    kx = _market(
        "kalshi", "KX-1",
        "Fed cuts rates by July 2026?",
        close_time="2026-07-31T00:00:00Z",
    )

    pairs = MarketMatcher().find_pairs([pm], [kx])

    assert len(pairs) == 1
    pair = pairs[0]
    assert pair.title_similarity >= Decimal("0.55")
    assert pair.close_time_compatible is True
    assert pair.match_confidence >= Decimal("0.70")


def test_different_events_do_not_match():
    pm = _market(
        "polymarket", "pm-fed",
        "Will the Fed cut rates by July 2026?",
        close_time="2026-07-31T00:00:00Z",
    )
    kx = _market(
        "kalshi", "KX-btc",
        "Will Bitcoin exceed 150k?",
        close_time="2026-07-31T00:00:00Z",
    )

    pairs = MarketMatcher().find_pairs([pm], [kx])

    assert pairs == []


def test_best_pair_selection_picks_highest_confidence():
    pm_fed = _market(
        "polymarket", "pm-fed",
        "Will the Fed cut rates by July 2026?",
        close_time="2026-07-31T00:00:00Z",
    )
    pm_fake = _market(
        "polymarket", "pm-fake",
        "Fed cuts rates by September 2026?",
        close_time="2026-09-30T00:00:00Z",
    )
    kx = _market(
        "kalshi", "KX-1",
        "Fed cuts rates by July 2026?",
        close_time="2026-07-31T00:00:00Z",
    )

    pairs = MarketMatcher().find_pairs([pm_fed, pm_fake], [kx])

    assert len(pairs) == 1
    assert pairs[0].left.market_id == "pm-fed"


def test_similar_titles_different_events_produce_low_or_no_match():
    pm = _market(
        "polymarket", "pm-1",
        "Will the Fed cut rates by July 2026?",
        close_time="2026-07-31T00:00:00Z",
    )
    kx = _market(
        "kalshi", "KX-1",
        "Will the Fed raise rates by July 2026?",
        close_time="2026-07-31T00:00:00Z",
    )

    pairs = MarketMatcher().find_pairs([pm], [kx])

    assert len(pairs) == 1
    assert pairs[0].match_confidence < Decimal("0.80")


def test_title_normalisation_handles_question_mark_and_by_prefix():
    pm = _market(
        "polymarket", "pm-1",
        "Will AI reach AGI by 2027?",
        close_time="2027-12-31T00:00:00Z",
    )
    kx = _market(
        "kalshi", "KX-1",
        "Will AI reach AGI by 2027?",
        close_time="2027-12-31T00:00:00Z",
    )

    pairs = MarketMatcher().find_pairs([pm], [kx])

    assert len(pairs) == 1
    assert pairs[0].title_similarity == Decimal("1.00")


def test_close_time_far_apart_reduces_or_prevents_match():
    pm = _market(
        "polymarket", "pm-1",
        "Will the Fed cut rates in July?",
        close_time="2026-07-31T00:00:00Z",
    )
    kx = _market(
        "kalshi", "KX-1",
        "Will the Fed cut rates in December?",
        close_time="2026-12-31T00:00:00Z",
    )

    pairs = MarketMatcher().find_pairs([pm], [kx])

    if pairs:
        assert pairs[0].close_time_compatible is False
        assert pairs[0].match_confidence < Decimal("0.70")


def test_same_exchange_markets_do_not_match():
    pm1 = _market(
        "polymarket", "pm-1",
        "Will the event happen?",
        close_time="2026-12-31T00:00:00Z",
    )
    pm2 = _market(
        "polymarket", "pm-2",
        "Will the event happen?",
        close_time="2026-12-31T00:00:00Z",
    )

    pairs = MarketMatcher().find_pairs([pm1], [pm2])

    assert pairs == []


def test_match_confidence_with_identical_titles_and_compatible_close():
    pm = _market(
        "polymarket", "pm-1",
        "Will the event happen?",
        close_time="2026-12-31T00:00:00Z",
    )
    kx = _market(
        "kalshi", "KX-1",
        "Will the event happen?",
        close_time="2026-12-31T00:00:00Z",
    )

    pairs = MarketMatcher().find_pairs([pm], [kx])

    assert len(pairs) == 1
    assert pairs[0].match_confidence == Decimal("1.00")


# ---------------------------------------------------------------------------
# Mismatch detection tests
# ---------------------------------------------------------------------------


def test_matching_pair_with_significant_gap_triggers_mismatch():
    pair, _, _ = _pair(left_prob="0.55", right_prob="0.35")

    mismatches = MismatchDetector().detect([pair])

    assert len(mismatches) == 1
    assert mismatches[0].yes_gap == Decimal("0.20")


def test_matching_pair_with_small_gap_no_mismatch():
    pair, _, _ = _pair(left_prob="0.51", right_prob="0.50")

    mismatches = MismatchDetector().detect([pair])

    assert mismatches == []


def test_low_liquidity_suppresses_mismatch():
    pair, _, _ = _pair(left_prob="0.55", right_prob="0.35", left_liq="50")

    mismatches = MismatchDetector().detect([pair])

    assert mismatches == []


def test_wide_spread_suppresses_mismatch():
    pair, _, _ = _pair(
        left_prob="0.55", right_prob="0.35", left_spread="0.20",
    )

    mismatches = MismatchDetector().detect([pair])

    assert mismatches == []


def test_mismatch_requires_different_exchanges():
    left = _market(
        "polymarket", "pm-1",
        "Will the event happen?",
        close_time="2026-12-31T00:00:00Z",
        probability="0.55",
    )
    right = _market(
        "polymarket", "pm-2",
        "Will the event happen?",
        close_time="2026-12-31T00:00:00Z",
        probability="0.35",
    )
    pair = MatchedMarketPair(
        left=left,
        right=right,
        title_similarity=Decimal("1.00"),
        close_time_compatible=True,
        match_confidence=Decimal("1.00"),
    )

    mismatches = MismatchDetector().detect([pair])

    assert mismatches == []


def test_close_time_z_vs_utc_offset_are_compatible():
    """Z and +00:00 close times must compare as the same instant (no TypeError)."""
    pm = _market(
        "polymarket", "pm-1",
        "Will the event happen?",
        close_time="2026-12-31T00:00:00Z",
    )
    kx = _market(
        "kalshi", "KX-1",
        "Will the event happen?",
        close_time="2026-12-31T00:00:00+00:00",
    )

    pairs = MarketMatcher().find_pairs([pm], [kx])

    assert len(pairs) == 1
    assert pairs[0].close_time_compatible is True
    assert pairs[0].match_confidence == Decimal("1.00")


# ---------------------------------------------------------------------------
# Scoring integration tests
# ---------------------------------------------------------------------------


def test_scoring_applies_mismatch_bonus():
    pair, left, _ = _pair(left_prob="0.55", right_prob="0.35")
    mismatch = CrossExchangeMismatch(
        pair=pair,
        yes_gap=Decimal("0.20"),
        signal_label="cross_exchange_mismatch:polymarket=0.55|kalshi=0.35|gap=0.20",
    )

    signal = score_market(left, mismatch_pairs=[mismatch])

    assert signal.score == Decimal("0.55")
    assert any("cross_exchange_mismatch" in s for s in signal.signals)


def test_detect_anomalies_includes_mismatch_signal():
    pair, left, _ = _pair(left_prob="0.55", right_prob="0.35")
    mismatch = CrossExchangeMismatch(
        pair=pair,
        yes_gap=Decimal("0.20"),
        signal_label="cross_exchange_mismatch:polymarket=0.55|kalshi=0.35|gap=0.20",
    )

    anomalies = detect_anomalies(left, mismatch_pairs=[mismatch])

    assert "cross_exchange_mismatch:polymarket=0.55|kalshi=0.35|gap=0.20" in anomalies
