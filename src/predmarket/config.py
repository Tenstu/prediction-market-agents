from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    http_timeout: float = 10.0
    polymarket_base_url: str = "https://gamma-api.polymarket.com"
    kalshi_base_url: str = "https://external-api.kalshi.com/trade-api/v2"


def load_settings() -> Settings:
    return Settings(
        http_timeout=float(os.getenv("PREDMARKET_HTTP_TIMEOUT", "10")),
        polymarket_base_url=os.getenv(
            "PREDMARKET_POLYMARKET_BASE_URL", Settings.polymarket_base_url
        ),
        kalshi_base_url=os.getenv("PREDMARKET_KALSHI_BASE_URL", Settings.kalshi_base_url),
    )
