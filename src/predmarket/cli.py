from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any

import typer

from predmarket.agents.judge import RuleBasedJudge
from predmarket.analysis.scoring import score_markets
from predmarket.models import MarketSnapshot
from predmarket.normalize.mapper import normalize_kalshi_market, normalize_polymarket_market
from predmarket.reports.render import render_markdown_report

app = typer.Typer(help="Prediction market data adapters and signal analysis.", no_args_is_help=True)


@app.callback()
def main() -> None:
    """Prediction market data adapters and signal analysis."""


@app.command()
def demo(
    fixtures: Annotated[
        Path, typer.Option(help="Directory containing sample Polymarket/Kalshi fixture JSON files.")
    ] = Path("examples/fixtures"),
    out: Annotated[Path, typer.Option(help="Directory where demo outputs will be written.")] = Path(
        "examples/outputs"
    ),
) -> None:
    """Run the deterministic fixture-based analysis demo."""

    output_files = run_demo(fixtures=fixtures, out=out)
    typer.echo(f"Wrote {len(output_files)} demo files to {out}")


def run_demo(fixtures: Path, out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    current_markets = _load_current_markets(fixtures)
    previous_markets = _load_previous_markets(fixtures)
    signals = score_markets(current_markets, previous_markets)

    judge = RuleBasedJudge()
    decisions = {signal.market_id: judge.evaluate(signal) for signal in signals}

    snapshot_payload = [market.model_dump(mode="json") for market in current_markets]
    signal_payload = [signal.model_dump(mode="json") for signal in signals]
    decision_payload = [
        decision.model_dump(mode="json") | {"market_id": market_id}
        for market_id, decision in decisions.items()
    ]

    output_files = [
        _write_json(out / "market_snapshot.json", snapshot_payload),
        _write_json(out / "signals.json", signal_payload),
        _write_json(out / "agent_decision.json", decision_payload),
    ]
    report = render_markdown_report(signals, decisions)
    report_path = out / "report.md"
    report_path.write_text(report, encoding="utf-8")
    output_files.append(report_path)
    return output_files


def _load_current_markets(fixtures: Path) -> list[MarketSnapshot]:
    polymarket_payloads = _read_json_list(fixtures / "polymarket_markets_sample.json")
    kalshi_payloads = _read_json_list(fixtures / "kalshi_markets_sample.json")
    return [
        *[normalize_polymarket_market(payload) for payload in polymarket_payloads],
        *[normalize_kalshi_market(payload) for payload in kalshi_payloads],
    ]


def _load_previous_markets(fixtures: Path) -> list[MarketSnapshot]:
    path = fixtures / "previous_snapshot_sample.json"
    if not path.exists():
        return []
    rows = _read_json_list(path)
    return [MarketSnapshot.model_validate(row) for row in rows]


def _read_json_list(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        payload = payload.get("markets", [])
    if not isinstance(payload, list):
        raise typer.BadParameter(f"{path} must contain a JSON list or object with a markets list.")
    return [row for row in payload if isinstance(row, dict)]


def _write_json(path: Path, payload: Any) -> Path:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


if __name__ == "__main__":
    app()
