"""Base class every decision area inherits from."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AreaResult:
    area_id: int
    area_name: str
    decision: str
    confidence: str   # high | medium | low
    label_type: str   # sourced | calculated | assumed
    formulas_used: list[dict]
    inputs_used: dict
    output_summary: str
    action_steps: list[str]
    risks: list[str]
    what_to_measure: list[str]


class BaseDecisionArea:
    area_id: int = 0
    area_name: str = ""
    category: str = ""

    QUESTIONNAIRE: list[dict] = []   # {question, key, type, unit, required}
    REQUIRED_DATA: list[str] = []

    def analyze(self, inputs: dict[str, Any]) -> AreaResult:
        raise NotImplementedError

    def questionnaire(self) -> list[dict]:
        return self.QUESTIONNAIRE

    def required_data(self) -> list[str]:
        return self.REQUIRED_DATA
