# Prediction Market Agents

![CI](https://github.com/Tenstu/prediction-market-agents/actions/workflows/ci.yml/badge.svg)

Lightweight prediction-market data adapters and analysis framework for Polymarket and Kalshi. The project is inspired by the layered architecture of TradingAgents, but is intentionally small: read-only data ingestion, normalization, cross-exchange signal analysis, and a structured agent judgment layer.

Unlike TradingAgents (a general multi-agent trading framework), this project focuses on a specific prediction-market problem: **cross-exchange mismatch detection** — identifying probability gaps between the same event listed on Polymarket and Kalshi, and surfacing them as audit signals.

Educational and research use only. This repository does not trade, sign requests, manage wallets, or provide financial advice.

> **For take-home reviewers**: the [5-minute path](#5-minute-reviewer-path)
> below lets you verify the project with no API key and no network access.

## Project Story

Prediction markets can list the same real-world event on multiple exchanges,
but the listings rarely line up perfectly: titles differ, close dates drift,
liquidity varies, and bid/ask spreads can make a raw probability gap misleading.
This project turns that messy comparison into a small, auditable pipeline.

The core workflow is:

```text
fixtures or read-only live snapshots
  -> normalize Polymarket / Kalshi payloads into one schema
  -> track probability, liquidity, volume, and spread signals
  -> match likely same-event markets across exchanges
  -> suppress unreliable gaps from low-liquidity or wide-spread books
  -> emit structured decisions and reviewer-friendly artifacts
```

The signature signal is `cross_exchange_mismatch`, for example
`cross_exchange_mismatch:polymarket=0.35|kalshi=0.55|gap=0.20`. It means
"investigate whether these two market definitions and prices disagree"; it does
not mean "place a trade".

For an interviewer, the important engineering story is not a large trading
system. It is scope discipline: a deterministic offline harness, byte-level
golden artifacts, typed provider boundaries, a local storage sidecar for audit
evidence, and explicit refusal to add orders, signing, wallets, portfolio
management, or financial advice.

## What It Does

- Fetches read-only market snapshots from Polymarket Gamma and Kalshi public market data APIs.
- Normalizes provider payloads into a shared `MarketSnapshot` / `OutcomeQuote` schema.
- Filters liquid, tighter-spread markets and tracks probability movement between snapshots.
- Detects `probability_jump`, `volume_spike`, `wide_spread`, and `low_liquidity`.
- Matches markets across exchanges by title similarity and close-time proximity (`MarketMatcher`).
- Detects `cross_exchange_mismatch` signals — probability gaps between matched Polymarket/Kalshi pairs — with spread/liquidity suppression to avoid false positives.
- Produces a deterministic `AgentDecision` JSON object: `watch`, `investigate`, or `ignore`.
- Runs a fixture-first offline demo so tests and examples never depend on live API availability.

## Quick Start From Fresh Clone

This section is the full new-user path: clone, create a virtual environment,
install, and verify the CLI. It needs **no API key and no network** beyond the
one-time package install and the `git clone`.

Prerequisites: Python **3.11+**, `git`, and a shell — `PowerShell` on Windows
or `bash` on macOS/Linux.

### Windows (PowerShell)

```powershell
git clone https://github.com/Tenstu/prediction-market-agents.git
cd prediction-market-agents
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
predmarket --help
```

### macOS / Linux (bash)

```bash
git clone https://github.com/Tenstu/prediction-market-agents.git
cd prediction-market-agents
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
predmarket --help
```

The editable install (`pip install -e ".[dev]"`) also exposes a `predmarket`
console script, so `predmarket ...` and `python -m predmarket.cli ...` are
equivalent. The rest of this README uses the `python -m predmarket.cli` form,
since it works even before the console script is on `PATH`.

### Run the offline demo (no key, no network)

```powershell
python -m predmarket.cli demo --fixtures examples/fixtures --out examples/outputs
```

This regenerates four deterministic artifacts in `examples/outputs/`:
`market_snapshot.json`, `signals.json`, `agent_decision.json`, and `report.md`.
See the [5-Minute Reviewer Path](#5-minute-reviewer-path) below for the full
verify flow.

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
  --storage-dir .pytest_tmp/storage-local --run-id local-demo
```

That writes `manifest.json` plus JSONL evidence for `raw`, `normalized`,
`signals`, `decisions`, `matched_pairs`, and `mismatches` under
`<storage-dir>/<run_id>/`.

## Live Demo / Offline Fallback

`predmarket fetch` reads live read-only snapshots. It is the only networked
command and is optional. Provider/network failures are reported as clear CLI
errors instead of Python tracebacks; with `--exchange all`, partial provider
success is still written and failed providers are reported as warnings. The
`demo` command is the fully offline equivalent and produces the same artifact
shapes.

```powershell
# Optional and networked; allowed to fail cleanly on restricted networks.
python -m predmarket.cli fetch --exchange all --limit 20 --out examples/outputs/live_snapshot.json
```

## Configuration

The fixture-first `demo` and the full test suite **ignore live API
configuration entirely** — they never read these variables. The settings below
only affect the optional, networked `predmarket fetch` command.

`.env.example` is a **template**, not an auto-loaded file. Copying it to `.env`
has no effect on its own: the CLI reads variables from the process environment
via `os.getenv(...)` in `src/predmarket/config.py`. There is no `python-dotenv`
dependency and no silent environment loading, by design.

| Variable | Default | Purpose |
| --- | --- | --- |
| `PREDMARKET_HTTP_TIMEOUT` | `10` | Per-request HTTP timeout (seconds) for live `fetch`. |
| `PREDMARKET_POLYMARKET_BASE_URL` | `https://gamma-api.polymarket.com` | Polymarket Gamma base URL for live `fetch`. |
| `PREDMARKET_KALSHI_BASE_URL` | `https://external-api.kalshi.com/trade-api/v2` | Kalshi public market-data base URL for live `fetch`. |

Set them manually in your shell before running `fetch`:

```powershell
$env:PREDMARKET_HTTP_TIMEOUT = "10"
```

```bash
export PREDMARKET_HTTP_TIMEOUT=10
```

## Harness Guarantees

The harness makes six explicit guarantees, each enforceable and verifiable:

1. **Deterministic output** — `run_demo` is a pure function of fixture inputs.
2. **Offline-safe by default** — the default test suite opens no socket, needs no key.
3. **No traceback on bad input** — adapters wrap timeout/HTTP/JSON/shape errors into `MarketDataError`; the fixture loader strict-fails instead of emitting empty reports.
4. **Regression contract** — four golden artifacts are committed under `tests/golden/demo/` and byte-compared on every run.
5. **No repo pollution** — pytest writes to the OS temp dir by default, not into the repo.
6. **No trading surface** — read-only snapshot and analysis only.

The 5-minute reviewer path above exercises these guarantees through the offline
test suite, lint check, and deterministic demo artifact generation.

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

## Troubleshooting

- **`predmarket: command not found`** — the console script is not on `PATH`.
  Either activate the virtualenv first (`.venv\Scripts\Activate.ps1` /
  `source .venv/bin/activate`) or use the equivalent `python -m predmarket.cli
  ...`, which works without the console script.
- **`predmarket` installs but demo needs a key** — it does not. The default
  `demo` command is fully offline and fixture-based; only the optional `fetch`
  command is networked. If `fetch` fails on a restricted network, that is
  expected and non-blocking — the offline demo is the authoritative review path.
- **Python version mismatch / `pip install` fails** — this project requires
  Python **3.11+** (`requires-python = ">=3.11"`). Confirm with `python
  --version` and create the venv against an explicit interpreter (`py -3.11` on
  Windows, `python3.11` on macOS/Linux).
- **Virtualenv activation did nothing** — on PowerShell, a locked-down
  execution policy blocks `Activate.ps1`. Either run
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use
  `.\.venv\Scripts\Activate.ps1` from an elevated shell, or skip activation and
  call the venv Python directly (`.venv\Scripts\python.exe`).
- **`pytest` fails with a `PermissionError` on the OS temp directory
  (Windows)** — this is an environment ACL issue, not a project bug. Run the
  suite against a repo-local, gitignored basetemp instead:

  ```powershell
  if (!(Test-Path ".pytest_tmp")) { New-Item -ItemType Directory -Path ".pytest_tmp" | Out-Null }
  python -B -m pytest -q -p no:cacheprovider --basetemp=.pytest_tmp/pytest-local
  ```

- **`.env` does not seem to take effect** — correct by design. `.env` is a
  template; see [Configuration](#configuration). Export the variables in your
  shell, or copy the values into your environment manually.

## Author / Resume

See `resume/resume.md`.
