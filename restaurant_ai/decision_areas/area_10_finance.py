"""Area 10: Finance and Growth — cash flow, profit target, cost control, expansion decisions."""
from __future__ import annotations
from typing import Any
from ._base import BaseDecisionArea, AreaResult
from ..formulas import net_profit_pct, break_even_revenue, payback_period_months


class FinanceGrowth(BaseDecisionArea):
    area_id = 10
    area_name = "Finance and Growth"
    category = "finance_growth"

    QUESTIONNAIRE = [
        {"question": "Monthly revenue (EGP)?",                          "key": "revenue_egp",         "type": "float", "required": True},
        {"question": "Monthly total costs (EGP)?",                      "key": "total_costs_egp",     "type": "float", "required": True},
        {"question": "Monthly fixed costs (EGP)?",                      "key": "fixed_costs_egp",     "type": "float"},
        {"question": "Cash in bank right now (EGP)?",                   "key": "cash_egp",            "type": "float"},
        {"question": "Monthly cash burn / net cash flow (EGP)?",        "key": "net_cash_flow_egp",   "type": "float"},
        {"question": "Total original investment (EGP)?",                "key": "investment_egp",      "type": "float"},
        {"question": "Considering expansion? (yes/no)",                 "key": "considering_expansion","type": "bool",  "default": False},
        {"question": "Target profit % to trigger expansion?",           "key": "expansion_trigger_pct","type": "float", "default": 15.0},
        {"question": "Months of trading data available?",               "key": "months_data",         "type": "int"},
        {"question": "Any outstanding loans (EGP)?",                    "key": "debt_egp",            "type": "float", "default": 0},
    ]

    REQUIRED_DATA = [
        "P&L statement last 3 months",
        "Bank statement (cash position)",
        "Accounts payable / receivable",
        "Egypt corporate tax rate (22.5%) and VAT schedule",
    ]

    MIN_MONTHS_BEFORE_EXPANSION = 12
    NET_PROFIT_EXPANSION_FLOOR  = 10.0  # %
    CASH_RUNWAY_MIN_MONTHS      = 3

    def analyze(self, inputs: dict[str, Any]) -> AreaResult:
        revenue: float    = inputs.get("revenue_egp", 0)
        costs: float      = inputs.get("total_costs_egp", 0)
        fixed: float      = inputs.get("fixed_costs_egp", 0)
        cash: float       = inputs.get("cash_egp", 0)
        ncf: float        = inputs.get("net_cash_flow_egp", 0)
        invest: float     = inputs.get("investment_egp", 0)
        expanding: bool   = inputs.get("considering_expansion", False)
        months: int       = inputs.get("months_data", 0)
        debt: float       = inputs.get("debt_egp", 0)
        exp_trigger: float = inputs.get("expansion_trigger_pct", 15.0)

        np = net_profit_pct(revenue, costs)
        monthly_profit = revenue - costs
        pb = payback_period_months(invest, monthly_profit) if invest and monthly_profit > 0 else None
        be = break_even_revenue(fixed, 100 - (costs - fixed) / revenue * 100) if fixed and revenue else None

        runway = cash / abs(ncf) if ncf < 0 and cash else float("inf")

        flags = []
        if np.result < 5:
            flags.append(f"net profit {np.result:.1f}% — critically low; immediate cost review")
        elif np.result < 10:
            flags.append(f"net profit {np.result:.1f}% — below 10% target")
        if runway < self.CASH_RUNWAY_MIN_MONTHS and ncf < 0:
            flags.append(f"cash runway {runway:.1f} months — urgent cash management needed")
        if expanding:
            if np.result < self.NET_PROFIT_EXPANSION_FLOOR:
                flags.append(f"expansion: net profit {np.result:.1f}% < {self.NET_PROFIT_EXPANSION_FLOOR}% — not ready")
            if months < self.MIN_MONTHS_BEFORE_EXPANSION:
                flags.append(f"only {months} months of data — too early to expand reliably")
        if debt > 0 and monthly_profit > 0:
            debt_coverage = monthly_profit / (debt / 60)  # rough 5-year payoff
            if debt_coverage < 1.5:
                flags.append(f"debt coverage ratio {debt_coverage:.1f} — tight")

        if not flags:
            decision = (
                f"Finance healthy. Net profit {np.result:.1f}%. "
                + (f"Payback ~{pb.result:.0f} months." if pb else "")
            )
        else:
            decision = "Finance/growth attention needed: " + " | ".join(flags)

        expansion_advice = ""
        if expanding:
            if np.result >= exp_trigger and months >= self.MIN_MONTHS_BEFORE_EXPANSION:
                expansion_advice = "Expansion signal: metrics support opening a second branch. Run branch-comparison model first."
            else:
                expansion_advice = f"Expansion: not yet. Reach {exp_trigger}% net profit and {self.MIN_MONTHS_BEFORE_EXPANSION} months stable data first."

        return AreaResult(
            area_id=self.area_id,
            area_name=self.area_name,
            decision=decision + (" " + expansion_advice if expansion_advice else ""),
            confidence="medium",
            label_type="calculated",
            formulas_used=[
                {"name": "net_profit_pct", "formula": np.formula_str, "result": f"{np.result:.1f}%"},
                *(
                    [{"name": "payback_period", "formula": pb.formula_str,
                      "result": f"{pb.result:.0f} months"}] if pb else []
                ),
            ],
            inputs_used={k: inputs.get(k) for k in
                         ["revenue_egp","total_costs_egp","cash_egp","net_cash_flow_egp",
                          "investment_egp","considering_expansion","months_data"]},
            output_summary=decision,
            action_steps=[
                "Build a rolling 13-week cash flow forecast — update every Sunday.",
                "Set a cash reserve floor of 3 months' fixed costs before any expansion.",
                f"Target net profit ≥ {exp_trigger}% for 3 consecutive months before branch decision.",
                "Separate bank accounts for VAT, payroll, and operating — avoid mixing.",
            ],
            risks=[
                "EGP inflation erodes real profit faster than nominal numbers show",
                "Expansion too early: second branch loses cash while first branch declines",
                "Tax audit risk if bookkeeping is informal",
            ],
            what_to_measure=[
                "Net profit % monthly",
                "Cash runway weeks",
                "Break-even revenue vs actual revenue",
                "Debt coverage ratio",
            ],
        )
