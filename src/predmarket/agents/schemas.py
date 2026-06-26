from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class AgentDecision(BaseModel):
    decision: Literal["watch", "investigate", "ignore"]
    confidence: Decimal = Field(ge=Decimal("0"), le=Decimal("1"))
    summary: str
    bull_case: str = ""
    bear_case: str = ""
    risk_notes: list[str] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)
