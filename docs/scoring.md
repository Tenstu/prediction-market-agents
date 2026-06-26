# Reviewer Scoring Guide

A take-home reviewer should be able to verify this project in about five minutes,
without an API key and without network access. This document maps the project to
common evaluation dimensions and gives the fastest verification path for each.

## 5-Minute Reviewer Path

```powershell
git clone <repo> && cd prediction-market-agents
python -m pip install -e ".[dev]"

# 1. Reproducibility + offline-safe + no-traceback, one command
python -B -m pytest -p no:cacheprovider            # 37 passed, no network, no key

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

## What This Project Is Not

- Not a trading bot. No order placement, request signing, wallets, or portfolio
  management exists anywhere in the codebase.
- Not a TradingAgents reimplementation. It borrows three ideas only: separated
  data/analysis/decision layers, structured inspectable output, and risk flags
  kept distinct from positive signals.

## Roadmap (explicitly not yet implemented)

These are future capabilities. They appear here, not as claimed features:

- `cross_exchange_mismatch` detection between Polymarket and Kalshi on the same
  underlying event.
- WebSocket streaming snapshot ingestion.
- Optional LLM-backed judge producing structured `AgentDecision` output.
- Historical snapshot storage for richer backtesting of the signal layer.
