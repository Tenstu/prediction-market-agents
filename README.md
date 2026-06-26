# Prediction Market Agents

<!-- x-release-please-set-version: badge placeholder, see ci.yml -->
![CI](https://github.com/Tenstu/prediction-market-agents/actions/workflows/ci.yml/badge.svg)

Lightweight prediction-market data adapters and analysis framework for Polymarket and Kalshi. The project is inspired by the layered architecture of TradingAgents, but is intentionally small: read-only data ingestion, normalization, signal analysis, and a structured agent judgment layer.

Educational and research use only. This repository does not trade, sign requests, manage wallets, or provide financial advice.

> **For take-home reviewers**: the [5-minute path](#5-minute-reviewer-path) and
> [scoring guide](docs/scoring.md) below let you verify the project with no API
> key and no network access.

## What It Does

- Fetches read-only market snapshots from Polymarket Gamma and Kalshi public market data APIs.
- Normalizes provider payloads into a shared `MarketSnapshot` / `OutcomeQuote` schema.
- Filters liquid, tighter-spread markets and tracks probability movement between snapshots.
- Detects `probability_jump`, `volume_spike`, `wide_spread`, and `low_liquidity`.
- Produces a deterministic `AgentDecision` JSON object: `watch`, `investigate`, or `ignore`.
- Runs a fixture-first offline demo so tests and examples never depend on live API availability.

## 5-Minute Reviewer Path

```powershell
python -m pip install -e ".[dev]"

# 1. Reproducibility + offline-safe + no-traceback in one run (no network, no key)
python -B -m pytest -p no:cacheprovider

# 2. Lint clean
python -m ruff check .

# 3. Inspect the deterministic demo artifacts
python -m predmarket.cli demo --fixtures examples/fixtures --out examples/outputs
```

Generated files:

- `examples/outputs/market_snapshot.json`
- `examples/outputs/signals.json`
- `examples/outputs/agent_decision.json`
- `examples/outputs/report.md`

## Live Demo / Offline Fallback

`predmarket fetch` reads live read-only snapshots. It is the only networked
command and is optional — on restricted networks it prints a clear one-line error
and exits non-zero, never a traceback. The `demo` command is the fully offline
equivalent and produces the same artifact shapes.

```powershell
# Optional and networked; allowed to fail cleanly on restricted networks.
python -m predmarket.cli fetch --exchange all --limit 20 --out examples/outputs/live_snapshot.json
```

## Harness Guarantees

The harness makes six explicit guarantees, each enforceable and verifiable:

1. **Deterministic output** — `run_demo` is a pure function of fixture inputs.
2. **Offline-safe by default** — the default test suite opens no socket, needs no key.
3. **No traceback on bad input** — adapters wrap timeout/HTTP/JSON/shape errors into `MarketDataError`; the fixture loader strict-fails instead of emitting empty reports.
4. **Regression contract** — four golden artifacts are committed under `tests/golden/demo/` and byte-compared on every run.
5. **No repo pollution** — pytest writes to the OS temp dir by default, not into the repo.
6. **No trading surface** — read-only snapshot and analysis only.

Full enforcement and verification matrix: [docs/harness.md](docs/harness.md).
Reviewer scoring guide: [docs/scoring.md](docs/scoring.md).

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
  data_sources/   # Polymarket and Kalshi REST adapters + typed errors
  normalize/      # Provider payload mappers
  analysis/       # Filters, tracking, anomalies, scoring
  agents/         # Prompt and structured decision layer
  reports/        # Markdown rendering
tests/
  golden/demo/    # Committed regression contract (4 artifacts)
examples/
  fixtures/       # Deterministic sample provider payloads
  outputs/        # Regenerated demo outputs
docs/             # Architecture, schema, harness, scoring notes
resume/           # Author resume
.github/          # CI workflow
```

## Roadmap

Explicitly **not yet implemented** (kept here, not in the feature list):

- `cross_exchange_mismatch` detection across Polymarket/Kalshi on the same event.
- WebSocket streaming snapshot ingestion.
- Optional LLM-backed judge producing structured `AgentDecision` output.
- Historical snapshot storage for richer signal backtesting.

## Author / Resume

See `resume/resume.md`.
