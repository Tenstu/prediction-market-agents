from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import httpx

from predmarket.config import load_settings
from predmarket.models import MarketSnapshot
from predmarket.normalize.mapper import normalize_kalshi_market


class KalshiDataSource:
    """Read-only Kalshi public market data adapter."""

    def __init__(
        self,
        client: httpx.Client | None = None,
        base_url: str | None = None,
        timeout: float | None = None,
    ) -> None:
        settings = load_settings()
        self.base_url = (base_url or settings.kalshi_base_url).rstrip("/")
        self._owns_client = client is None
        self.client = client or httpx.Client(timeout=timeout or settings.http_timeout)

    def fetch_markets(self, limit: int = 100) -> list[MarketSnapshot]:
        response = self.client.get(
            f"{self.base_url}/markets",
            params={"status": "open", "limit": str(limit)},
        )
        response.raise_for_status()
        payload = response.json()
        rows = payload.get("markets", payload) if isinstance(payload, dict) else payload
        return [normalize_kalshi_market(row) for row in _iter_dicts(rows)]

    def close(self) -> None:
        if self._owns_client:
            self.client.close()


def _iter_dicts(rows: Any) -> Iterable[dict[str, Any]]:
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict)]
