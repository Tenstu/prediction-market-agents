from decimal import Decimal

from predmarket.normalize.mapper import normalize_kalshi_market, normalize_polymarket_market


def test_normalize_polymarket_market_maps_outcome_prices_and_market_metrics():
    payload = {
        "id": "pm-1",
        "conditionId": "cond-1",
        "question": "Will the Fed cut rates in July?",
        "category": "Economics",
        "active": True,
        "closed": False,
        "endDate": "2026-07-31T00:00:00Z",
        "outcomes": '["Yes", "No"]',
        "outcomePrices": '["0.61", "0.39"]',
        "clobTokenIds": '["token-yes", "token-no"]',
        "volume24hr": "1234.50",
        "volumeNum": "98765.43",
        "liquidityNum": "4567.89",
    }

    market = normalize_polymarket_market(payload)

    assert market.exchange == "polymarket"
    assert market.market_id == "pm-1"
    assert market.event_id == "cond-1"
    assert market.title == "Will the Fed cut rates in July?"
    assert market.category == "Economics"
    assert market.status == "open"
    assert market.volume_24h == Decimal("1234.50")
    assert market.total_volume == Decimal("98765.43")
    assert market.liquidity == Decimal("4567.89")
    assert market.raw == payload
    assert [outcome.name for outcome in market.outcomes] == ["Yes", "No"]
    assert market.outcomes[0].outcome_id == "token-yes"
    assert market.outcomes[0].probability == Decimal("0.61")
    assert market.outcomes[0].last_price == Decimal("0.61")


def test_normalize_kalshi_market_maps_yes_and_no_quotes_from_dollar_fields():
    payload = {
        "ticker": "KX-FEDCUT-26JUL",
        "event_ticker": "KX-FEDCUT",
        "title": "Fed cuts rates by July?",
        "category": "Economics",
        "status": "open",
        "close_time": "2026-07-31T00:00:00Z",
        "yes_bid_dollars": "0.58",
        "yes_ask_dollars": "0.62",
        "last_price_dollars": "0.60",
        "volume_24h": 120,
        "volume": 4100,
        "liquidity_dollars": "2200.00",
    }

    market = normalize_kalshi_market(payload)

    assert market.exchange == "kalshi"
    assert market.market_id == "KX-FEDCUT-26JUL"
    assert market.event_id == "KX-FEDCUT"
    assert market.title == "Fed cuts rates by July?"
    assert market.volume_24h == Decimal("120")
    assert market.total_volume == Decimal("4100")
    assert market.liquidity == Decimal("2200.00")
    assert [outcome.name for outcome in market.outcomes] == ["Yes", "No"]
    yes = market.outcomes[0]
    no = market.outcomes[1]
    assert yes.best_bid == Decimal("0.58")
    assert yes.best_ask == Decimal("0.62")
    assert yes.last_price == Decimal("0.60")
    assert yes.probability == Decimal("0.60")
    assert yes.spread == Decimal("0.04")
    assert no.best_bid == Decimal("0.38")
    assert no.best_ask == Decimal("0.42")
    assert no.probability == Decimal("0.40")
