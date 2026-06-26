# Harness Contract

This document defines the engineering guarantees the project harness makes, and
how each guarantee is verified. It is written so a reviewer can confirm in
minutes that the project is reproducible, offline-safe, and fail-loud.

## Guarantees

| # | Guarantee | How it is enforced | Verified by |
| --- | --- | --- | --- |
| G1 | **Deterministic output** | `run_demo` is a pure function of fixture inputs: no clocks, no randomness, no network. | Golden regression test (`tests/test_golden_demo.py`) byte-compares 4 artifacts. |
| G2 | **Offline-safe by default** | The default test suite never opens a socket and requires no API key. Live REST is behind the explicit `predmarket fetch` command only. | CI runs the full suite with no network access and no secrets. |
| G3 | **No traceback on bad input** | Adapters wrap timeout / HTTP / JSON / shape errors into `MarketDataError` subtypes; the fixture loader strict-fails on missing/bad required fixtures instead of emitting empty reports. | Error-handling tests in `tests/test_data_sources.py` and `tests/test_cli.py`. |
| G4 | **Regression contract** | Four golden artifacts (`market_snapshot.json`, `signals.json`, `agent_decision.json`, `report.md`) are committed under `tests/golden/demo/`. | `test_demo_matches_golden` fails on any byte drift. |
| G5 | **No repo pollution** | pytest does not write tempdirs inside the repository; outputs go to the OS temp dir by default. | `pyproject.toml` no longer pins `--basetemp` into the repo; `.pytest_tmp/` is gitignored and deleted. |
| G6 | **No trading surface** | The project exposes read-only snapshot and analysis only. No order, signing, wallet, or portfolio code exists. | API boundary in `docs/api_sources.md`; scope statement in `README.md`. |

## Verifying the contract locally

```powershell
# 1. Reproducibility + offline + no-traceback, all in one run
python -B -m pytest -p no:cacheprovider

# 2. Lint clean
python -m ruff check .

# 3. Regenerate the committed demo outputs (must match examples/outputs)
python -m predmarket.cli demo --fixtures examples/fixtures --out examples/outputs

# 4. Optional live snapshot (may fail on restricted networks; must not traceback)
python -m predmarket.cli fetch --exchange all --limit 20 --out examples/outputs/live_snapshot.json
```

Steps 1–3 run fully offline and require no API key. Step 4 is the only networked
command and is intentionally optional.

If the local Windows OS temp directory has permission issues, use the ignored
project-local basetemp path for review evidence:

```powershell
if (!(Test-Path ".pytest_tmp")) { New-Item -ItemType Directory -Path ".pytest_tmp" | Out-Null }
python -B -m pytest -q -p no:cacheprovider --basetemp=.pytest_tmp/pytest-review
```

## Updating the golden contract

A golden change is a deliberate behavior change in normalization, scoring,
judging, or rendering. To update intentionally:

```powershell
python -m predmarket.cli demo --fixtures examples/fixtures --out tests/golden/demo
```

The diff shown by `git diff tests/golden/` should be reviewed before committing,
since it now functions as the project's regression baseline.
