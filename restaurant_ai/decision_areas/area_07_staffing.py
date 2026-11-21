"""Area 7: Staffing and Labor — headcount by shift, scheduling, labor cost %, turnover."""
from __future__ import annotations
from typing import Any
from ._base import BaseDecisionArea, AreaResult
from ..formulas import labor_cost_pct, prime_cost_pct


class StaffingLabor(BaseDecisionArea):
    area_id = 7
    area_name = "Staffing and Labor"
    category = "staffing_labor"

    QUESTIONNAIRE = [
        {"question": "Total monthly labor cost (EGP)?",                 "key": "labor_cost_egp",     "type": "float", "required": True},
        {"question": "Monthly revenue (EGP)?",                          "key": "revenue_egp",        "type": "float", "required": True},
        {"question": "Monthly food cost (EGP)?",                        "key": "food_cost_egp",      "type": "float"},
        {"question": "Total headcount?",                                "key": "headcount",          "type": "int"},
        {"question": "Staff turnover last 12 months (% left)?",         "key": "turnover_pct",       "type": "float"},
        {"question": "Overtime hours last month?",                      "key": "overtime_hours",     "type": "float", "default": 0},
        {"question": "Number of shifts per day?",                       "key": "shifts_per_day",     "type": "int",   "default": 2},
        {"question": "Peak hours identified? (yes/no)",                 "key": "peak_mapped",        "type": "bool",  "default": False},
        {"question": "Egypt minimum wage (EGP/month) if known?",        "key": "min_wage_egp",       "type": "float", "default": 3000},
    ]

    REQUIRED_DATA = [
        "Egypt minimum wage (Ministry of Labor — currently ~3,000 EGP/month)",
        "Sales by hour and day for last 4 weeks",
        "Staff roster with role, hours, and total cost",
        "Egypt Labor Law No.12 (2003) — overtime, termination, social insurance",
    ]

    LABOR_TARGET  = 25.0  # %
    LABOR_MAX     = 30.0
    TURNOVER_WARN = 40.0  # % per year (high for Egypt hospitality)
    PRIME_TARGET  = 60.0  # %

    def analyze(self, inputs: dict[str, Any]) -> AreaResult:
        labor: float    = inputs.get("labor_cost_egp", 0)
        revenue: float  = inputs.get("revenue_egp", 0)
        food: float     = inputs.get("food_cost_egp", 0)
        turnover: float = inputs.get("turnover_pct", 0)
        overtime: float = inputs.get("overtime_hours", 0)
        headcount: int  = inputs.get("headcount", 1)
        peak_mapped     = inputs.get("peak_mapped", False)

        lc = labor_cost_pct(labor, revenue)
        pc = prime_cost_pct(food, labor, revenue) if food else None
        revenue_per_head = revenue / headcount if headcount else 0

        flags = []
        if lc.result > self.LABOR_MAX:
            flags.append(f"labor cost {lc.result:.1f}% > max {self.LABOR_MAX}%")
        elif lc.result > self.LABOR_TARGET:
            flags.append(f"labor cost {lc.result:.1f}% above {self.LABOR_TARGET}% target")
        if pc and pc.result > self.PRIME_TARGET:
            flags.append(f"prime cost {pc.result:.1f}% > {self.PRIME_TARGET}% — danger zone")
        if turnover > self.TURNOVER_WARN:
            flags.append(f"turnover {turnover:.0f}% — high; replacement cost ~1–2 months salary/person")
        if overtime > 40:
            flags.append(f"{overtime:.0f} overtime hours — restructure shifts")
        if not peak_mapped:
            flags.append("peak hours not mapped — scheduling is guesswork")

        if not flags:
            decision = f"Labor cost healthy at {lc.result:.1f}%. Revenue/head: {revenue_per_head:,.0f} EGP."
        else:
            decision = "Staffing action needed: " + " | ".join(flags)

        steps = [
            "Map revenue by hour × day for 4 weeks before next scheduling cycle.",
            "Align roster to demand: cut labour in dead hours, add in peak.",
            "Cap overtime at 10% of total labor cost per month.",
            "Introduce exit interviews to understand turnover drivers.",
        ]
        if lc.result > self.LABOR_MAX:
            steps.insert(0, f"Immediate: audit all roles — cut to target {self.LABOR_TARGET}%.")

        return AreaResult(
            area_id=self.area_id,
            area_name=self.area_name,
            decision=decision,
            confidence="medium",
            label_type="calculated",
            formulas_used=[
                {"name": "labor_cost_pct", "formula": lc.formula_str, "result": f"{lc.result:.1f}%"},
                *(
                    [{"name": "prime_cost_pct", "formula": pc.formula_str, "result": f"{pc.result:.1f}%"}]
                    if pc else []
                ),
            ],
            inputs_used={k: inputs.get(k) for k in
                         ["labor_cost_egp","revenue_egp","headcount","turnover_pct","overtime_hours"]},
            output_summary=decision,
            action_steps=steps,
            risks=[
                "Egypt Labor Law: termination requires documented procedure to avoid legal claims",
                "High turnover in Egypt hospitality: 40–60% annual is industry norm — budget for it",
                "Underpaying below market: experienced staff leave within 3 months",
            ],
            what_to_measure=[
                "Labor cost % weekly",
                "Overtime hours monthly",
                "Turnover rate quarterly",
                "Revenue per labor hour",
            ],
        )
