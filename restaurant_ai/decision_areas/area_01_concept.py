"""Area 1: Concept and Feasibility — which concept, cuisine, customer; break-even and payback."""
from __future__ import annotations
from typing import Any
from ._base import BaseDecisionArea, AreaResult
from ..formulas import break_even_revenue, break_even_covers, payback_period_months, net_profit_pct


class ConceptFeasibility(BaseDecisionArea):
    area_id = 1
    area_name = "Concept and Feasibility"
    category = "concept_feasibility"

    QUESTIONNAIRE = [
        {"question": "What cuisine type are you considering?",          "key": "cuisine",             "type": "text",  "required": True},
        {"question": "Target customer (family, office, tourist...)?",   "key": "target_customer",     "type": "text",  "required": True},
        {"question": "Planned venue type?",                             "key": "venue_type",          "type": "choice",
         "options": ["dine-in","delivery","cloud_kitchen","cafe","fine_dining"], "required": True},
        {"question": "Number of seats?",                                "key": "seats",               "type": "int",   "required": True},
        {"question": "Planned average check per person (EGP)?",         "key": "avg_check_egp",       "type": "float", "required": True},
        {"question": "Expected covers per day?",                        "key": "covers_per_day",      "type": "int",   "required": True},
        {"question": "Open days per week?",                             "key": "open_days_per_week",  "type": "int",   "default": 7},
        {"question": "Target food cost % (Egypt avg 28-32)?",           "key": "food_cost_target_pct","type": "float", "default": 30.0},
        {"question": "Estimated fixed monthly costs (EGP)?",           "key": "fixed_costs_egp",     "type": "float", "required": True},
        {"question": "Total startup investment (EGP)?",                 "key": "investment_egp",      "type": "float", "required": True},
    ]

    REQUIRED_DATA = [
        "Local competitor pricing (EGP)",
        "Foot traffic data or area demographics",
        "Rent per sqm for target location",
        "Egypt minimum wage and labor rates",
    ]

    def analyze(self, inputs: dict[str, Any]) -> AreaResult:
        seats: int              = inputs.get("seats", 0)
        avg_check: float        = inputs.get("avg_check_egp", 0)
        covers_day: int         = inputs.get("covers_per_day", 0)
        open_days: int          = inputs.get("open_days_per_week", 7)
        food_pct: float         = inputs.get("food_cost_target_pct", 30.0)
        fixed: float            = inputs.get("fixed_costs_egp", 0)
        investment: float       = inputs.get("investment_egp", 0)

        monthly_revenue = avg_check * covers_day * open_days * (52 / 12)
        variable_pct = food_pct + 25   # rough variable (food + portion of labor)

        be_rev = break_even_revenue(fixed, 100 - variable_pct)
        be_cov = break_even_covers(fixed, avg_check, variable_pct)

        estimated_costs = fixed + (monthly_revenue * variable_pct / 100)
        np = net_profit_pct(monthly_revenue, estimated_costs)
        pb = payback_period_months(investment, monthly_revenue - estimated_costs)

        feasible = (
            monthly_revenue > be_rev.result
            and np.result >= 8
            and pb.result <= 24
        )

        if feasible:
            decision = f"Concept looks feasible. Break-even at {be_rev.result:,.0f} EGP/month; your projection is {monthly_revenue:,.0f}. Payback ~{pb.result:.0f} months."
            confidence = "medium"
        else:
            gaps = []
            if monthly_revenue <= be_rev.result:
                gaps.append(f"revenue ({monthly_revenue:,.0f}) below break-even ({be_rev.result:,.0f})")
            if np.result < 8:
                gaps.append(f"net margin {np.result:.1f}% below 8% target")
            if pb.result > 24:
                gaps.append(f"payback {pb.result:.0f} months > 24-month target")
            decision = "Concept needs adjustment: " + "; ".join(gaps)
            confidence = "medium"

        return AreaResult(
            area_id=self.area_id,
            area_name=self.area_name,
            decision=decision,
            confidence=confidence,
            label_type="calculated",
            formulas_used=[
                {"name": "break_even_revenue", "formula": be_rev.formula_str, "result": f"{be_rev.result:,.0f} EGP/month"},
                {"name": "break_even_covers",  "formula": be_cov.formula_str, "result": f"{be_cov.result:,.0f} covers/month"},
                {"name": "net_profit_pct",      "formula": np.formula_str,     "result": f"{np.result:.1f}%"},
                {"name": "payback_period",      "formula": pb.formula_str,     "result": f"{pb.result:.0f} months"},
            ],
            inputs_used={k: inputs.get(k) for k in
                         ["cuisine","venue_type","seats","avg_check_egp","covers_per_day","fixed_costs_egp","investment_egp"]},
            output_summary=decision,
            action_steps=[
                "Validate avg_check with local competitor visits.",
                f"Keep food cost ≤ {food_pct}% — cost every recipe before opening.",
                "Build a 12-month cash plan using break-even as the floor.",
                "Survey target customers to validate demand before signing lease.",
            ],
            risks=[
                "Demand assumption not validated (assumed, not sourced)",
                "EGP inflation may push fixed costs higher",
                "Competitor may undercut pricing",
            ],
            what_to_measure=[
                "Daily covers vs break-even covers",
                "Food cost % weekly",
                "Net profit monthly",
            ],
        )
