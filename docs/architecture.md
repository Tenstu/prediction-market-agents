# Architecture

The framework follows a compact version of the layered thinking used by TradingAgents:

```mermaid
flowchart LR
  A["REST adapters"] --> B["Normalize"]
  B --> C["Analyze"]
  C --> D["Agent judge"]
  D --> E["Reports"]
  C --> S["Storage sidecar"]
  F["Fixtures"] --> B
```

## Modules

- `data_sources/`: read-only REST adapters for Polymarket and Kalshi.
- `normalize/`: exchange payload mappers into one schema.
- `analysis/`: value filters, probability tracking, anomaly detection, and scoring.
- `agents/`: prompt builder and deterministic structured judge.
- `reports/`: Markdown report rendering.
- `storage.py`: opt-in local manifest + JSONL run evidence capture.
- `cli.py`: fixture-first demo entrypoint.

## First-Version Scope

The MVP is intentionally not a full multi-agent trading system. It borrows three ideas from TradingAgents:

1. Separate data gathering, analysis, and decision layers.
2. Keep reasoning output structured and inspectable.
3. Treat risk flags separately from audit signals.

Future work can add WebSocket streaming, richer storage querying/backtesting,
and optional LLM structured output. Those extensions should remain opt-in,
read-only, and outside the default offline demo contract.
