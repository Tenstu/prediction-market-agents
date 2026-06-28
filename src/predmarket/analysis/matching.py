"""Cross-exchange market matching and mismatch detection.

Matches markets across Polymarket and Kalshi that refer to the same real-world
event, then detects probability mismatches that may indicate data-quality
issues or under-corrected price gaps. This is a read-only audit signal,
not an arbitrage recommendation.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from predmarket.models import (
    CrossExchangeMismatch,
    MarketSnapshot,
    MatchedMarketPair,
)

# Common question words and date fragments to exclude from title token sets.
_STOP = frozenset({
    "will", "the", "a", "an", "by", "in", "on", "at", "to", "of", "for",
    "be", "is", "it", "do", "does", "this", "that", "or", "and", "has",
    "have", "had", "was", "were", "are", "been", "from", "with", "as",
    "2025", "2026", "2027", "2028", "2029", "2030",
})

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _title_tokens(title: str) -> set[str]:
    """Extract a normalised set of meaningful tokens from a market title."""
    tokens = set(_TOKEN_RE.findall(title.lower()))
    tokens -= _STOP
    return {t for t in tokens if len(t) >= 3 or t in {"ai", "uk", "us", "eu"}}


def _parse_close_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        text = value.rstrip("Z") if value.endswith("Z") else value
        dt = datetime.fromisoformat(text)
    except (ValueError, TypeError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _close_time_compatible(
    left_close: str | None,
    right_close: str | None,
    tolerance: timedelta,
) -> bool:
    """Both times must parse and fall within *tolerance* of each other."""
    left_dt = _parse_close_time(left_close)
    right_dt = _parse_close_time(right_close)
    if left_dt is None or right_dt is None:
        return False
    return abs(left_dt - right_dt) <= tolerance


def _jaccard(left: set[str], right: set[str]) -> Decimal:
    if not left and not right:
        return Decimal("0")
    intersection = len(left & right)
    union = len(left | right)
    return Decimal(intersection) / Decimal(union) if union else Decimal("0")


# ---------------------------------------------------------------------------
# MarketMatcher — pairs markets across exchanges by title + close_time
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MarketMatcherConfig:
    min_title_similarity: Decimal = Decimal("0.40")
    close_time_tolerance: timedelta = timedelta(days=30)
    min_match_confidence: Decimal = Decimal("0.60")


class MarketMatcher:
    """Pair markets from different exchanges that likely cover the same event."""

    def __init__(self, config: MarketMatcherConfig | None = None) -> None:
        self.config = config or MarketMatcherConfig()

    def find_pairs(
        self,
        left_markets: Sequence[MarketSnapshot],
        right_markets: Sequence[MarketSnapshot],
    ) -> list[MatchedMarketPair]:
        candidates: list[MatchedMarketPair] = []
        for left in left_markets:
            for right in right_markets:
                pair = self._try_pair(left, right)
                if pair is not None:
                    candidates.append(pair)

        # Keep only the highest-confidence pair per market-pair.
        seen_pairs: set[frozenset[str]] = set()
        used_markets: set[str] = set()
        result: list[MatchedMarketPair] = []
        for pair in sorted(candidates, key=lambda p: p.match_confidence, reverse=True):
            pair_key = frozenset({pair.left.market_id, pair.right.market_id})
            if pair_key in seen_pairs:
                continue
            left_id = pair.left.market_id
            right_id = pair.right.market_id
            if left_id not in used_markets and right_id not in used_markets:
                used_markets.add(left_id)
                used_markets.add(right_id)
                seen_pairs.add(pair_key)
                result.append(pair)
        return result

    def _try_pair(
        self, left: MarketSnapshot, right: MarketSnapshot
    ) -> MatchedMarketPair | None:
        if left.exchange == right.exchange:
            return None

        tokens_left = _title_tokens(left.title)
        tokens_right = _title_tokens(right.title)
        title_sim = _jaccard(tokens_left, tokens_right)
        if title_sim < self.config.min_title_similarity:
            return None

        close_ok = _close_time_compatible(
            left.close_time, right.close_time, self.config.close_time_tolerance
        )
        confidence = _match_confidence(title_sim, close_ok)
        if confidence < self.config.min_match_confidence:
            return None

        return MatchedMarketPair(
            left=left,
            right=right,
            title_similarity=title_sim.quantize(Decimal("0.01")),
            close_time_compatible=close_ok,
            match_confidence=confidence.quantize(Decimal("0.01")),
        )


def _match_confidence(title_sim: Decimal, close_ok: bool) -> Decimal:
    """0.60 * title_sim + 0.40 if close_time compatible."""
    score = Decimal("0.60") * title_sim
    if close_ok:
        score += Decimal("0.40")
    return score


# ---------------------------------------------------------------------------
# MismatchDetector — audit signal, not arbitrage recommendation
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MismatchConfig:
    min_probability_gap: Decimal = Decimal("0.05")
    max_spread: Decimal = Decimal("0.15")
    min_liquidity: Decimal = Decimal("100")


class MismatchDetector:
    """Detect probability mismatches between matched cross-exchange market pairs."""

    def __init__(self, config: MismatchConfig | None = None) -> None:
        self.config = config or MismatchConfig()

    def detect(
        self, pairs: Sequence[MatchedMarketPair]
    ) -> list[CrossExchangeMismatch]:
        mismatches: list[CrossExchangeMismatch] = []
        for pair in pairs:
            mismatch = self._check_pair(pair)
            if mismatch is not None:
                mismatches.append(mismatch)
        return mismatches

    def _check_pair(self, pair: MatchedMarketPair) -> CrossExchangeMismatch | None:
        if pair.left.exchange == pair.right.exchange:
            return None

        left_p = pair.left.primary_probability()
        right_p = pair.right.primary_probability()
        if left_p is None or right_p is None:
            return None

        # Suppress on unreliable book quality.
        if self._suppressed(pair.left) or self._suppressed(pair.right):
            return None

        gap = abs(left_p - right_p)
        if gap < self.config.min_probability_gap:
            return None

        label = (
            f"cross_exchange_mismatch:{pair.left.exchange}={left_p}"
            f"|{pair.right.exchange}={right_p}|gap={gap}"
        )
        return CrossExchangeMismatch(pair=pair, yes_gap=gap, signal_label=label)

    def _suppressed(self, market: MarketSnapshot) -> bool:
        if market.liquidity is not None and market.liquidity < self.config.min_liquidity:
            return True
        widest = market.widest_spread()
        return widest is not None and widest > self.config.max_spread
