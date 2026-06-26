# API Sources

This repository uses read-only public market data.

| Exchange | Default base URL | First-version usage | Auth |
| --- | --- | --- | --- |
| Polymarket | `https://gamma-api.polymarket.com` | `GET /markets?active=true&closed=false&limit=...` for market discovery and metadata | Not required for this endpoint |
| Polymarket CLOB | `https://clob.polymarket.com` | Future extension for price, spread, book, trades, and history read endpoints | Not required for read endpoints, required for trading |
| Kalshi | `https://external-api.kalshi.com/trade-api/v2` | `GET /markets?status=open&limit=...` for market snapshots | Not required for public market data |
| Kalshi WebSocket | `wss://external-api-ws.kalshi.com/trade-api/ws/v2` | Phase 2 only | Requires API key signing |

References:

- Polymarket docs: <https://docs.polymarket.com/>
- Polymarket CLOB docs: <https://docs.polymarket.com/developers/CLOB/introduction>
- Kalshi docs: <https://docs.kalshi.com/>
- TradingAgents reference project: <https://github.com/TauricResearch/TradingAgents>

Important boundary: this project does not place orders, sign requests, manage wallets, or provide financial advice.
