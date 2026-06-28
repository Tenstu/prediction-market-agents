import httpx
import pytest

from predmarket.data_sources.errors import (
    DataSourceHttpError,
    DataSourceInvalidPayload,
    DataSourceTimeout,
)
from predmarket.data_sources.kalshi import KalshiDataSource
from predmarket.data_sources.polymarket import PolymarketDataSource


def _client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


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


# --- Error handling: every transport/parse failure maps to a typed error, never a traceback. ---


@pytest.mark.parametrize(
    "source_cls, base_url",
    [
        (PolymarketDataSource, "https://gamma-api.polymarket.com"),
        (KalshiDataSource, "https://external-api.kalshi.com/trade-api/v2"),
    ],
)
def test_timeout_is_wrapped_as_datasource_timeout(source_cls, base_url):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("simulated", request=request)

    source = source_cls(client=_client(handler), base_url=base_url)
    with pytest.raises(DataSourceTimeout) as exc_info:
        source.fetch_markets(limit=1)
    assert exc_info.value.exchange in {"polymarket", "kalshi"}


@pytest.mark.parametrize(
    "source_cls, base_url",
    [
        (PolymarketDataSource, "https://gamma-api.polymarket.com"),
        (KalshiDataSource, "https://external-api.kalshi.com/trade-api/v2"),
    ],
)
def test_http_error_status_is_wrapped(source_cls, base_url):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="unavailable")

    source = source_cls(client=_client(handler), base_url=base_url)
    with pytest.raises(DataSourceHttpError) as exc_info:
        source.fetch_markets(limit=1)
    assert exc_info.value.status_code == 503


@pytest.mark.parametrize(
    "source_cls, base_url",
    [
        (PolymarketDataSource, "https://gamma-api.polymarket.com"),
        (KalshiDataSource, "https://external-api.kalshi.com/trade-api/v2"),
    ],
)
def test_invalid_json_is_wrapped(source_cls, base_url):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<<not json>>")

    source = source_cls(client=_client(handler), base_url=base_url)
    with pytest.raises(DataSourceInvalidPayload):
        source.fetch_markets(limit=1)


@pytest.mark.parametrize(
    "source_cls, base_url",
    [
        (PolymarketDataSource, "https://gamma-api.polymarket.com"),
        (KalshiDataSource, "https://external-api.kalshi.com/trade-api/v2"),
    ],
)
def test_unexpected_payload_shape_is_wrapped(source_cls, base_url):
    def handler(request: httpx.Request) -> httpx.Response:
        # A bare string is neither a list nor {"markets": [...]}.
        return httpx.Response(200, json="unexpected")

    source = source_cls(client=_client(handler), base_url=base_url)
    with pytest.raises(DataSourceInvalidPayload):
        source.fetch_markets(limit=1)


@pytest.mark.parametrize(
    "source_cls, base_url, payload",
    [
        (PolymarketDataSource, "https://gamma-api.polymarket.com", ["not an object"]),
        (
            KalshiDataSource,
            "https://external-api.kalshi.com/trade-api/v2",
            {"markets": ["not an object"]},
        ),
    ],
)
def test_non_object_market_rows_are_rejected(source_cls, base_url, payload):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    source = source_cls(client=_client(handler), base_url=base_url)
    with pytest.raises(DataSourceInvalidPayload) as exc_info:
        source.fetch_markets(limit=1)
    assert "row 0" in str(exc_info.value)


@pytest.mark.parametrize(
    "source_cls, base_url, payload, expected",
    [
        (
            PolymarketDataSource,
            "https://gamma-api.polymarket.com",
            [{"question": "Missing identifiers?"}],
            "id/conditionId",
        ),
        (
            KalshiDataSource,
            "https://external-api.kalshi.com/trade-api/v2",
            {"markets": [{"title": "Missing ticker?"}]},
            "ticker",
        ),
    ],
)
def test_market_rows_missing_provider_identifiers_are_rejected(
    source_cls, base_url, payload, expected
):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    source = source_cls(client=_client(handler), base_url=base_url)
    with pytest.raises(DataSourceInvalidPayload) as exc_info:
        source.fetch_markets(limit=1)
    assert expected in str(exc_info.value)


def test_connection_error_is_wrapped_as_http_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route", request=request)

    source = PolymarketDataSource(
        client=_client(handler), base_url="https://gamma-api.polymarket.com"
    )
    with pytest.raises(DataSourceHttpError):
        source.fetch_markets(limit=1)
