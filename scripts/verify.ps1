<#
.SYNOPSIS
  One-command local verification for prediction-market-agents.

.DESCRIPTION
  Runs the same core checks the badge-bearing CI job runs, but with the
  Windows-friendly repo-local pytest basetemp so review evidence does not depend
  on OS temp-directory ACLs. Fails fast: the first failing command prints which
  step failed and exits non-zero, so a single run shows the root cause.

  This script is Windows-only. On macOS/Linux run the equivalent commands
  directly (see README "5-Minute Reviewer Path").

.NOTES
  All steps are offline and require no API key. The optional live `fetch` smoke
  is intentionally NOT included here.
#>

[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

function Invoke-Step {
    param(
        [string]$Name,
        [scriptblock]$Action
    )
    Write-Host ""
    Write-Host "==> $Name" -ForegroundColor Cyan
    & $Action
    if ($LASTEXITCODE -ne 0) {
        Write-Host "FAILED: '$Name' exited $LASTEXITCODE" -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

# Windows-friendly: keep pytest temp inside the repo (gitignored) to avoid
# OS temp-directory PermissionError on locked-down machines.
if (-not (Test-Path ".pytest_tmp")) {
    New-Item -ItemType Directory -Path ".pytest_tmp" | Out-Null
}

Invoke-Step "pytest (offline, repo-local basetemp)" {
    python -B -m pytest -q -p no:cacheprovider --basetemp=.pytest_tmp/pytest-review
}

Invoke-Step "ruff lint" {
    python -m ruff check .
}

Invoke-Step "whitespace check (git diff --check)" {
    git diff --check
}

Invoke-Step "offline demo smoke" {
    python -m predmarket.cli demo --fixtures examples/fixtures --out .pytest_tmp/demo-review
}

Invoke-Step "CLI help" {
    python -m predmarket.cli --help | Out-Null
}

Write-Host ""
Write-Host "All verification checks passed." -ForegroundColor Green
