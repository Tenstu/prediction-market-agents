---
name: predmarket-review-flow
description: Review the `prediction-market-agents` repository for public-readiness, offline harness integrity, deterministic golden outputs, read-only data-source boundaries, no-traceback CLI behavior, CI/docs consistency, and agent-generated changes. Use when asked to review this repo, turn review results into `docs/` artifacts, verify take-home reviewer paths, classify files before publication, or update `docs/review-findings.md`.
---

# Predmarket Review Flow

## Overview

Use this skill to run a compact, evidence-first review of this repository. The
goal is to decide whether the current working tree is technically healthy,
reviewer-friendly, and safe to publish as a read-only prediction-market analysis
project.

## Workflow

1. Scope the current state:
   - `git status --short`
   - `git diff --stat`
   - `git diff --name-status`
2. Read only the evidence needed for the review target:
   - changed `src/predmarket/**` modules
   - changed `tests/**` and `tests/golden/demo/**`
   - reviewer-facing docs: `README.md`, `docs/harness.md`, `docs/scoring.md`
   - CI config: `.github/workflows/ci.yml`
3. Review in this order:
   - security and product-scope boundary
   - correctness and error handling
   - deterministic offline harness and golden outputs
   - verification integrity
   - docs and publication polish
4. Record findings in `docs/review-findings.md` with `What`, `Why`, `Fix`, and
   `Verify`.
5. If the review process itself changes, update `docs/review-process.md` and this
   skill together.

For a short checklist, read `references/review-checklist.md`.

## Review Boundaries

- Treat the project as read-only research/education tooling. Any trading,
  signing, wallet, portfolio, or financial-advice surface is a blocker.
- Treat `predmarket fetch` as optional and networked. The authoritative reviewer
  path is the offline fixture/golden harness.
- Treat placeholder publication metadata (`your-name`, `Your Name`, unfinished
  badge URLs) as publication polish findings, not runtime blockers.
- Treat `.codex/**`, `.agents/**`, `.serena/**`, caches, and local temp outputs
  as dev-only runtime artifacts.

## Verification

Run this command set before saying the tree is reviewable:

```powershell
if (!(Test-Path ".pytest_tmp")) { New-Item -ItemType Directory -Path ".pytest_tmp" | Out-Null }
python -B -m pytest -q -p no:cacheprovider --basetemp=.pytest_tmp/pytest-review
python -m ruff check .
git diff --check
```

The plain CI path remains:

```powershell
python -B -m pytest -p no:cacheprovider
```

If the plain command fails on `C:\Users\...\AppData\Local\Temp\pytest-of-*`,
record it as a local environment issue and use the ignored basetemp command for
evidence.

## Output

When the user asks to materialize a review, update docs rather than only replying
in chat:

- `docs/review-findings.md`: current findings, verification evidence, and file
  classification.
- `docs/review-process.md`: reusable review process and verification commands.
- `docs/harness.md` or `docs/scoring.md`: only when the reviewer path or harness
  contract changed.

Do not modify business code during a review unless the user explicitly asks for
fixes.
