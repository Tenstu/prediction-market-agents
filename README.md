# Prediction Market Agents

Lightweight prediction-market data adapters and analysis framework for Polymarket and Kalshi. The project is inspired by the layered architecture of TradingAgents, but the first version is intentionally small: read-only data ingestion, normalization, signal analysis, and a structured agent judgment layer.

Educational and research use only. This repository does not trade, sign requests, manage wallets, or provide financial advice.

## What It Does

- Fetches read-only market snapshots from Polymarket Gamma and Kalshi public market data APIs.
- Normalizes provider payloads into a shared `MarketSnapshot` / `OutcomeQuote` schema.
- Filters liquid, tighter-spread markets and tracks probability movement between snapshots.
- Detects `probability_jump`, `volume_spike`, `wide_spread`, and `low_liquidity`.
- Produces a deterministic `AgentDecision` JSON object: `watch`, `investigate`, or `ignore`.
- Runs a fixture-first CLI demo so tests and examples do not depend on live API availability.

## Quick Start

```powershell
python -m pip install -e ".[dev]"
python -m pytest
python -m predmarket.cli demo --fixtures examples/fixtures --out examples/outputs
```

Generated files:

- `examples/outputs/market_snapshot.json`
- `examples/outputs/signals.json`
- `examples/outputs/agent_decision.json`
- `examples/outputs/report.md`

## API Boundary

| Provider | Endpoint family | First-version use | Auth |
| --- | --- | --- | --- |
| Polymarket Gamma | `https://gamma-api.polymarket.com` | Market discovery and metadata | No |
| Polymarket CLOB | `https://clob.polymarket.com` | Future price/order book extensions | Read endpoints no; trading yes |
| Kalshi Market Data | `https://external-api.kalshi.com/trade-api/v2` | Open market snapshots | No |
| Kalshi WebSocket | `wss://external-api-ws.kalshi.com/trade-api/ws/v2` | Future streaming extension | Yes |

## Data Model

```text
MarketSnapshot
  exchange, market_id, event_id, title, category, status, close_time
  outcomes: list[OutcomeQuote]
  volume_24h, total_volume, liquidity
  raw

OutcomeQuote
  outcome_id, name, probability, best_bid, best_ask, last_price, spread, timestamp
```

Decimals are kept as `Decimal` in Python models and serialized as JSON strings where needed.

## Pipeline

```mermaid
flowchart LR
  A["Polymarket / Kalshi REST"] --> B["Normalize"]
  F["Fixtures"] --> B
  B --> C["Value filters"]
  C --> D["Probability tracker"]
  D --> E["Anomaly detector"]
  E --> G["RuleBasedJudge"]
  G --> H["JSON + Markdown report"]
```

## Example Signal

```json
{
  "market_id": "pm-fed-july-cut",
  "exchange": "polymarket",
  "score": "0.85",
  "signals": ["probability_jump", "volume_spike"],
  "risk_flags": [],
  "rationale": "2 signals detected; 0 risk flags detected."
}
```

## Repository Layout

```text
src/predmarket/
  data_sources/   # Polymarket and Kalshi REST adapters
  normalize/      # Provider payload mappers
  analysis/       # Filters, tracking, anomalies, scoring
  agents/         # Prompt and structured decision layer
  reports/        # Markdown rendering
examples/
  fixtures/       # Deterministic sample provider payloads
  outputs/        # Regenerated demo outputs
docs/             # Architecture and schema notes
resume/           # Author resume placeholder
tests/            # Unit and CLI tests
```

## Author / Resume

See `resume/resume.md`. Replace the placeholder details with your own project, research, and engineering experience before publishing.
