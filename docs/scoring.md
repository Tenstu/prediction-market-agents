# Reviewer Scoring Guide

A take-home reviewer should be able to verify this project in about five minutes,
without an API key and without network access. This document maps the project to
common evaluation dimensions and gives the fastest verification path for each.

## 5-Minute Reviewer Path

```powershell
git clone <repo> && cd prediction-market-agents
python -m pip install -e ".[dev]"

# 1. Reproducibility + offline-safe + no-traceback, one command
python -B -m pytest -p no:cacheprovider            # 61 passed, no network, no key

# 2. Lint clean
python -m ruff check .                              # All checks passed

# 3. Inspect the deterministic demo artifacts
python -m predmarket.cli demo --fixtures examples/fixtures --out examples/outputs
```

All three steps run offline. The optional `fetch` command is the only networked
surface and is covered in [Live demo / Offline fallback](#live-demo--offline-fallback).

On local Windows machines where the OS temp directory is not readable by pytest,
run the same suite with an ignored project-local basetemp:

```powershell
if (!(Test-Path ".pytest_tmp")) { New-Item -ItemType Directory -Path ".pytest_tmp" | Out-Null }
python -B -m pytest -q -p no:cacheprovider --basetemp=.pytest_tmp/pytest-review
```

## Evaluation Dimension Map

| Dimension | What to look at | Fastest verification |
| --- | --- | --- |
| **Reproducibility** | Golden regression contract | `tests/test_golden_demo.py` byte-compares 4 artifacts; `git diff tests/golden/` is the regression baseline. |
| **Harness engineering** | Deterministic pipeline, no repo pollution | `docs/harness.md`; `pyproject.toml` no longer pins `--basetemp` into the repo. |
| **Error handling** | Fail-loud, no tracebacks | `data_sources/errors.py` + tests in `tests/test_data_sources.py` (timeout/HTTP/JSON/shape) and `tests/test_cli.py` (missing/bad fixture strict-fail). |
| **Offline safety** | Default suite needs no network or key | CI runs the full suite with no secrets; `fetch` is optional. |
| **Code quality** | Typed, linted, idiomatic | `python -m ruff check .`; type hints throughout `src/predmarket/`. |
| **Scope discipline** | No trading surface, honest roadmap | `docs/api_sources.md` boundary; Roadmap section in `README.md`. |
| **Cross-exchange audit** | Same-event matching and mismatch suppression | `src/predmarket/analysis/matching.py`; `tests/test_matching.py`; generated report section `Cross-Exchange Mismatches`. |
| **Storage MVP** | Opt-in local evidence capture | `predmarket demo --storage-dir <dir> --run-id <id>` writes `manifest.json` and JSONL artifacts outside the default 4-file demo contract. |

## Harness Guarantees

The harness makes six explicit guarantees (deterministic output, offline-safe,
no-traceback, regression contract, no repo pollution, no trading surface). They
are enumerated with enforcement and verification in [harness.md](harness.md).

## Live Demo / Offline fallback

`predmarket fetch` reads live read-only snapshots from Polymarket and Kalshi. It
is optional; restricted networks (corporate proxies, sandboxed CI) may time out,
in which case it prints a clear one-line error and exits non-zero — never a
traceback. The `demo` command is the fully offline equivalent and produces the
same artifact shapes, so a reviewer never needs live connectivity to assess the
project.

```powershell
# Optional and networked; allowed to fail cleanly on restricted networks.
python -m predmarket.cli fetch --exchange all --limit 20 --out examples/outputs/live_snapshot.json
```

## Current Signal Scoring

The current signal layer includes `cross_exchange_mismatch` as an implemented
audit signal. `MarketMatcher` pairs markets across exchanges by title-token
similarity and a close-time compatibility bonus, then `MismatchDetector` checks
the absolute "Yes" probability gap.

Mismatch signals are intentionally risk-suppressed:

- ignored when markets are not from different exchanges;
- ignored when either side is missing a primary probability;
- ignored when either side has low liquidity (`< 100`);
- ignored when either side has a wide spread (`> 0.15`);
- scored as a bounded `+0.15` signal bonus when it passes those filters.

The resulting label, for example
`cross_exchange_mismatch:polymarket=0.35|kalshi=0.55|gap=0.20`, is an
`investigate/watch` audit flag. It is not arbitrage advice and never triggers
orders, wallets, request signing, or portfolio actions.

## Storage MVP

Historical run capture is implemented as an explicit local storage option on
the offline `demo` command:

```powershell
python -m predmarket.cli demo `
  --fixtures examples/fixtures `
  --out examples/outputs `
  --storage-dir .pytest_tmp/storage-review `
  --run-id reviewer-demo
```

This does not change the default demo's four golden artifacts:

- `market_snapshot.json`
- `signals.json`
- `agent_decision.json`
- `report.md`

When `--storage-dir` is provided, the command additionally writes:

```text
<storage-dir>/<run_id>/
  manifest.json
  jsonl/
    raw.jsonl
    normalized.jsonl
    signals.jsonl
    decisions.jsonl
    matched_pairs.jsonl
    mismatches.jsonl
```

The manifest records `schema_version`, `run_id`, `source`, artifact paths, and
per-artifact counts. JSONL rows are local audit evidence only: raw fixture rows,
normalized snapshots, scored signals, structured judge decisions, matched pairs,
and mismatch records. `matched_pairs` and `mismatches` are written directly from
`MatchedMarketPair` and `CrossExchangeMismatch` objects, not reconstructed from
signal labels or Markdown output. The storage layer does not call live APIs,
trade, sign requests, manage wallets, or produce financial advice.

## What This Project Is Not

- Not a trading bot. No order placement, request signing, wallets, or portfolio
  management exists anywhere in the codebase.
- Not a TradingAgents reimplementation. It borrows three ideas only: separated
  data/analysis/decision layers, structured inspectable output, and risk flags
  kept distinct from positive signals.

## Roadmap (explicitly not yet implemented)

These are future capabilities. They appear here, not as claimed features:

- WebSocket streaming snapshot ingestion.
- Optional LLM-backed judge producing structured `AgentDecision` output.
