from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel

JSONL_ARTIFACTS = (
    "raw",
    "normalized",
    "signals",
    "decisions",
    "matched_pairs",
    "mismatches",
)
SCHEMA_VERSION = "predmarket-storage-mvp-v1"


class StorageRunIdError(ValueError):
    """Raised when a storage run id could escape the selected storage root."""


class StorageRunExistsError(FileExistsError):
    """Raised when a storage run would overwrite an existing run directory."""


@dataclass(frozen=True)
class StorageRunResult:
    run_id: str
    run_dir: Path
    manifest_path: Path
    artifact_paths: dict[str, Path]


def default_run_id(prefix: str = "demo") -> str:
    """Create an offline-safe run id for opt-in local storage."""
    return f"{prefix}-{uuid4().hex[:12]}"


def write_run_storage(
    root: Path,
    run_id: str,
    *,
    source: str,
    raw_rows: Sequence[Mapping[str, Any]],
    normalized: Sequence[Any],
    signals: Sequence[Any],
    decisions: Mapping[str, Any],
    matched_pairs: Sequence[Any],
    mismatches: Sequence[Any],
) -> StorageRunResult:
    """Write one read-only audit run as manifest + JSONL artifacts.

    This persists local analysis evidence only. It never calls provider APIs,
    submits orders, signs requests, or mutates exchange state.
    """
    safe_run_id, run_dir = prepare_run_directory(root, run_id)
    jsonl_dir = run_dir / "jsonl"
    jsonl_dir.mkdir(parents=True, exist_ok=True)

    artifact_rows: dict[str, list[Any]] = {
        "raw": list(raw_rows),
        "normalized": list(normalized),
        "signals": list(signals),
        "decisions": _decision_rows(decisions),
        "matched_pairs": list(matched_pairs),
        "mismatches": list(mismatches),
    }

    artifact_paths: dict[str, Path] = {}
    for name in JSONL_ARTIFACTS:
        path = jsonl_dir / f"{name}.jsonl"
        _write_jsonl(path, artifact_rows[name])
        artifact_paths[name] = path

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "run_id": safe_run_id,
        "source": source,
        "artifacts": {name: f"jsonl/{name}.jsonl" for name in JSONL_ARTIFACTS},
        "counts": {name: len(artifact_rows[name]) for name in JSONL_ARTIFACTS},
    }
    manifest_path = run_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return StorageRunResult(
        run_id=safe_run_id,
        run_dir=run_dir,
        manifest_path=manifest_path,
        artifact_paths=artifact_paths,
    )


def prepare_run_directory(root: Path, run_id: str) -> tuple[str, Path]:
    """Validate storage target without creating files."""
    safe_run_id = _validate_run_id(run_id)
    run_dir = (root / safe_run_id).resolve()
    root_resolved = root.resolve()
    try:
        run_dir.relative_to(root_resolved)
    except ValueError:
        raise StorageRunIdError("run_id must not escape the storage root.") from None
    if run_dir.exists():
        raise StorageRunExistsError(f"storage run already exists: {run_dir}")
    return safe_run_id, run_dir


def _validate_run_id(run_id: str) -> str:
    value = run_id.strip()
    if not value or value in {".", ".."} or "/" in value or "\\" in value:
        raise StorageRunIdError(
            "run_id must be a non-empty path segment, not a relative or nested path."
        )
    if ":" in value:
        raise StorageRunIdError(
            "run_id must be a non-empty path segment, not a relative or nested path."
        )
    return value


def _decision_rows(decisions: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for market_id, decision in decisions.items():
        payload = _jsonable(decision)
        if isinstance(payload, dict):
            rows.append({"market_id": market_id, **payload})
        else:
            rows.append({"market_id": market_id, "decision": payload})
    return rows


def _write_jsonl(path: Path, rows: Sequence[Any]) -> None:
    lines = [
        json.dumps(_jsonable(row), ensure_ascii=False, default=str)
        for row in rows
    ]
    path.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")


def _jsonable(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, Sequence) and not isinstance(value, str | bytes | bytearray):
        return [_jsonable(item) for item in value]
    return value
