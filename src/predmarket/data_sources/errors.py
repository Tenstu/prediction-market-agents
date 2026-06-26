"""Typed errors for the data-source layer.

Adapters translate low-level transport and parsing failures into this hierarchy
so callers (CLI, tests) can render friendly messages instead of tracebacks.

Hierarchy::

    MarketDataError
      ├── DataSourceTimeout        # network/read/connect timeout
      ├── DataSourceHttpError      # non-2xx HTTP status
      └── DataSourceInvalidPayload # malformed JSON or unexpected payload shape
"""

from __future__ import annotations


class MarketDataError(Exception):
    """Base class for all data-source failures. Carries a human-readable message."""

    def __init__(self, message: str, *, exchange: str | None = None) -> None:
        super().__init__(message)
        self.exchange = exchange

    def __str__(self) -> str:
        if self.exchange:
            return f"[{self.exchange}] {self.args[0]}"
        return str(self.args[0])


class DataSourceTimeout(MarketDataError):
    """The exchange did not respond within the configured timeout."""


class DataSourceHttpError(MarketDataError):
    """The exchange returned a non-success HTTP status code."""

    def __init__(self, message: str, *, status_code: int, exchange: str | None = None) -> None:
        super().__init__(message, exchange=exchange)
        self.status_code = status_code


class DataSourceInvalidPayload(MarketDataError):
    """The response body could not be parsed or did not match the expected shape."""
