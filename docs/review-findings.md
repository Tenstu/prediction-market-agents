# Development Review Findings

Date: 2026-06-26

Scope: current working tree for `prediction-market-agents`, including the offline
demo harness, REST data-source error handling, golden regression tests, CI docs,
and reviewer-facing documentation. This review was guided by the local
`dev-review-flow` process from the exam-harness repository, adapted to this
public portfolio project.

## Evidence

Commands used:

```powershell
git status --short
git diff --stat
git diff --name-status
python -B -m pytest -q -p no:cacheprovider --basetemp=.pytest_tmp/pytest-review
python -m ruff check .
git diff --check
```

Verification result:

| Check | Result | Notes |
| --- | --- | --- |
| Test suite with ignored local basetemp | Pass | `.pytest_tmp/pytest-review` is ignored and avoids OS temp ACL issues. The exact pass count is omitted intentionally to avoid doc drift; run the suite for the current number. |
| `ruff` | Pass | `All checks passed!` |
| `git diff --check` | Pass | Only line-ending warnings were reported by git on Windows. |
| Plain pytest using OS temp | Environment failure | This machine has `PermissionError` on `C:\Users\zl\AppData\Local\Temp\pytest-of-zl`; use the local basetemp command above for review verification. |

## Findings

### Critical

None found.

### Important

None found in the reviewed implementation surface. The current changes improve
the main correctness and reviewer risks: strict fixture loading, typed
data-source errors, no-traceback CLI failures, committed golden outputs, and
offline CI.

### Minor / Publication Readiness

#### ~~M1: README badge, package author, and LICENSE still use placeholders~~ **Resolved 2026-06-28**

What: `README.md` used `github.com/your-name/prediction-market-agents` in the CI
badge, `pyproject.toml` had `authors = [{ name = "Your Name" }]`, and `LICENSE`
read `Copyright (c) 2026 Your Name`.

Fix applied: replaced all three with `Tenstu`.

History note: this finding was first marked "Resolved 2026-06-26" after fixing
the README badge and `pyproject.toml`, but `LICENSE` was missed at that time
and the finding was closed too early. `LICENSE` was corrected to `Tenstu` on
2026-06-28 as part of the verification/onboarding hardening plan; the finding
is now genuinely resolved.

Verify: `README.md` line 4, `pyproject.toml` line 12, and `LICENSE` line 3 all
reference `Tenstu`.

#### M2: Local review verification should avoid the OS temp directory

What: On this Windows machine, plain `pytest` failed before test execution while
scanning `C:\Users\zl\AppData\Local\Temp\pytest-of-zl`.

Why: The failure is an environment ACL issue, not a project behavior failure,
but it can obscure the actual harness state during review.

Fix: For local review runs, precreate the ignored temp directory and pass
`--basetemp=.pytest_tmp/pytest-review`.

Verify:

```powershell
if (!(Test-Path ".pytest_tmp")) { New-Item -ItemType Directory -Path ".pytest_tmp" | Out-Null }
python -B -m pytest -q -p no:cacheprovider --basetemp=.pytest_tmp/pytest-review
```

#### M3: Live fetch remains intentionally best-effort

What: `predmarket fetch --exchange all` can exit successfully on partial
provider success and warn about failed providers.

Why: This is the right behavior for an optional live smoke command, but it should
not be used as the sole correctness proof.

Fix: Keep offline demo, golden tests, and fixture tests as the authoritative
review path. Treat live fetch as an optional smoke check only.

Verify: Use the 5-minute reviewer path in `docs/scoring.md`; run live fetch only
when network access is available.

## File Classification

| File set | Classification | Reason |
| --- | --- | --- |
| `src/predmarket/**` | Publish candidate | Read-only ingestion, normalization, analysis, judge, and report layers. |
| `tests/**` and `tests/golden/demo/**` | Publish candidate | Offline regression and error-handling contract. |
| `.github/workflows/ci.yml` | Publish candidate | Offline lint/test matrix plus manual live smoke. |
| `README.md`, `docs/harness.md`, `docs/scoring.md` | Publish candidate | M1 resolved; reviewer path and harness docs are aligned. |
| `docs/plans/**` | Optional public context | Useful for implementation traceability, but can be omitted if the final repo should stay concise. |
| `skills/predmarket-review-flow/**` | Dev/review utility | Useful for repeated agent reviews; not required by end users of the package. |
| `.codex/**`, `.agents/**`, `.serena/**`, `.pytest_cache/**`, `.ruff_cache/**`, `.pytest_tmp/**` | Dev-only / ignored | Local agent and runtime artifacts; `.codex/` and `.agents/` added to `.gitignore`. |

## Current Review Decision

M1 (publication placeholders, including `LICENSE`) is resolved as of
2026-06-28. The remaining minor findings (M2: local Windows basetemp
workaround; M3: live fetch best-effort) are environment or scope notes, not
publication blockers.

The implementation surface is reviewable and technically healthy. The tree is
publish-ready after deciding whether to keep `skills/predmarket-review-flow/`
and `docs/review-process.md` in the public repository.
