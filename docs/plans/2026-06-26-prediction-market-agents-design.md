# Prediction Market Agents 设计文档

日期：2026-06-26

## 目标

初始化一个可发布到 GitHub 的轻量 Python 仓库，对接 Polymarket 和 Kalshi 的公开市场数据，提供统一数据结构、分析框架、简单 Agent 判断层、README、示例输出和个人简历入口。

## 产品边界

第一版聚焦 `fetch -> normalize -> analyze -> judge -> report` 的可运行闭环。

- `fetch`：通过 REST snapshot 获取 Polymarket / Kalshi 市场列表；本地示例优先使用 fixtures，避免 README 和测试依赖实时网络。
- `normalize`：把不同交易所字段映射为统一 `MarketSnapshot` / `OutcomeQuote`。
- `analyze`：筛选流动性和价差合适的标的，追踪概率变化，识别跳变、放量、宽价差和跨市场错配等异常。
- `judge`：使用 prompt + structured schema 输出 `watch | investigate | ignore`，默认 mock/rule-based judge，无需 LLM API key。
- `report`：生成 JSON 和 Markdown 示例，便于 GitHub 展示。

明确不做：

- 不实现真实下单、资产组合管理或交易建议。
- 不把 TradingAgents 的多角色图工作流完整克隆到第一版。
- 不强依赖 WebSocket；Polymarket/Kalshi WebSocket 留到 phase 2。
- 不把 live API 作为测试或 README 示例的硬依赖。

## API 边界

Polymarket：

- Gamma API：`https://gamma-api.polymarket.com/markets?active=true&closed=false&limit=...`
- CLOB market data：价格、midpoint、spread、order book、last trade、price history 等 read endpoint。
- WebSocket market channel 可作为后续实时追踪扩展。

Kalshi：

- Market data REST：`https://external-api.kalshi.com/trade-api/v2/markets?status=open&limit=...`
- 字段包含 `ticker`、`event_ticker`、`title`、`yes_bid_dollars`、`yes_ask_dollars`、`last_price_dollars`、`volume_24h` / `volume_24h_dollars` / `liquidity_dollars` 等版本化字段。
- WebSocket v2 需要签名认证，第一版只预留接口，不作为默认路径。

## 统一数据模型

```text
MarketSnapshot
- exchange: polymarket | kalshi
- market_id
- event_id
- title
- category
- status
- close_time
- outcomes: list[OutcomeQuote]
- volume_24h
- total_volume
- liquidity
- raw

OutcomeQuote
- outcome_id
- name
- probability
- best_bid
- best_ask
- last_price
- spread
- timestamp
```

金额和概率在核心模型中使用 `Decimal`，JSON 输出时转为字符串或普通 number，避免浮点误差污染分析逻辑。

## 分析框架

1. Value Candidate Filter
   - 最小 `volume_24h`
   - 最小 `liquidity`
   - 最大 `spread`
   - 合理概率区间，例如 `0.05 <= p <= 0.95`
   - 非关闭状态，且有可交易 outcome

2. Probability Tracker
   - 比较 current snapshot 与 previous snapshot
   - 输出每个 outcome 的 `delta`、`abs_delta`、`direction`、`momentum_label`

3. Anomaly Detector
   - `probability_jump`
   - `volume_spike`
   - `wide_spread`
   - `low_liquidity`
   - `cross_exchange_mismatch`

4. Scoring
   - 把 filters、momentum、anomaly、risk flags 合并为 `MarketSignal`
   - 输出可解释的 `score` 和 `rationale`

## Agent 判断层

借鉴 TradingAgents 的 layered thinking，但第一版压缩为一个轻量判断层：

```text
MarketSignal -> prompt context -> AgentDecision
```

输出 schema：

```json
{
  "decision": "watch",
  "confidence": 0.72,
  "summary": "Strong liquidity with recent probability momentum.",
  "bull_case": "...",
  "bear_case": "...",
  "risk_notes": ["wide_spread"],
  "next_actions": ["Compare against related Kalshi market"]
}
```

默认 judge 是 deterministic mock/rule-based 实现，后续可接 OpenAI-compatible structured output。

## 仓库结构

```text
src/predmarket/
  config.py
  models.py
  data_sources/
  normalize/
  analysis/
  agents/
  reports/
  cli.py
examples/
  fixtures/
  outputs/
docs/
  api_sources.md
  architecture.md
  data_schema.md
resume/
tests/
```

## 验证策略

- Unit tests 覆盖模型序列化、Polymarket/Kalshi normalization、过滤、概率追踪、异常检测、Agent schema。
- CLI 使用 fixtures 生成示例输出，避免网络失败导致 demo 不稳定。
- Live API fetch 是可选路径，失败时给出清晰错误，不影响核心测试。
