from decimal import Decimal

import pytest
from pydantic import ValidationError

from predmarket.agents.judge import RuleBasedJudge
from predmarket.agents.prompt import build_judge_prompt
from predmarket.agents.schemas import AgentDecision
from predmarket.models import MarketSignal, MarketSnapshot, OutcomeQuote
from predmarket.reports.render import render_markdown_report


def _signal(score: str = "0.82") -> MarketSignal:
    snapshot = MarketSnapshot(
        exchange="polymarket",
        market_id="pm-fed",
        event_id="cond-fed",
        title="Will the Fed cut rates in July?",
        category="Economics",
        status="open",
        volume_24h=Decimal("1200"),
        total_volume=Decimal("20000"),
        liquidity=Decimal("3000"),
        outcomes=[
            OutcomeQuote(
                outcome_id="yes-token",
                name="Yes",
                probability=Decimal("0.64"),
                last_price=Decimal("0.64"),
            )
        ],
    )
    return MarketSignal(
        market_id="pm-fed",
        exchange="polymarket",
        title=snapshot.title,
        score=Decimal(score),
        signals=["probability_jump", "volume_spike"],
        rationale="2 signals detected; 1 risk flags detected.",
        risk_flags=["wide_spread"],
        probability_moves=[],
        snapshot=snapshot,
    )


def test_agent_decision_schema_rejects_unknown_decision():
    with pytest.raises(ValidationError):
        AgentDecision(decision="buy", confidence=Decimal("0.9"), summary="Invalid action")


def test_build_judge_prompt_includes_structured_signal_context():
    prompt = build_judge_prompt(_signal())

    assert "Will the Fed cut rates in July?" in prompt
    assert "probability_jump" in prompt
    assert "wide_spread" in prompt
    assert "Return JSON" in prompt


def test_rule_based_judge_returns_structured_investigate_decision():
    decision = RuleBasedJudge().evaluate(_signal())

    assert decision.decision == "investigate"
    assert decision.confidence == Decimal("0.82")
    assert "2 signals" in decision.summary
    assert "probability_jump" in decision.bull_case
    assert "wide_spread" in decision.risk_notes
    assert decision.next_actions == ["Compare related markets", "Check latest news catalyst"]


def test_render_markdown_report_outputs_table_and_decision_details():
    signal = _signal()
    decision = RuleBasedJudge().evaluate(signal)

    report = render_markdown_report([signal], {"pm-fed": decision})

    assert "# Prediction Market Signal Report" in report
    assert "| pm-fed | polymarket | 0.82 | investigate |" in report
    assert "Will the Fed cut rates in July?" in report
    assert "Check latest news catalyst" in report
