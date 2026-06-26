"""Golden regression contract for the deterministic demo pipeline.

This test pins the byte-for-byte output of ``run_demo`` against committed golden
files under ``tests/golden/demo/``. It is the project's strongest reproducibility
guarantee: any drift in normalization, scoring, judging, or report rendering
surfaces here as a clear diff instead of a silent behavior change.

When a golden update is intentional, regenerate the fixtures::

    python -m predmarket.cli demo --fixtures examples/fixtures --out tests/golden/demo
"""

from __future__ import annotations

from pathlib import Path

import pytest

from predmarket.cli import run_demo

FIXTURES = Path(__file__).resolve().parents[1] / "examples" / "fixtures"
GOLDEN_DIR = Path(__file__).resolve().parent / "golden" / "demo"

GOLDEN_FILES = ("market_snapshot.json", "signals.json", "agent_decision.json", "report.md")


@pytest.fixture(scope="module")
def demo_output(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("golden_demo_output")
    run_demo(fixtures=FIXTURES, out=out)
    return out


@pytest.mark.parametrize("filename", GOLDEN_FILES)
def test_demo_matches_golden(demo_output: Path, filename: str) -> None:
    expected = (GOLDEN_DIR / filename).read_text(encoding="utf-8")
    actual = (demo_output / filename).read_text(encoding="utf-8")
    assert actual == expected, (
        f"Golden drift detected for {filename}.\n"
        f"If this change is intentional, regenerate with:\n"
        f"  python -m predmarket.cli demo --fixtures examples/fixtures --out tests/golden/demo\n"
        f"--- expected (golden) ---\n{expected}\n"
        f"--- actual (run_demo) ---\n{actual}\n"
    )
