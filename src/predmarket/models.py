from __future__ import annotations

from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Exchange = Literal["polymarket", "kalshi"]


class OutcomeQuote(BaseModel):
    """A normalized quote for one binary or categorical market outcome."""

    model_config = ConfigDict(use_enum_values=True)

    outcome_id: str
    name: str
    probability: Decimal | None = None
    best_bid: Decimal | None = None
    best_ask: Decimal | None = None
    last_price: Decimal | None = None
    spread: Decimal | None = None
    timestamp: str | None = None


class MarketSnapshot(BaseModel):
    """A normalized prediction-market snapshot across supported exchanges."""

    model_config = ConfigDict(use_enum_values=True)

    exchange: Exchange
    market_id: str
    event_id: str | None = None
    title: str
    category: str | None = None
    status: str
    close_time: str | None = None
    outcomes: list[OutcomeQuote] = Field(default_factory=list)
    volume_24h: Decimal | None = None
    total_volume: Decimal | None = None
    liquidity: Decimal | None = None
    raw: dict[str, Any] = Field(default_factory=dict)

    def primary_probability(self) -> Decimal | None:
        for outcome in self.outcomes:
            if outcome.name.lower() == "yes" and outcome.probability is not None:
                return outcome.probability
        if self.outcomes:
            return self.outcomes[0].probability
        return None

    def widest_spread(self) -> Decimal | None:
        spreads = [outcome.spread for outcome in self.outcomes if outcome.spread is not None]
        return max(spreads) if spreads else None


class ProbabilityMove(BaseModel):
    market_id: str
    outcome_id: str
    outcome_name: str
    previous_probability: Decimal | None
    current_probability: Decimal | None
    delta: Decimal | None
    abs_delta: Decimal | None
    direction: Literal["up", "down", "flat", "unknown"]
    momentum_label: Literal["sharp_up", "up", "flat", "down", "sharp_down", "unknown"]


class MarketSignal(BaseModel):
    market_id: str
    exchange: Exchange
    title: str
    score: Decimal
    signals: list[str] = Field(default_factory=list)
    rationale: str
    risk_flags: list[str] = Field(default_factory=list)
    probability_moves: list[ProbabilityMove] = Field(default_factory=list)
    snapshot: MarketSnapshot


class MatchedMarketPair(BaseModel):
    """A cross-exchange match between two markets representing the same real-world event."""

    left: MarketSnapshot
    right: MarketSnapshot
    title_similarity: Decimal
    close_time_compatible: bool
    match_confidence: Decimal


class CrossExchangeMismatch(BaseModel):
    """A detected probability gap between matched cross-exchange markets."""

    pair: MatchedMarketPair
    yes_gap: Decimal
    signal_label: str
