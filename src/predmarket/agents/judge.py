from __future__ import annotations

from decimal import Decimal

from predmarket.agents.schemas import AgentDecision
from predmarket.models import MarketSignal


class RuleBasedJudge:
    """Deterministic structured judge for demos and tests."""

    def evaluate(self, signal: MarketSignal) -> AgentDecision:
        if signal.score >= Decimal("0.75") and signal.signals:
            decision = "investigate"
        elif signal.score >= Decimal("0.45"):
            decision = "watch"
        else:
            decision = "ignore"

        next_actions = self._next_actions(signal)
        return AgentDecision(
            decision=decision,
            confidence=signal.score,
            summary=(
                f"{len(signal.signals)} signals and "
                f"{len(signal.risk_flags)} risk flags detected."
            ),
            bull_case=self._bull_case(signal),
            bear_case=self._bear_case(signal),
            risk_notes=signal.risk_flags,
            next_actions=next_actions,
        )

    def _bull_case(self, signal: MarketSignal) -> str:
        if not signal.signals:
            return "No strong positive market-structure signal detected."
        return f"Positive signals include {', '.join(signal.signals)}."

    def _bear_case(self, signal: MarketSignal) -> str:
        if not signal.risk_flags:
            return "No major liquidity or spread risk flag detected."
        return f"Risk flags include {', '.join(signal.risk_flags)}."

    def _next_actions(self, signal: MarketSignal) -> list[str]:
        actions: list[str] = []
        has_mismatch = any("cross_exchange_mismatch" in s for s in signal.signals)
        if has_mismatch:
            actions.append("Verify event definitions match across exchanges")
        if signal.signals:
            actions.extend(["Compare related markets", "Check latest news catalyst"])
        if "low_liquidity" in signal.risk_flags:
            actions.append("Verify order book depth before treating the move as actionable")
        return actions or ["Keep on watchlist for the next snapshot"]
