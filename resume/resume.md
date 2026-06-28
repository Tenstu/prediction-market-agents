# Prediction Market Agents — Author Resume

## Project Highlight

**Prediction Market Agents** — a read-only Python audit harness that normalizes
Polymarket and Kalshi prediction-market data, matches likely same-event markets
across exchanges, surfaces risk-suppressed `cross_exchange_mismatch` signals,
and emits structured `watch` / `investigate` / `ignore` decisions for research
workflows. Read-only by design: no orders, signing, wallets, or financial
advice.

### Engineering highlights (quantified)

- **Reproducibility contract**: deterministic pipeline pinned by a byte-level
  golden regression test over 4 artifacts; `run_demo` is a pure function of
  fixture inputs (no clocks, randomness, or network).
- **Cross-exchange audit signal**: matches Polymarket/Kalshi markets by title
  similarity and close-time compatibility, then suppresses mismatch alerts when
  liquidity is low or spreads are wide.
- **Storage sidecar**: optional local manifest + JSONL evidence capture for
  raw rows, normalized snapshots, signals, decisions, matched pairs, and
  mismatches without changing the default 4-file demo contract.
- **Harness discipline**: 6 explicit guarantees (deterministic, offline-safe,
  no-traceback-on-bad-input, regression contract, no repo pollution, no trading
  surface), each enforced by tests, CI, and the fixture-first CLI.
- **Robust data layer**: read-only REST adapters for Polymarket Gamma and Kalshi
  with a typed error hierarchy (`MarketDataError` → timeout / HTTP / invalid
  payload) that turns transport and parse failures into friendly messages.
- **Live-first, offline-safe CLI**: `predmarket fetch` for live read-only
  snapshots with partial-failure tolerance; `predmarket demo` as the fully
  offline equivalent producing identical artifact shapes.
- **Quality bar**: typed (Pydantic models, `Decimal` for money/probability),
  `ruff`-clean, offline pytest coverage, CI matrix on Python 3.11 / 3.12.

## Skills

- **Languages / frameworks**: Python 3.11+, Pydantic, Typer, httpx, pytest
- **Data engineering**: cross-exchange payload normalization, typed error
  handling, deterministic fixture-driven testing, local JSONL audit evidence
- **Analysis**: probability tracking, anomaly detection (jump / volume / spread /
  liquidity), same-event market matching, risk-suppressed mismatch detection,
  rule-based structured decision layers
- **Engineering practices**: golden-file regression contracts, offline-first
  design, CI matrices, readable technical documentation

## Borrowed Ideas (with attribution)

Inspired by the layered architecture of
[TradingAgents](https://github.com/TauricResearch/TradingAgents): separated
data / analysis / decision layers, structured inspectable output, and risk flags
kept distinct from positive signals. This project does not reimplement
TradingAgents and adds no trading surface.

## Links

- GitHub: `https://github.com/Tenstu/prediction-market-agents`
