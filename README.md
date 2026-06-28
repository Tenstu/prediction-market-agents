# Prediction Market Agents

<!-- x-release-please-set-version: badge placeholder, see ci.yml -->
![CI](https://github.com/Tenstu/prediction-market-agents/actions/workflows/ci.yml/badge.svg)

Lightweight prediction-market data adapters and analysis framework for Polymarket and Kalshi. The project is inspired by the layered architecture of TradingAgents, but is intentionally small: read-only data ingestion, normalization, cross-exchange signal analysis, and a structured agent judgment layer.

Unlike TradingAgents (a general multi-agent trading framework), this project focuses on a specific prediction-market problem: **cross-exchange mismatch detection** — identifying probability gaps between the same event listed on Polymarket and Kalshi, and surfacing them as audit signals.

Educational and research use only. This repository does not trade, sign requests, manage wallets, or provide financial advice.

> **For take-home reviewers**: the [5-minute path](#5-minute-reviewer-path) and
> [scoring guide](docs/scoring.md) below let you verify the project with no API
> key and no network access.

## What It Does

- Fetches read-only market snapshots from Polymarket Gamma and Kalshi public market data APIs.
- Normalizes provider payloads into a shared `MarketSnapshot` / `OutcomeQuote` schema.
- Filters liquid, tighter-spread markets and tracks probability movement between snapshots.
- Detects `probability_jump`, `volume_spike`, `wide_spread`, and `low_liquidity`.
- Matches markets across exchanges by title similarity and close-time proximity (`MarketMatcher`).
- Detects `cross_exchange_mismatch` signals — probability gaps between matched Polymarket/Kalshi pairs — with spread/liquidity suppression to avoid false positives.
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

Optional local run storage is a sidecar, not part of the default demo contract:

```powershell
python -m predmarket.cli demo --fixtures examples/fixtures --out examples/outputs `
  --storage-dir .pytest_tmp/storage-review --run-id reviewer-demo
```

That writes `manifest.json` plus JSONL evidence for `raw`, `normalized`,
`signals`, `decisions`, `matched_pairs`, and `mismatches` under
`<storage-dir>/<run_id>/`.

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
| Polymarket CLOB | `https://clob.polymarket.com` | Future opt-in read-only price/order book extensions | Read endpoints no; trading yes |
| Kalshi Market Data | `https://external-api.kalshi.com/trade-api/v2` | Open market snapshots | No |
| Kalshi WebSocket | `wss://external-api-ws.kalshi.com/trade-api/ws/v2` | Future opt-in streaming extension | Yes |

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
  B --> M["MarketMatcher"]
  M --> X["MismatchDetector"]
  X --> E
  E --> G["RuleBasedJudge"]
  G --> H["JSON + Markdown report"]
```

## Example Signals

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

```json
{
  "market_id": "pm-agi-2027",
  "exchange": "polymarket",
  "score": "0.70",
  "signals": ["cross_exchange_mismatch:polymarket=0.35|kalshi=0.55|gap=0.20"],
  "risk_flags": [],
  "rationale": "1 signals detected; 0 risk flags detected."
}
```

## Repository Layout

```text
src/predmarket/
  data_sources/   # Polymarket and Kalshi REST adapters + typed errors
  normalize/      # Provider payload mappers
  analysis/       # Filters, tracking, anomalies, scoring, matching
  agents/         # Prompt and structured decision layer
  reports/        # Markdown rendering
  storage.py      # Opt-in local manifest + JSONL evidence capture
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

- WebSocket streaming snapshot ingestion.
- Optional LLM-backed judge producing structured `AgentDecision` output.
- Richer storage querying and backtesting on top of the storage MVP.

## How Cross-Exchange Mismatch Detection Works

The `MarketMatcher` identifies markets across Polymarket and Kalshi that
likely refer to the same real-world event:

1. **Title normalisation** — lowercases, strips punctuation, removes common
   question words, and extracts meaningful tokens (including short acronyms
   like "AI", "AGI").
2. **Jaccard similarity** — computes token-set overlap between the two titles.
3. **Close-time proximity** — checks whether the market close dates fall within
   a configurable tolerance (default 30 days).
4. **Match confidence** — `0.60 × title_similarity + 0.40` (if close-time
   compatible). Only pairs above a minimum confidence threshold are kept.
5. **Best-pair assignment** — each market is matched to at most one partner,
   keeping the highest-confidence pairing.

The `MismatchDetector` then evaluates each matched pair:

- Computes the absolute "Yes" probability gap between the two exchanges.
- **Suppresses** the signal when either side has low liquidity (< $100) or a
  wide spread (> $0.15), since those prices are unreliable.
- Surfaces a `cross_exchange_mismatch` signal label (e.g.
  `cross_exchange_mismatch:polymarket=0.35|kalshi=0.55|gap=0.20`) that is
  appended to the market's signal list and scored with a +0.15 bonus.

This is a **read-only audit signal**, not an arbitrage recommendation. The
judge adds "Verify event definitions match across exchanges" to the
next-actions list when a mismatch is detected.

## Author / Resume

See `resume/resume.md`.
