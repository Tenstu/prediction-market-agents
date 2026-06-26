# Prediction Market Agents — Author Resume

## Project Highlight

**Prediction Market Agents** — a Python framework that normalizes Polymarket and
Kalshi public prediction-market data, surfaces probability/liquidity signals, and
emits structured, inspectable agent decisions (`watch` / `investigate` / `ignore`)
for research workflows. Read-only by design: no orders, signing, wallets, or
financial advice.

### Engineering highlights (quantified)

- **Reproducibility contract**: deterministic pipeline pinned by a byte-level
  golden regression test over 4 artifacts; `run_demo` is a pure function of
  fixture inputs (no clocks, randomness, or network).
- **Harness discipline**: 6 explicit guarantees (deterministic, offline-safe,
  no-traceback-on-bad-input, regression contract, no repo pollution, no trading
  surface), each enforced in code and documented in `docs/harness.md`.
- **Robust data layer**: read-only REST adapters for Polymarket Gamma and Kalshi
  with a typed error hierarchy (`MarketDataError` → timeout / HTTP / invalid
  payload) that turns transport and parse failures into friendly messages.
- **Live-first, offline-safe CLI**: `predmarket fetch` for live read-only
  snapshots with partial-failure tolerance; `predmarket demo` as the fully
  offline equivalent producing identical artifact shapes.
- **Quality bar**: typed (Pydantic models, `Decimal` for money/probability),
  `ruff`-clean, 37 tests, CI matrix on Python 3.11 / 3.12.

## Skills

- **Languages / frameworks**: Python 3.11+, Pydantic, Typer, httpx, pytest
- **Data engineering**: cross-exchange payload normalization, typed error
  handling, deterministic fixture-driven testing
- **Analysis**: probability tracking, anomaly detection (jump / volume / spread /
  liquidity), rule-based structured decision layers
- **Engineering practices**: golden-file regression contracts, offline-first
  design, CI matrices, readable technical documentation

## Borrowed Ideas (with attribution)

Inspired by the layered architecture of
[TradingAgents](https://github.com/TauricResearch/TradingAgents): separated
data / analysis / decision layers, structured inspectable output, and risk flags
kept distinct from positive signals. This project does not reimplement
TradingAgents and adds no trading surface.

## Links

- GitHub: `https://github.com/your-name/prediction-market-agents`
- Email: `your.email@example.com`
