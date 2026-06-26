# Prediction Market Agents Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a GitHub-ready Python repository for Polymarket/Kalshi prediction-market data ingestion, normalization, analysis, agent judgment, README examples, and a resume page.

**Architecture:** Use a lightweight `fetch -> normalize -> analyze -> judge -> report` pipeline. REST adapters fetch live data, fixtures make tests and examples deterministic, and a rule-based structured judge demonstrates the TradingAgents-inspired decision layer without requiring API keys.

**Tech Stack:** Python 3.11+, `pydantic`, `httpx`, `typer`, `pytest`, `ruff`.

---

### Task 1: Repository Bootstrap

**Files:**
- Create: `pyproject.toml`
- Create: `LICENSE`
- Create: `.env.example`
- Create: `src/predmarket/__init__.py`
- Create: package subdirectory `__init__.py` files

**Step 1: Write package metadata and tooling config**

Add dependencies for `pydantic`, `httpx`, `typer`, and dev dependencies for `pytest`, `ruff`.

**Step 2: Create importable package skeleton**

Create empty modules for `data_sources`, `normalize`, `analysis`, `agents`, and `reports`.

**Step 3: Verify package imports**

Run: `python -m pytest`

Expected: pytest discovers zero or placeholder tests without import errors.

### Task 2: Core Models And Normalizers

**Files:**
- Create: `src/predmarket/models.py`
- Create: `src/predmarket/normalize/mapper.py`
- Test: `tests/test_normalize.py`

**Step 1: Write failing tests**

Test Polymarket and Kalshi fixture payloads normalize into `MarketSnapshot` with `OutcomeQuote` probabilities, bids, asks, volume, liquidity, and raw payload retention.

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_normalize.py -v`

Expected: fail because `predmarket.models` / mapper functions do not exist yet.

**Step 3: Implement models and mapping**

Use Pydantic models and `Decimal` conversion helpers. Implement:

- `normalize_polymarket_market(payload)`
- `normalize_kalshi_market(payload)`

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_normalize.py -v`

Expected: pass.

### Task 3: REST Data Sources

**Files:**
- Create: `src/predmarket/config.py`
- Create: `src/predmarket/data_sources/base.py`
- Create: `src/predmarket/data_sources/polymarket.py`
- Create: `src/predmarket/data_sources/kalshi.py`
- Test: `tests/test_data_sources.py`

**Step 1: Write failing tests**

Use `httpx.MockTransport` to verify URL paths, query params, timeout handling, and normalization calls.

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_data_sources.py -v`

Expected: fail because adapters do not exist.

**Step 3: Implement adapters**

Implement a common `MarketDataSource` protocol and two async/sync-friendly adapters using `httpx.Client`.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_data_sources.py -v`

Expected: pass.

### Task 4: Analysis Framework

**Files:**
- Create: `src/predmarket/analysis/filters.py`
- Create: `src/predmarket/analysis/probability_tracker.py`
- Create: `src/predmarket/analysis/anomaly.py`
- Create: `src/predmarket/analysis/scoring.py`
- Test: `tests/test_analysis.py`

**Step 1: Write failing tests**

Cover value filtering, probability deltas, probability jumps, volume spikes, wide spreads, low liquidity, and signal scoring.

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_analysis.py -v`

Expected: fail because analysis modules do not exist.

**Step 3: Implement analysis modules**

Keep thresholds configurable through dataclasses. Return structured `MarketSignal` objects.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_analysis.py -v`

Expected: pass.

### Task 5: Agent Judgment And Reports

**Files:**
- Create: `src/predmarket/agents/schemas.py`
- Create: `src/predmarket/agents/prompt.py`
- Create: `src/predmarket/agents/judge.py`
- Create: `src/predmarket/reports/render.py`
- Test: `tests/test_agent_and_reports.py`

**Step 1: Write failing tests**

Validate `AgentDecision` schema, deterministic rule judge output, prompt context, and Markdown report rendering.

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_agent_and_reports.py -v`

Expected: fail because agent/report modules do not exist.

**Step 3: Implement judge and renderer**

Implement `RuleBasedJudge.evaluate(signal)` and `render_markdown_report(signals, decisions)`.

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_agent_and_reports.py -v`

Expected: pass.

### Task 6: CLI, Fixtures, Examples, README, Resume

**Files:**
- Create: `src/predmarket/cli.py`
- Create: `examples/fixtures/polymarket_markets_sample.json`
- Create: `examples/fixtures/kalshi_markets_sample.json`
- Create: `examples/fixtures/previous_snapshot_sample.json`
- Create: `examples/outputs/market_snapshot.json`
- Create: `examples/outputs/signals.json`
- Create: `examples/outputs/agent_decision.json`
- Create: `examples/outputs/report.md`
- Create: `README.md`
- Create: `docs/api_sources.md`
- Create: `docs/architecture.md`
- Create: `docs/data_schema.md`
- Create: `resume/resume.md`
- Test: `tests/test_cli.py`

**Step 1: Write failing CLI test**

Test `predmarket demo --fixtures examples/fixtures --out examples/outputs` creates the expected JSON and Markdown files.

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_cli.py -v`

Expected: fail because CLI does not exist.

**Step 3: Implement CLI and sample outputs**

Use fixture loading by default and keep live fetch optional.

**Step 4: Run full verification**

Run:

```powershell
python -m pytest
python -m predmarket.cli demo --fixtures examples/fixtures --out examples/outputs
python -m ruff check .
```

Expected: all pass, output files are regenerated.
