import json
from decimal import Decimal

import pytest

from predmarket.agents.judge import RuleBasedJudge
from predmarket.analysis.matching import MarketMatcher, MismatchDetector
from predmarket.analysis.scoring import score_market
from predmarket.models import MarketSnapshot, OutcomeQuote
from predmarket.storage import StorageRunExistsError, StorageRunIdError, write_run_storage


def _market(exchange: str, market_id: str, probability: str) -> MarketSnapshot:
    return MarketSnapshot(
        exchange=exchange,
        market_id=market_id,
        title="Will the event happen?",
        status="open",
        close_time="2026-12-31T00:00:00Z",
        liquidity=Decimal("1000"),
        outcomes=[
            OutcomeQuote(
                outcome_id=f"{market_id}:YES",
                name="Yes",
                probability=Decimal(probability),
            )
        ],
    )


def test_write_run_storage_creates_manifest_and_jsonl_artifacts(tmp_path):
    left = _market("polymarket", "pm-1", "0.60")
    right = _market("kalshi", "KX-1", "0.40")
    pair = MarketMatcher().find_pairs([left], [right])[0]
    mismatch = MismatchDetector().detect([pair])[0]
    signal = score_market(left, mismatch_pairs=[mismatch])
    decision = RuleBasedJudge().evaluate(signal)

    result = write_run_storage(
        tmp_path,
        "demo-run",
        source="demo",
        raw_rows=[{"exchange": "polymarket", "payload": {"id": "pm-1"}}],
        normalized=[left, right],
        signals=[signal],
        decisions={"pm-1": decision},
        matched_pairs=[pair],
        mismatches=[mismatch],
    )

    assert result.run_dir == tmp_path / "demo-run"
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    assert manifest["run_id"] == "demo-run"
    assert manifest["source"] == "demo"
    assert manifest["counts"] == {
        "raw": 1,
        "normalized": 2,
        "signals": 1,
        "decisions": 1,
        "matched_pairs": 1,
        "mismatches": 1,
    }
    assert manifest["artifacts"] == {
        "raw": "jsonl/raw.jsonl",
        "normalized": "jsonl/normalized.jsonl",
        "signals": "jsonl/signals.jsonl",
        "decisions": "jsonl/decisions.jsonl",
        "matched_pairs": "jsonl/matched_pairs.jsonl",
        "mismatches": "jsonl/mismatches.jsonl",
    }

    for relative_path in manifest["artifacts"].values():
        path = result.run_dir / relative_path
        assert path.exists(), relative_path
        assert all(line.strip() for line in path.read_text(encoding="utf-8").splitlines())


@pytest.mark.parametrize("run_id", [
    "",
    "../escape",
    "nested/run",
    "nested\\run",
    ".",
    "C:foo",
    "D:bar",
    ":colon",
])
def test_write_run_storage_rejects_path_like_run_ids(tmp_path, run_id):
    with pytest.raises(StorageRunIdError):
        write_run_storage(
            tmp_path,
            run_id,
            source="demo",
            raw_rows=[],
            normalized=[],
            signals=[],
            decisions={},
            matched_pairs=[],
            mismatches=[],
        )


def test_write_run_storage_rejects_run_id_escaping_resolved_root(tmp_path):
    """A run_id that resolves outside the storage root must be rejected."""
    with pytest.raises(StorageRunIdError):
        write_run_storage(
            tmp_path,
            "..\\outside",
            source="demo",
            raw_rows=[],
            normalized=[],
            signals=[],
            decisions={},
            matched_pairs=[],
            mismatches=[],
        )


def test_write_run_storage_accepts_simple_run_id_and_resolves_within_root(tmp_path):
    result = write_run_storage(
        tmp_path,
        "safe-run",
        source="demo",
        raw_rows=[],
        normalized=[],
        signals=[],
        decisions={},
        matched_pairs=[],
        mismatches=[],
    )
    assert result.run_id == "safe-run"
    assert result.run_dir == tmp_path.resolve() / "safe-run"


def test_write_run_storage_rejects_existing_run_id(tmp_path):
    kwargs = {
        "source": "demo",
        "raw_rows": [],
        "normalized": [],
        "signals": [],
        "decisions": {},
        "matched_pairs": [],
        "mismatches": [],
    }

    write_run_storage(tmp_path, "same-run", **kwargs)

    with pytest.raises(StorageRunExistsError):
        write_run_storage(tmp_path, "same-run", **kwargs)
