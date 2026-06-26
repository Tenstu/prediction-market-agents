import httpx

from predmarket.data_sources.kalshi import KalshiDataSource
from predmarket.data_sources.polymarket import PolymarketDataSource


def test_polymarket_data_source_fetches_gamma_markets_and_normalizes():
    seen_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_requests.append(request)
        return httpx.Response(
            200,
            json=[
                {
                    "id": "pm-1",
                    "conditionId": "cond-1",
                    "question": "Will rain fall tomorrow?",
                    "active": True,
                    "closed": False,
                    "outcomes": '["Yes", "No"]',
                    "outcomePrices": '["0.31", "0.69"]',
                    "volume24hr": "12",
                    "liquidityNum": "50",
                }
            ],
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    source = PolymarketDataSource(client=client, base_url="https://gamma-api.polymarket.com")

    markets = source.fetch_markets(limit=2)

    assert len(markets) == 1
    assert markets[0].exchange == "polymarket"
    assert markets[0].market_id == "pm-1"
    assert seen_requests[0].url.path == "/markets"
    assert dict(seen_requests[0].url.params) == {
        "active": "true",
        "closed": "false",
        "limit": "2",
    }


def test_kalshi_data_source_fetches_open_markets_and_normalizes():
    seen_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_requests.append(request)
        return httpx.Response(
            200,
            json={
                "markets": [
                    {
                        "ticker": "KX-RAIN",
                        "event_ticker": "KX-WEATHER",
                        "title": "Rain tomorrow?",
                        "status": "open",
                        "yes_bid_dollars": "0.30",
                        "yes_ask_dollars": "0.34",
                        "last_price_dollars": "0.32",
                        "volume": 900,
                        "liquidity_dollars": "1000",
                    }
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    source = KalshiDataSource(client=client, base_url="https://external-api.kalshi.com/trade-api/v2")

    markets = source.fetch_markets(limit=2)

    assert len(markets) == 1
    assert markets[0].exchange == "kalshi"
    assert markets[0].market_id == "KX-RAIN"
    assert seen_requests[0].url.path == "/trade-api/v2/markets"
    assert dict(seen_requests[0].url.params) == {"status": "open", "limit": "2"}
