from __future__ import annotations

from typing import Any

import httpx

from predmarket.config import load_settings
from predmarket.data_sources.errors import (
    DataSourceHttpError,
    DataSourceInvalidPayload,
    DataSourceTimeout,
)
from predmarket.models import MarketSnapshot
from predmarket.normalize.mapper import normalize_polymarket_market

EXCHANGE = "polymarket"


class PolymarketDataSource:
    """Read-only Polymarket Gamma market snapshot adapter."""

    def __init__(
        self,
        client: httpx.Client | None = None,
        base_url: str | None = None,
        timeout: float | None = None,
    ) -> None:
        settings = load_settings()
        self.base_url = (base_url or settings.polymarket_base_url).rstrip("/")
        self._owns_client = client is None
        self.client = client or httpx.Client(timeout=timeout or settings.http_timeout)

    def fetch_markets(self, limit: int = 100) -> list[MarketSnapshot]:
        try:
            response = self.client.get(
                f"{self.base_url}/markets",
                params={"active": "true", "closed": "false", "limit": str(limit)},
            )
        except httpx.TimeoutException as exc:
            raise DataSourceTimeout(
                f"Polymarket request timed out after {self.client.timeout.read}s.",
                exchange=EXCHANGE,
            ) from exc
        except httpx.HTTPError as exc:
            raise DataSourceHttpError(
                f"Could not reach Polymarket: {exc}", status_code=0, exchange=EXCHANGE
            ) from exc

        if response.status_code >= 400:
            raise DataSourceHttpError(
                f"Polymarket returned HTTP {response.status_code}.",
                status_code=response.status_code,
                exchange=EXCHANGE,
            )

        try:
            payload = response.json()
        except ValueError as exc:  # includes JSONDecodeError
            raise DataSourceInvalidPayload(
                "Polymarket response was not valid JSON.", exchange=EXCHANGE
            ) from exc

        # Polymarket may return a bare list or {"markets": [...]}; never assume
        # the payload is a dict (which would raise AttributeError on a bare value).
        if isinstance(payload, list):
            rows = payload
        elif isinstance(payload, dict):
            rows = payload.get("markets", [])
        else:
            rows = None
        if not isinstance(rows, list):
            raise DataSourceInvalidPayload(
                "Polymarket response payload was not a list or {markets: [...]} object.",
                exchange=EXCHANGE,
            )
        market_rows = _validate_market_rows(rows)
        return [normalize_polymarket_market(row) for row in market_rows]

    def close(self) -> None:
        if self._owns_client:
            self.client.close()


def _validate_market_rows(rows: list[Any]) -> list[dict[str, Any]]:
    market_rows: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise DataSourceInvalidPayload(
                f"Polymarket market row {index} was not an object.", exchange=EXCHANGE
            )
        if not (row.get("id") or row.get("conditionId")):
            raise DataSourceInvalidPayload(
                f"Polymarket market row {index} was missing id/conditionId.",
                exchange=EXCHANGE,
            )
        market_rows.append(row)
    return market_rows
