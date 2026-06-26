# Review Checklist

Use this checklist after loading `predmarket-review-flow`.

## Scope

- Record `git status --short`.
- Record `git diff --stat`.
- Record `git diff --name-status`.
- Identify whether the task is review-only, docs materialization, or fix work.

## Risk Surfaces

- No trading, signing, wallet, portfolio, or financial-advice surface.
- Live fetch is optional, read-only, and friendly on failure.
- Offline demo and tests do not need network access or API keys.
- Required fixtures fail loudly; optional previous snapshot may be absent.
- Provider timeout, HTTP, JSON, and shape failures map to typed errors.
- Golden outputs are committed and byte-compared.
- CI runs lint and offline tests without secrets.
- README/docs do not claim future roadmap items as implemented.
- Publication placeholders are called out before public push.

## Verification

```powershell
if (!(Test-Path ".pytest_tmp")) { New-Item -ItemType Directory -Path ".pytest_tmp" | Out-Null }
python -B -m pytest -q -p no:cacheprovider --basetemp=.pytest_tmp/pytest-review
python -m ruff check .
git diff --check
```

## Output Format

Findings should be grouped by severity:

- Critical: private leak, trading surface, destructive behavior, security blocker.
- Important: correctness, reproducibility, CI, or reviewer-path blocker.
- Minor: polish, placeholders, wording, optional cleanup.

Each finding should include:

```text
What:
Why:
Fix:
Verify:
```
