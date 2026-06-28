# Verification and Onboarding Hardening Plan

Date: 2026-06-28

Scope: summarize the current verification and new-user onboarding review, then
turn the gaps into an executable plan. This document is a plan only; it does not
change runtime behavior, CI, or README wording yet.

## Current Answer

The project already has a credible offline verification path, but it is not yet
a complete release-grade verification process.

Verified locally on 2026-06-28:

```powershell
python -B -m pytest -q -p no:cacheprovider --basetemp=.pytest_tmp/pytest-plan
# 61 passed in 0.39s

python -m ruff check .
# All checks passed!

git diff --check
# No whitespace errors; Git only reported LF/CRLF working-copy warnings.

python -m predmarket.cli demo --fixtures examples/fixtures --out .pytest_tmp/demo-plan
# Wrote 4 demo files

python -m predmarket.cli --help
# CLI help exits successfully
```

New users can run the offline demo and tests after installing the package, but
the project is not fully "open-box ready" yet. The code and package metadata are
close; the missing part is a single, obvious onboarding path that explains the
environment, commands, configuration behavior, troubleshooting, and verification
wrapper.

## What Already Exists

- `pyproject.toml` declares Python `>=3.11`, runtime dependencies, dev
  dependencies, and the installed CLI script `predmarket`.
- `README.md` has a "5-Minute Reviewer Path" and clearly positions the default
  demo as offline, fixture-based, and API-key-free.
- `docs/harness.md` documents deterministic output, offline demo guarantees,
  golden regression, no-traceback fetch behavior, read-only behavior, and no
  trading surface.
- `docs/scoring.md` maps the repo to reviewer dimensions and includes the fast
  verification commands.
- `.github/workflows/ci.yml` runs `ruff` and offline `pytest` on Python 3.11 and
  3.12.
- `.env.example` documents optional live API endpoint variables.
- `.gitignore` ignores `.env`, `.pytest_tmp/`, caches, virtualenvs, and local
  agent directories.

## Gaps

### Verification Gaps

1. CI has an optional `live-smoke` job gated by
   `if: github.event_name == 'workflow_dispatch'`, but `workflow_dispatch` is
   not listed under `on:`. The job is therefore documented as manual but cannot
   currently be triggered manually.
2. CI runs lint and tests, but does not run `git diff --check`, the offline demo
   command, or a post-demo artifact cleanliness check.
3. Golden tests protect deterministic output, but the public verification story
   is split across `README.md`, `docs/harness.md`, `docs/scoring.md`, and
   `docs/review-process.md`.
4. `docs/review-findings.md` still contains stale evidence such as "37 passed",
   while the current suite has 61 passing tests.
5. There is no one-command local verification wrapper for reviewers, such as
   `scripts/verify.ps1`, `scripts/verify.sh`, `Makefile`, `justfile`, `tox`, or
   `nox`.
6. No coverage, type-check, dependency audit, or packaging smoke check is part
   of the default process. These are not mandatory for the current project
   size, but they are useful release-hardening candidates.

### New-User Onboarding Gaps

1. README does not yet have a full fresh-clone install section covering:
   Python 3.11+, virtualenv creation, activation on PowerShell and bash,
   editable install, and CLI verification.
2. README mostly uses `python -m predmarket.cli ...`; the installed
   `predmarket ...` command exists but is under-documented.
3. `.env.example` is not auto-loaded. `src/predmarket/config.py` reads
   `os.getenv(...)` directly, so copying `.env.example` to `.env` has no effect
   unless the user exports those variables or the project adds `python-dotenv`.
4. Config variables are not explained in one user-facing place.
5. Troubleshooting is scattered, especially the Windows pytest temp-directory
   workaround and "CLI command not found" recovery.
6. The live fetch path depends on network access and upstream API availability;
   docs should state that live failures are non-blocking when the offline demo
   passes.

## Implementation Plan

### Phase 1: Make README Fresh-Clone Ready

Files:

- `README.md`
- optionally `docs/harness.md` if command wording needs to stay aligned

Tasks:

1. Add a "Quick Start From Fresh Clone" section before or near the current
   reviewer path.
2. Document prerequisites:
   `Python 3.11+`, `git`, and a shell (`PowerShell` on Windows or `bash` on
   macOS/Linux).
3. Add PowerShell setup:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   python -m pip install -e ".[dev]"
   predmarket --help
   ```

4. Add bash setup:

   ```bash
   python3.11 -m venv .venv
   source .venv/bin/activate
   python -m pip install --upgrade pip
   python -m pip install -e ".[dev]"
   predmarket --help
   ```

5. Keep `python -m predmarket.cli ...` as the fallback command, but make
   `predmarket ...` the primary installed CLI path.
6. Add the no-key offline demo command:

   ```powershell
   predmarket demo --fixtures examples/fixtures --out examples/outputs
   ```

Acceptance criteria:

- A fresh user can install, verify the CLI, run the offline demo, and run tests
  using only README.
- README makes it explicit that no API key or network is needed for the default
  demo.

### Phase 2: Clarify Configuration Behavior

Files:

- `README.md`
- `.env.example`
- `src/predmarket/config.py` if choosing auto-load behavior
- `pyproject.toml` if adding a dependency

Decision:

- Conservative path: keep `os.getenv(...)` only and document that `.env` is a
  template, not auto-loaded.
- Convenience path: add `python-dotenv` and call `load_dotenv()` in the CLI or
  config loading path.

Recommended first step:

Use the conservative path unless there is a strong reason to add a dependency.
It preserves the current lightweight package contract and avoids surprising
environment loading.

Tasks:

1. Add a README "Configuration" section listing:
   `PREDMARKET_HTTP_TIMEOUT`,
   `PREDMARKET_POLYMARKET_BASE_URL`, and
   `PREDMARKET_KALSHI_BASE_URL`.
2. State clearly that the fixture-first demo ignores live API configuration.
3. Explain how to set variables manually:

   ```powershell
   $env:PREDMARKET_HTTP_TIMEOUT = "10"
   ```

   ```bash
   export PREDMARKET_HTTP_TIMEOUT=10
   ```

4. If auto-loading is later selected, add tests proving `.env` values override
   defaults without leaking secrets or requiring real keys.

Acceptance criteria:

- A user who copies `.env.example` understands whether that file is loaded
  automatically.
- Live API settings are optional and not confused with the offline reviewer
  demo.

### Phase 3: Strengthen CI and Local Verification

Files:

- `.github/workflows/ci.yml`
- new `scripts/verify.ps1`
- optional new `scripts/verify.sh`
- optional README command references

Tasks:

1. Add manual CI trigger:

   ```yaml
   on:
     push:
       branches: [main]
     pull_request:
       branches: [main]
     workflow_dispatch:
   ```

2. Add CI whitespace check:

   ```yaml
   - name: Whitespace check
     run: git diff --check
   ```

3. Add CI offline demo smoke:

   ```yaml
   - name: Offline demo smoke
     run: python -m predmarket.cli demo --fixtures examples/fixtures --out .pytest_tmp/ci-demo
   ```

4. Add a Windows-friendly local wrapper:

   ```powershell
   python -B -m pytest -q -p no:cacheprovider --basetemp=.pytest_tmp/pytest-review
   python -m ruff check .
   git diff --check
   python -m predmarket.cli demo --fixtures examples/fixtures --out .pytest_tmp/demo-review
   ```

5. Make the wrapper fail fast and print the command that failed.

Acceptance criteria:

- `workflow_dispatch` can trigger the optional live smoke job.
- CI verifies lint, tests, whitespace, and offline demo generation.
- Local users can run one command for the same core verification contract.

### Phase 4: Consolidate Troubleshooting and Docs Drift

Files:

- `README.md`
- `docs/review-findings.md`
- `docs/review-process.md`
- `docs/scoring.md`
- optional `LICENSE`
- optional `resume/resume.md` if present

Tasks:

1. Update stale "37 passed" references to the current test count or remove
   fixed counts entirely to avoid future drift.
2. Add troubleshooting entries:
   Python version mismatch, virtualenv activation, `predmarket` not found,
   Windows pytest temp permissions, live fetch network failures, and `.env`
   expectations.
3. Keep reviewer-facing verification commands consistent across README,
   `docs/harness.md`, `docs/scoring.md`, and `docs/review-process.md`.
4. Fix publication polish issues such as a placeholder `LICENSE` author if it
   still exists in the current tree.

Acceptance criteria:

- No doc claims contradict current verification output.
- Troubleshooting sends Windows users to the repo-local pytest basetemp command.
- New-user docs do not imply live network access is required.

### Phase 5: Optional Release Hardening

Files:

- `pyproject.toml`
- `.github/workflows/ci.yml`
- new or existing tests

Candidates:

1. Add a packaging smoke check:

   ```powershell
   python -m pip install -e ".[dev]"
   predmarket --help
   ```

2. Add type checking with `mypy` or `pyright` only if the annotation surface is
   stable enough.
3. Add coverage reporting if future changes become riskier than the current
   fixture-driven suite.
4. Add dependency/security scanning only if the repo is being prepared for
   public release or CI badges.

Acceptance criteria:

- Optional checks improve confidence without making the default reviewer path
  slow, flaky, or network-dependent.

## Recommended Execution Order

1. Fix README onboarding and configuration wording.
2. Fix CI `workflow_dispatch` and add whitespace/demo checks.
3. Add `scripts/verify.ps1` and reference it from README.
4. Clean stale docs evidence and troubleshooting drift.
5. Consider optional packaging/type/coverage checks only after the core path is
   stable.

## Final Verification After Implementation

Run:

```powershell
python -B -m pytest -q -p no:cacheprovider --basetemp=.pytest_tmp/pytest-review
python -m ruff check .
git diff --check
python -m predmarket.cli demo --fixtures examples/fixtures --out .pytest_tmp/demo-review
python -m predmarket.cli --help
```

Expected:

- All tests pass.
- Ruff passes.
- `git diff --check` has no whitespace errors.
- Offline demo writes exactly 4 demo files.
- CLI help exits successfully.
- No new secrets or local runtime artifacts are staged.
