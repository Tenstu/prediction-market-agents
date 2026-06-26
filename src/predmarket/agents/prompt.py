from __future__ import annotations

from predmarket.models import MarketSignal


def build_judge_prompt(signal: MarketSignal) -> str:
    return "\n".join(
        [
            "You are a prediction-market signal reviewer.",
            "Use the structured market signal below to decide whether to watch, "
            "investigate, or ignore.",
            "Return JSON that matches AgentDecision: decision, confidence, summary, bull_case, "
            "bear_case, risk_notes, next_actions.",
            "",
            f"Market: {signal.title}",
            f"Exchange: {signal.exchange}",
            f"Market ID: {signal.market_id}",
            f"Score: {signal.score}",
            f"Signals: {', '.join(signal.signals) or 'none'}",
            f"Risk flags: {', '.join(signal.risk_flags) or 'none'}",
            f"Rationale: {signal.rationale}",
        ]
    )
