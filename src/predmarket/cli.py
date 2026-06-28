from __future__ import annotations

import json
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Any

import typer

from predmarket.agents.judge import RuleBasedJudge
from predmarket.analysis.matching import MarketMatcher, MismatchDetector
from predmarket.analysis.scoring import score_markets
from predmarket.data_sources.errors import MarketDataError
from predmarket.data_sources.kalshi import KalshiDataSource
from predmarket.data_sources.polymarket import PolymarketDataSource
from predmarket.models import MarketSnapshot
from predmarket.normalize.mapper import normalize_kalshi_market, normalize_polymarket_market
from predmarket.reports.render import render_markdown_report
from predmarket.storage import (
    StorageRunExistsError,
    StorageRunIdError,
    default_run_id,
    prepare_run_directory,
    write_run_storage,
)

app = typer.Typer(help="Prediction market data adapters and signal analysis.", no_args_is_help=True)


class ExchangeChoice(StrEnum):
    polymarket = "polymarket"
    kalshi = "kalshi"
    all = "all"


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
    storage_dir: Annotated[
        Path | None,
        typer.Option(help="Optional local storage root for a manifest + JSONL run record."),
    ] = None,
    run_id: Annotated[
        str | None,
        typer.Option(help="Optional run id for --storage-dir; generated when omitted."),
    ] = None,
) -> None:
    """Run the deterministic fixture-based analysis demo."""

    resolved_run_id = (
        default_run_id("demo") if storage_dir is not None and run_id is None else run_id
    )
    try:
        if storage_dir is not None and resolved_run_id is not None:
            prepare_run_directory(storage_dir, resolved_run_id)
        output_files = run_demo(
            fixtures=fixtures,
            out=out,
            storage_dir=storage_dir,
            run_id=resolved_run_id,
        )
    except (StorageRunExistsError, StorageRunIdError) as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(f"Wrote {len(output_files)} demo files to {out}")
    if storage_dir is not None and resolved_run_id is not None:
        typer.echo(f"Wrote storage run {resolved_run_id} to {storage_dir / resolved_run_id}")


@app.command()
def fetch(
    exchange: Annotated[
        ExchangeChoice,
        typer.Option(help="Which exchange to read from: polymarket, kalshi, or all."),
    ] = ExchangeChoice.all,
    limit: Annotated[
        int, typer.Option(help="Maximum number of markets to fetch per exchange.")
    ] = 20,
    out: Annotated[Path, typer.Option(help="Output JSON path for the normalized snapshot.")] = Path(
        "live_snapshot.json"
    ),
) -> None:
    """Fetch a read-only normalized market snapshot from live REST endpoints.

    This command never trades, signs requests, or needs an API key. It is the
    only networked command; the default `demo` command is fully offline.
    Network, HTTP, and parse failures produce a clear error message (exit 1)
    rather than a traceback. For `--exchange all`, exchanges that succeed are
    still written; only total failure aborts.
    """

    targets = {
        ExchangeChoice.polymarket: PolymarketDataSource,
        ExchangeChoice.kalshi: KalshiDataSource,
    }
    if exchange is ExchangeChoice.all:
        selected = list(targets.items())
    else:
        selected = [(exchange, targets[exchange])]

    snapshots: list[MarketSnapshot] = []
    failures: list[str] = []
    for choice, source_cls in selected:
        name = choice.value
        source = source_cls()
        try:
            try:
                fetched = source.fetch_markets(limit=limit)
            except MarketDataError as exc:
                failures.append(str(exc))
            else:
                snapshots.extend(fetched)
                typer.echo(f"Fetched {len(fetched)} {name} markets.")
        finally:
            try:
                source.close()
            except Exception as exc:  # pragma: no cover - defensive cleanup path
                failures.append(f"[{name}] Could not close data source cleanly: {exc}")

    if not snapshots:
        # Total failure: surface a clear, non-traceback error.
        detail = "; ".join(failures) if failures else "No markets returned."
        typer.echo(
            f"Error: could not fetch any markets. {detail}\n"
            "The default demo command runs fully offline: "
            "python -m predmarket.cli demo",
            err=True,
        )
        raise typer.Exit(code=1)

    out.parent.mkdir(parents=True, exist_ok=True)
    payload = [market.model_dump(mode="json") for market in snapshots]
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    typer.echo(f"Wrote {len(snapshots)} markets to {out}")
    for message in failures:
        typer.echo(f"Warning: {message}", err=True)


def run_demo(
    fixtures: Path,
    out: Path,
    storage_dir: Path | None = None,
    run_id: str | None = None,
) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    current_markets, raw_rows = _load_current_market_inputs(fixtures)
    previous_markets = _load_previous_markets(fixtures)

    matcher = MarketMatcher()
    match_pairs = matcher.find_pairs(current_markets, current_markets)
    mismatch_detector = MismatchDetector()
    mismatch_pairs = mismatch_detector.detect(match_pairs)

    signals = score_markets(current_markets, previous_markets, mismatch_pairs=mismatch_pairs)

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
    report = render_markdown_report(signals, decisions, mismatches=mismatch_pairs)
    report_path = out / "report.md"
    report_path.write_text(report, encoding="utf-8")
    output_files.append(report_path)

    if storage_dir is not None:
        write_run_storage(
            storage_dir,
            run_id or default_run_id("demo"),
            source="demo",
            raw_rows=raw_rows,
            normalized=current_markets,
            signals=signals,
            decisions=decisions,
            matched_pairs=match_pairs,
            mismatches=mismatch_pairs,
        )

    return output_files


def _load_current_markets(fixtures: Path) -> list[MarketSnapshot]:
    return _load_current_market_inputs(fixtures)[0]


def _load_current_market_inputs(
    fixtures: Path,
) -> tuple[list[MarketSnapshot], list[dict[str, Any]]]:
    polymarket_path = fixtures / "polymarket_markets_sample.json"
    kalshi_path = fixtures / "kalshi_markets_sample.json"
    polymarket_payloads = _read_required_json_list(polymarket_path)
    _require_any_key(polymarket_payloads, polymarket_path, ("id", "conditionId"))
    kalshi_payloads = _read_required_json_list(kalshi_path)
    _require_any_key(kalshi_payloads, kalshi_path, ("ticker",))
    markets = [
        *[normalize_polymarket_market(payload) for payload in polymarket_payloads],
        *[normalize_kalshi_market(payload) for payload in kalshi_payloads],
    ]
    raw_rows = [
        *[
            {
                "exchange": "polymarket",
                "source_file": polymarket_path.name,
                "payload": payload,
            }
            for payload in polymarket_payloads
        ],
        *[
            {
                "exchange": "kalshi",
                "source_file": kalshi_path.name,
                "payload": payload,
            }
            for payload in kalshi_payloads
        ],
    ]
    return markets, raw_rows


def _load_previous_markets(fixtures: Path) -> list[MarketSnapshot]:
    path = fixtures / "previous_snapshot_sample.json"
    if not path.exists():
        return []  # the baseline snapshot is optional
    rows = _read_optional_json_list(path)
    return [MarketSnapshot.model_validate(row) for row in rows]


def _read_required_json_list(path: Path) -> list[dict[str, Any]]:
    """Strictly load a required fixture. Missing/empty/bad files fail loudly."""
    if not path.exists():
        raise typer.BadParameter(
            f"Required fixture not found: {path}. "
            "Provide a fixtures directory with polymarket_markets_sample.json and "
            "kalshi_markets_sample.json."
        )
    rows = _parse_json_list(path)
    if not rows:
        raise typer.BadParameter(
            f"Required fixture is empty: {path}. Expected a non-empty JSON list."
        )
    return rows


def _read_optional_json_list(path: Path) -> list[dict[str, Any]]:
    """Load an optional fixture. Missing is allowed; bad JSON still fails loudly."""
    if not path.exists():
        return []
    return _parse_json_list(path)


def _parse_json_list(path: Path) -> list[dict[str, Any]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise typer.BadParameter(f"Fixture {path} is not valid JSON: {exc.msg}") from exc
    if isinstance(payload, dict):
        payload = payload.get("markets", [])
    if not isinstance(payload, list):
        raise typer.BadParameter(
            f"{path} must contain a JSON list or object with a markets list."
        )
    rows: list[dict[str, Any]] = []
    for index, row in enumerate(payload):
        if not isinstance(row, dict):
            raise typer.BadParameter(f"{path} row {index} must be a JSON object.")
        rows.append(row)
    return rows


def _require_any_key(
    rows: list[dict[str, Any]], path: Path, keys: tuple[str, ...]
) -> None:
    for index, row in enumerate(rows):
        if not any(row.get(key) for key in keys):
            joined = "/".join(keys)
            raise typer.BadParameter(f"Missing required {joined} in {path} row {index}.")


def _write_json(path: Path, payload: Any) -> Path:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


if __name__ == "__main__":
    app()
