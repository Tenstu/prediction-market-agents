# Data Schema

## `MarketSnapshot`

| Field | Type | Notes |
| --- | --- | --- |
| `exchange` | `polymarket | kalshi` | Source exchange |
| `market_id` | string | Polymarket `id` or Kalshi `ticker` |
| `event_id` | string | Polymarket `conditionId` or Kalshi `event_ticker` |
| `title` | string | Human-readable market question |
| `category` | string | Optional market category |
| `status` | string | Normalized enough for filtering |
| `close_time` | string | Optional ISO-like timestamp |
| `outcomes` | `OutcomeQuote[]` | Outcome-level quote data |
| `volume_24h` | decimal | Recent trading activity |
| `total_volume` | decimal | Lifetime or reported cumulative volume |
| `liquidity` | decimal | Reported exchange liquidity |
| `raw` | object | Original provider payload for auditability |

## `OutcomeQuote`

| Field | Type | Notes |
| --- | --- | --- |
| `outcome_id` | string | Token id, ticker side, or derived id |
| `name` | string | Outcome label, usually `Yes` or `No` |
| `probability` | decimal | Last price when available, otherwise midpoint |
| `best_bid` | decimal | Optional top bid |
| `best_ask` | decimal | Optional top ask |
| `last_price` | decimal | Last traded price when available |
| `spread` | decimal | `best_ask - best_bid` when both are known |
| `timestamp` | string | Optional snapshot timestamp |

## `AgentDecision`

```json
{
  "decision": "watch | investigate | ignore",
  "confidence": "0.82",
  "summary": "2 signals and 1 risk flags for ...",
  "bull_case": "Audit signals include probability_jump.",
  "bear_case": "Risk flags include wide_spread.",
  "risk_notes": ["wide_spread"],
  "next_actions": ["Compare related markets"]
}
```

## Storage Run MVP

Opt-in local storage writes one run directory per `run_id`:

```text
<storage-dir>/<run_id>/
  manifest.json
  jsonl/raw.jsonl
  jsonl/normalized.jsonl
  jsonl/signals.jsonl
  jsonl/decisions.jsonl
  jsonl/matched_pairs.jsonl
  jsonl/mismatches.jsonl
```

`manifest.json` records `schema_version`, `run_id`, `source`, artifact paths,
and row counts. JSONL rows are UTF-8 and newline-delimited. Pydantic models are
serialized with `model_dump(mode="json")`, so decimals remain JSON strings
rather than floats.
