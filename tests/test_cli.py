import json

from typer.testing import CliRunner

from predmarket.cli import app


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
