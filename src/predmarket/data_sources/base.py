from __future__ import annotations

from typing import Protocol

from predmarket.models import MarketSnapshot


class MarketDataSource(Protocol):
    def fetch_markets(self, limit: int = 100) -> list[MarketSnapshot]:
        """Fetch and normalize a market snapshot list."""
