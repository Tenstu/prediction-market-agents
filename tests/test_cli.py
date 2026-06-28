import json
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from predmarket.cli import app
from predmarket.data_sources.errors import DataSourceHttpError
from predmarket.models import MarketSnapshot, OutcomeQuote


def _snapshot(market_id: str, exchange: str) -> MarketSnapshot:
    return MarketSnapshot(
        exchange=exchange,
        market_id=market_id,
        title=f"Live market {market_id}",
        status="open",
        outcomes=[
            OutcomeQuote(
                outcome_id=f"{market_id}:YES", name="Yes", probability=Decimal("0.6")
            )
        ],
    )


class _RealLikeSource:
    """Mimics the real adapter contract: __init__ + fetch_markets + close, no context manager."""

    def __init__(self, markets, exc=None):
        self._markets = markets
        self._exc = exc
        self.closed = False

    def fetch_markets(self, limit: int = 20):
        if self._exc:
            raise self._exc
        return list(self._markets)

    def close(self):
        self.closed = True


class _StubSource:
    """Minimal adapter stub: yields canned markets or raises from fetch_markets."""

    def __init__(self, markets, exc=None):
        self._markets = markets
        self._exc = exc

    def fetch_markets(self, limit: int = 20):
        if self._exc:
            raise self._exc
        return list(self._markets)

    def close(self):
        pass


class _CloseRaisesSource(_StubSource):
    def close(self):
        raise RuntimeError("close failed")


def test_fetch_uses_real_adapter_contract_without_context_manager(tmp_path):
    out = tmp_path / "live_snapshot.json"
    source = _RealLikeSource([_snapshot("pm-1", "polymarket")])

    with patch("predmarket.cli.PolymarketDataSource", lambda: source):
        result = CliRunner().invoke(
            app, ["fetch", "--exchange", "polymarket", "--limit", "5", "--out", str(out)]
        )

    assert result.exit_code == 0, result.output
    assert "Traceback" not in result.output
    assert source.closed is True
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert len(payload) == 1


def test_fetch_real_adapter_error_is_handled_and_closed(tmp_path):
    out = tmp_path / "live_snapshot.json"
    source = _RealLikeSource(
        [],
        exc=DataSourceHttpError(
            "Polymarket returned HTTP 503.", status_code=503, exchange="polymarket"
        ),
    )

    with patch("predmarket.cli.PolymarketDataSource", lambda: source):
        result = CliRunner().invoke(
            app, ["fetch", "--exchange", "polymarket", "--limit", "5", "--out", str(out)]
        )

    assert result.exit_code == 1, result.output
    assert "Traceback" not in result.output
    assert source.closed is True


def test_demo_command_generates_snapshot_signals_decisions_and_report(tmp_path):
    fixtures = tmp_path / "fixtures"
    outputs = tmp_path / "outputs"
    fixtures.mkdir()
    (fixtures / "polymarket_markets_sample.json").write_text(
        json.dumps(
            [
                {
                    "id": "pm-fed",
                    "conditionId": "cond-fed",
                    "question": "Will the Fed cut rates in July?",
                    "category": "Economics",
                    "active": True,
                    "closed": False,
                    "outcomes": '["Yes", "No"]',
                    "outcomePrices": '["0.64", "0.36"]',
                    "volume24hr": "1200",
                    "volumeNum": "20000",
                    "liquidityNum": "3000",
                }
            ]
        ),
        encoding="utf-8",
    )
    (fixtures / "kalshi_markets_sample.json").write_text(
        json.dumps(
            [
                {
                    "ticker": "KX-FEDCUT-26JUL",
                    "event_ticker": "KX-FEDCUT",
                    "title": "Fed cuts rates by July?",
                    "category": "Economics",
                    "status": "open",
                    "yes_bid_dollars": "0.60",
                    "yes_ask_dollars": "0.66",
                    "last_price_dollars": "0.63",
                    "volume_24h": 950,
                    "volume": 4100,
                    "liquidity_dollars": "2200",
                }
            ]
        ),
        encoding="utf-8",
    )
    (fixtures / "previous_snapshot_sample.json").write_text(
        json.dumps(
            [
                {
                    "exchange": "polymarket",
                    "market_id": "pm-fed",
                    "event_id": "cond-fed",
                    "title": "Will the Fed cut rates in July?",
                    "status": "open",
                    "outcomes": [
                        {"outcome_id": "pm-fed:Yes", "name": "Yes", "probability": "0.50"}
                    ],
                }
            ]
        ),
        encoding="utf-8",
    )

    result = CliRunner().invoke(app, ["demo", "--fixtures", str(fixtures), "--out", str(outputs)])

    assert result.exit_code == 0, result.output
    assert (outputs / "market_snapshot.json").exists()
    assert (outputs / "signals.json").exists()
    assert (outputs / "agent_decision.json").exists()
    assert (outputs / "report.md").exists()
    signals = json.loads((outputs / "signals.json").read_text(encoding="utf-8"))
    decisions = json.loads((outputs / "agent_decision.json").read_text(encoding="utf-8"))
    assert signals[0]["market_id"] == "pm-fed"
    assert decisions[0]["decision"] in {"watch", "investigate", "ignore"}
    assert "Prediction Market Signal Report" in (outputs / "report.md").read_text(encoding="utf-8")


def test_demo_command_can_write_opt_in_storage_run_without_changing_output_set(tmp_path):
    fixtures = Path(__file__).resolve().parents[1] / "examples" / "fixtures"
    outputs = tmp_path / "outputs"
    storage = tmp_path / "storage"

    result = CliRunner().invoke(
        app,
        [
            "demo",
            "--fixtures",
            str(fixtures),
            "--out",
            str(outputs),
            "--storage-dir",
            str(storage),
            "--run-id",
            "cli-demo-run",
        ],
    )

    assert result.exit_code == 0, result.output
    assert {path.name for path in outputs.iterdir()} == {
        "market_snapshot.json",
        "signals.json",
        "agent_decision.json",
        "report.md",
    }
    manifest = json.loads(
        (storage / "cli-demo-run" / "manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["run_id"] == "cli-demo-run"
    assert manifest["artifacts"]["raw"] == "jsonl/raw.jsonl"
    assert manifest["counts"]["matched_pairs"] >= 1


def test_demo_storage_rejects_path_like_run_id_without_traceback(tmp_path):
    fixtures = Path(__file__).resolve().parents[1] / "examples" / "fixtures"
    outputs = tmp_path / "outputs"

    result = CliRunner().invoke(
        app,
        [
            "demo",
            "--fixtures",
            str(fixtures),
            "--out",
            str(outputs),
            "--storage-dir",
            str(tmp_path / "storage"),
            "--run-id",
            "../escape",
        ],
    )

    assert result.exit_code == 1
    assert "run_id must be a non-empty path segment" in result.output
    assert "Traceback" not in result.output
    assert not outputs.exists()


# --- Strict fixture loading: bad/missing inputs must fail loudly, never silently empty. ---


def test_demo_strict_fails_when_required_fixture_missing(tmp_path):
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    # Only provide kalshi; polymarket_markets_sample.json is absent.
    (fixtures / "kalshi_markets_sample.json").write_text(
        json.dumps([{"ticker": "KX-1", "title": "x", "status": "open"}]), encoding="utf-8"
    )
    outputs = tmp_path / "outputs"

    result = CliRunner().invoke(app, ["demo", "--fixtures", str(fixtures), "--out", str(outputs)])

    assert result.exit_code != 0
    assert "Required fixture not found" in result.output
    assert "polymarket_markets_sample.json" in result.output
    # No empty report should be written.
    assert not (outputs / "report.md").exists()


def test_demo_strict_fails_on_bad_json_with_friendly_message(tmp_path):
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    (fixtures / "polymarket_markets_sample.json").write_text("{ not valid json", encoding="utf-8")
    (fixtures / "kalshi_markets_sample.json").write_text("[]", encoding="utf-8")
    outputs = tmp_path / "outputs"

    result = CliRunner().invoke(app, ["demo", "--fixtures", str(fixtures), "--out", str(outputs)])

    assert result.exit_code != 0
    assert "not valid JSON" in result.output
    # Tracebacks must not leak to the user.
    assert "Traceback" not in result.output


def test_demo_strict_fails_on_empty_required_fixture(tmp_path):
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    (fixtures / "polymarket_markets_sample.json").write_text("[]", encoding="utf-8")
    (fixtures / "kalshi_markets_sample.json").write_text("[]", encoding="utf-8")
    outputs = tmp_path / "outputs"

    result = CliRunner().invoke(app, ["demo", "--fixtures", str(fixtures), "--out", str(outputs)])

    assert result.exit_code != 0
    assert "Required fixture is empty" in result.output


def test_demo_strict_fails_on_non_object_fixture_row(tmp_path):
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    (fixtures / "polymarket_markets_sample.json").write_text(
        json.dumps(["not an object"]), encoding="utf-8"
    )
    (fixtures / "kalshi_markets_sample.json").write_text(
        json.dumps([{"ticker": "KX-1", "title": "x", "status": "open"}]),
        encoding="utf-8",
    )
    outputs = tmp_path / "outputs"

    result = CliRunner().invoke(app, ["demo", "--fixtures", str(fixtures), "--out", str(outputs)])

    assert result.exit_code != 0
    assert "row 0 must be a JSON object" in result.output
    assert "Traceback" not in result.output


def test_demo_strict_fails_on_missing_fixture_identifier(tmp_path):
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    (fixtures / "polymarket_markets_sample.json").write_text(
        json.dumps([{"question": "Missing id?"}]), encoding="utf-8"
    )
    (fixtures / "kalshi_markets_sample.json").write_text(
        json.dumps([{"ticker": "KX-1", "title": "x", "status": "open"}]),
        encoding="utf-8",
    )
    outputs = tmp_path / "outputs"

    result = CliRunner().invoke(app, ["demo", "--fixtures", str(fixtures), "--out", str(outputs)])

    assert result.exit_code != 0
    assert "required id/conditionId" in result.output
    assert "Traceback" not in result.output


def test_demo_optional_previous_snapshot_can_be_absent(tmp_path):
    """The baseline snapshot is optional; only current fixtures are required."""
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    (fixtures / "polymarket_markets_sample.json").write_text(
        json.dumps(
            [{"id": "pm-1", "question": "q?", "active": True, "closed": False, "outcomes": "[]"}]
        ),
        encoding="utf-8",
    )
    (fixtures / "kalshi_markets_sample.json").write_text(
        json.dumps([{"ticker": "KX-1", "title": "x", "status": "open"}]), encoding="utf-8"
    )
    outputs = tmp_path / "outputs"

    result = CliRunner().invoke(app, ["demo", "--fixtures", str(fixtures), "--out", str(outputs)])

    assert result.exit_code == 0, result.output
    assert (outputs / "report.md").exists()


# --- fetch: live-first, read-only, friendly errors, partial-fail tolerant. ---


def test_fetch_all_writes_snapshot_and_no_traceback(tmp_path, monkeypatch):
    out = tmp_path / "live_snapshot.json"
    poly_stub = _StubSource([_snapshot("pm-1", "polymarket")])
    kalshi_stub = _StubSource([_snapshot("KX-1", "kalshi")])

    with patch("predmarket.cli.PolymarketDataSource", lambda: poly_stub), patch(
        "predmarket.cli.KalshiDataSource", lambda: kalshi_stub
    ):
        result = CliRunner().invoke(
            app, ["fetch", "--exchange", "all", "--limit", "20", "--out", str(out)]
        )

    assert result.exit_code == 0, result.output
    assert "Traceback" not in result.output
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert {row["exchange"] for row in payload} == {"polymarket", "kalshi"}
    assert len(payload) == 2


def test_fetch_partial_failure_writes_successes_and_warns(tmp_path):
    out = tmp_path / "live_snapshot.json"
    poly_stub = _StubSource([_snapshot("pm-1", "polymarket")])
    kalshi_stub = _StubSource(
        [], exc=DataSourceHttpError("Kalshi returned HTTP 503.", status_code=503, exchange="kalshi")
    )

    with patch("predmarket.cli.PolymarketDataSource", lambda: poly_stub), patch(
        "predmarket.cli.KalshiDataSource", lambda: kalshi_stub
    ):
        result = CliRunner().invoke(
            app, ["fetch", "--exchange", "all", "--limit", "20", "--out", str(out)]
        )

    # Partial success: exit 0, successes written, failure surfaced as warning.
    assert result.exit_code == 0, result.output
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert len(payload) == 1 and payload[0]["exchange"] == "polymarket"
    assert "Kalshi returned HTTP 503" in result.output
    assert "Traceback" not in result.output


def test_fetch_cleanup_failure_warns_without_losing_success(tmp_path):
    out = tmp_path / "live_snapshot.json"
    poly_stub = _CloseRaisesSource([_snapshot("pm-1", "polymarket")])

    with patch("predmarket.cli.PolymarketDataSource", lambda: poly_stub):
        result = CliRunner().invoke(
            app, ["fetch", "--exchange", "polymarket", "--limit", "5", "--out", str(out)]
        )

    assert result.exit_code == 0, result.output
    assert "Could not close data source cleanly" in result.output
    assert "Traceback" not in result.output
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert len(payload) == 1


def test_fetch_total_failure_exits_nonzero_without_traceback(tmp_path):
    out = tmp_path / "live_snapshot.json"
    poly_stub = _StubSource(
        [],
        exc=DataSourceHttpError(
            "Polymarket returned HTTP 503.", status_code=503, exchange="polymarket"
        ),
    )
    kalshi_stub = _StubSource(
        [], exc=DataSourceHttpError("Kalshi returned HTTP 503.", status_code=503, exchange="kalshi")
    )

    with patch("predmarket.cli.PolymarketDataSource", lambda: poly_stub), patch(
        "predmarket.cli.KalshiDataSource", lambda: kalshi_stub
    ):
        result = CliRunner().invoke(
            app, ["fetch", "--exchange", "all", "--limit", "20", "--out", str(out)]
        )

    assert result.exit_code == 1
    assert "could not fetch any markets" in result.output
    assert "Traceback" not in result.output
    assert not out.exists()


def test_fetch_single_exchange_polymarket(tmp_path):
    out = tmp_path / "live_snapshot.json"
    poly_stub = _StubSource([_snapshot("pm-1", "polymarket")])

    with patch("predmarket.cli.PolymarketDataSource", lambda: poly_stub):
        result = CliRunner().invoke(
            app, ["fetch", "--exchange", "polymarket", "--limit", "5", "--out", str(out)]
        )

    assert result.exit_code == 0, result.output
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert len(payload) == 1 and payload[0]["market_id"] == "pm-1"


@pytest.mark.parametrize("exchange", ["polymarket", "kalshi", "all"])
def test_fetch_rejects_invalid_exchange_choice(exchange):
    # Typer validates the enum before our code runs; non-choices exit non-zero.
    result = CliRunner().invoke(app, ["fetch", "--exchange", "nonsense"])
    assert result.exit_code != 0
