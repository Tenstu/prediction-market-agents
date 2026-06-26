from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation
from typing import Any

from predmarket.models import MarketSnapshot, OutcomeQuote

ZERO = Decimal("0")
ONE = Decimal("1")


def _as_decimal(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _as_probability(value: Any) -> Decimal | None:
    decimal = _as_decimal(value)
    if decimal is None:
        return None
    if decimal > ONE:
        return decimal / Decimal("100")
    return decimal


def _first_decimal(payload: dict[str, Any], *keys: str) -> Decimal | None:
    for key in keys:
        decimal = _as_decimal(payload.get(key))
        if decimal is not None:
            return decimal
    return None


def _first_probability(payload: dict[str, Any], *keys: str) -> Decimal | None:
    for key in keys:
        probability = _as_probability(payload.get(key))
        if probability is not None:
            return probability
    return None


def _parse_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return [part.strip() for part in value.split(",") if part.strip()]
        return parsed if isinstance(parsed, list) else []
    return []


def _spread(best_bid: Decimal | None, best_ask: Decimal | None) -> Decimal | None:
    if best_bid is None or best_ask is None:
        return None
    return best_ask - best_bid


def _midpoint(best_bid: Decimal | None, best_ask: Decimal | None) -> Decimal | None:
    if best_bid is None or best_ask is None:
        return None
    return (best_bid + best_ask) / Decimal("2")


def _polymarket_status(payload: dict[str, Any]) -> str:
    if payload.get("closed") is True:
        return "closed"
    if payload.get("active") is False:
        return "inactive"
    return str(payload.get("status") or "open")


def normalize_polymarket_market(payload: dict[str, Any]) -> MarketSnapshot:
    outcomes = _parse_list(payload.get("outcomes"))
    prices = _parse_list(payload.get("outcomePrices"))
    token_ids = _parse_list(payload.get("clobTokenIds"))

    quotes: list[OutcomeQuote] = []
    for index, name in enumerate(outcomes):
        probability = _as_probability(prices[index]) if index < len(prices) else None
        outcome_id = (
            str(token_ids[index]) if index < len(token_ids) else f"{payload.get('id')}:{name}"
        )
        quotes.append(
            OutcomeQuote(
                outcome_id=outcome_id,
                name=str(name),
                probability=probability,
                last_price=probability,
            )
        )

    return MarketSnapshot(
        exchange="polymarket",
        market_id=str(payload.get("id") or payload.get("conditionId")),
        event_id=str(payload.get("conditionId") or payload.get("eventId") or ""),
        title=str(payload.get("question") or payload.get("title") or ""),
        category=payload.get("category"),
        status=_polymarket_status(payload),
        close_time=payload.get("endDate") or payload.get("end_date"),
        outcomes=quotes,
        volume_24h=_first_decimal(payload, "volume24hr", "volume24h", "volume_24h"),
        total_volume=_first_decimal(payload, "volumeNum", "volume"),
        liquidity=_first_decimal(payload, "liquidityNum", "liquidity"),
        raw=payload,
    )


def normalize_kalshi_market(payload: dict[str, Any]) -> MarketSnapshot:
    yes_bid = _first_probability(payload, "yes_bid_dollars", "yes_bid")
    yes_ask = _first_probability(payload, "yes_ask_dollars", "yes_ask")
    yes_last = _first_probability(payload, "last_price_dollars", "last_price")
    yes_probability = yes_last or _midpoint(yes_bid, yes_ask)

    no_bid = ONE - yes_ask if yes_ask is not None else None
    no_ask = ONE - yes_bid if yes_bid is not None else None
    no_last = ONE - yes_last if yes_last is not None else None
    no_probability = no_last or _midpoint(no_bid, no_ask)

    ticker = str(payload.get("ticker") or "")
    quotes = [
        OutcomeQuote(
            outcome_id=f"{ticker}:YES",
            name="Yes",
            probability=yes_probability,
            best_bid=yes_bid,
            best_ask=yes_ask,
            last_price=yes_last,
            spread=_spread(yes_bid, yes_ask),
        ),
        OutcomeQuote(
            outcome_id=f"{ticker}:NO",
            name="No",
            probability=no_probability,
            best_bid=no_bid,
            best_ask=no_ask,
            last_price=no_last,
            spread=_spread(no_bid, no_ask),
        ),
    ]

    return MarketSnapshot(
        exchange="kalshi",
        market_id=ticker,
        event_id=payload.get("event_ticker"),
        title=str(payload.get("title") or payload.get("subtitle") or ticker),
        category=payload.get("category"),
        status=str(payload.get("status") or "unknown"),
        close_time=payload.get("close_time"),
        outcomes=quotes,
        volume_24h=_first_decimal(payload, "volume_24h", "volume_24h_fp", "volume_24h_dollars"),
        total_volume=_first_decimal(payload, "volume", "volume_fp"),
        liquidity=_first_decimal(payload, "liquidity_dollars", "liquidity"),
        raw=payload,
    )
