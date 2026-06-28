from __future__ import annotations

from predmarket.agents.schemas import AgentDecision
from predmarket.models import CrossExchangeMismatch, MarketSignal


def render_markdown_report(
    signals: list[MarketSignal],
    decisions: dict[str, AgentDecision] | None = None,
    mismatches: list[CrossExchangeMismatch] | None = None,
) -> str:
    decisions = decisions or {}
    lines = [
        "# Prediction Market Signal Report",
        "",
        "| Market ID | Exchange | Score | Decision | Title |",
        "| --- | --- | ---: | --- | --- |",
    ]
    for signal in signals:
        decision = decisions.get(signal.market_id)
        decision_label = decision.decision if decision else "n/a"
        lines.append(
            f"| {signal.market_id} | {signal.exchange} | {signal.score} | "
            f"{decision_label} | {signal.title} |"
        )

    for signal in signals:
        decision = decisions.get(signal.market_id)
        lines.extend(
            ["", f"## {signal.title}", "", f"- Signals: {', '.join(signal.signals) or 'none'}"]
        )
        lines.append(f"- Risk flags: {', '.join(signal.risk_flags) or 'none'}")
        lines.append(f"- Rationale: {signal.rationale}")
        if decision:
            lines.append(f"- Agent summary: {decision.summary}")
            lines.append(f"- Next actions: {', '.join(decision.next_actions)}")

    if mismatches:
        lines.extend(["", "## Cross-Exchange Mismatches", ""])
        for mismatch in mismatches:
            pair = mismatch.pair
            lines.append(
                f"- **{pair.left.title}** ({pair.left.exchange}) vs "
                f"({pair.right.exchange}): "
                f"probability gap = {mismatch.yes_gap}, "
                f"match confidence = {pair.match_confidence} — investigate"
            )

    return "\n".join(lines) + "\n"
