# Review Process

This document records the reusable review process used for the 2026-06-26
working-tree audit. It is intentionally short; the executable agent workflow is
kept in `skills/predmarket-review-flow/`.

## Review Shape

Use this sequence when reviewing substantial changes to this repository:

1. Scope the review target with `git status --short`, `git diff --stat`, and
   `git diff --name-status`.
2. Collect evidence from changed files, reviewer-facing docs, tests, CI, and
   public/private boundary files.
3. Review in this order: security and scope, correctness, deterministic harness,
   verification integrity, docs and publication polish.
4. Write findings with `What`, `Why`, `Fix`, and `Verify`.
5. Classify files as publish candidate, fix first, dev/review utility, or
   ignored runtime artifact.
6. Run verification before marking the tree reviewable.

## Verification Commands

Use the ignored local basetemp path on this Windows machine:

```powershell
if (!(Test-Path ".pytest_tmp")) { New-Item -ItemType Directory -Path ".pytest_tmp" | Out-Null }
python -B -m pytest -q -p no:cacheprovider --basetemp=.pytest_tmp/pytest-review
python -m ruff check .
git diff --check
```

The plain `python -B -m pytest -p no:cacheprovider` command is still the
CI-facing path. If local OS temp permissions are broken, prefer the local
basetemp command above for agent review evidence.

## Reusable Skill

The review workflow has been condensed into the project-local skill:

```text
skills/predmarket-review-flow/
```

Use it when an agent is asked to review this repository, prepare docs with
findings, or decide what must be fixed before public publication.
