"""Area 9: Marketing, Sales, and Retention — channels, delivery platforms, loyalty, reviews."""
from __future__ import annotations
from typing import Any
from ._base import BaseDecisionArea, AreaResult
from ..formulas import customer_acquisition_cost, repeat_rate, customer_lifetime_value


EGYPT_DELIVERY_PLATFORMS = [
    {"name": "Talabat",   "commission_pct": 25, "note": "Largest platform in Egypt"},
    {"name": "Elmenus",   "commission_pct": 20, "note": "Strong in Cairo / Alexandria"},
    {"name": "Deliveroo", "commission_pct": 25, "note": "Premium segment"},
    {"name": "Own delivery","commission_pct": 0, "note": "Full margin but logistics cost ~8–12%"},
]


class MarketingSales(BaseDecisionArea):
    area_id = 9
    area_name = "Marketing, Sales, and Retention"
    category = "marketing_sales"

    QUESTIONNAIRE = [
        {"question": "Monthly marketing spend (EGP)?",                  "key": "marketing_spend_egp","type": "float"},
        {"question": "New customers last month?",                       "key": "new_customers",      "type": "int"},
        {"question": "Total customers last month?",                     "key": "total_customers",    "type": "int"},
        {"question": "Returning customers last month?",                 "key": "returning_customers","type": "int"},
        {"question": "Avg check per person (EGP)?",                     "key": "avg_check_egp",      "type": "float"},
        {"question": "Avg visits per customer per year?",               "key": "visits_per_year",    "type": "float", "default": 4.0},
        {"question": "Google / TripAdvisor rating (1–5)?",              "key": "review_score",       "type": "float"},
        {"question": "Active social media channels?",                   "key": "social_channels",    "type": "text"},
        {"question": "Using delivery platforms?",                       "key": "uses_delivery",      "type": "bool",  "default": False},
        {"question": "Delivery % of total revenue?",                    "key": "delivery_pct",       "type": "float", "default": 0},
        {"question": "Loyalty program in place?",                       "key": "has_loyalty",        "type": "bool",  "default": False},
    ]

    REQUIRED_DATA = [
        "POS customer count by month",
        "Social media analytics (reach, engagement rate)",
        "Review platform scores and response rate",
        "Delivery platform order count and revenue",
    ]

    REPEAT_TARGET     = 30.0  # %
    REVIEW_MIN        = 4.0
    DELIVERY_MAX_PCT  = 40.0  # beyond this, platform cost damages margin

    def analyze(self, inputs: dict[str, Any]) -> AreaResult:
        spend: float        = inputs.get("marketing_spend_egp", 0)
        new_c: int          = inputs.get("new_customers", 0)
        total_c: int        = inputs.get("total_customers", 0)
        returning: int      = inputs.get("returning_customers", 0)
        avg_check: float    = inputs.get("avg_check_egp", 0)
        visits: float       = inputs.get("visits_per_year", 4.0)
        score: float        = inputs.get("review_score", 0)
        delivery_pct: float = inputs.get("delivery_pct", 0)
        has_loyalty: bool   = inputs.get("has_loyalty", False)

        cac = customer_acquisition_cost(spend, new_c) if new_c else None
        rr  = repeat_rate(returning, total_c) if total_c else None
        clv = customer_lifetime_value(avg_check, visits, 2.0) if avg_check else None

        flags = []
        if rr and rr.result < self.REPEAT_TARGET:
            flags.append(f"repeat rate {rr.result:.0f}% < target {self.REPEAT_TARGET}% — retention issue")
        if score and score < self.REVIEW_MIN:
            flags.append(f"review score {score:.1f}/5 below minimum {self.REVIEW_MIN}")
        if delivery_pct > self.DELIVERY_MAX_PCT:
            flags.append(f"delivery {delivery_pct:.0f}% of revenue — platform fees eroding margin")
        if not has_loyalty and total_c > 50:
            flags.append("no loyalty program — missing retention tool")

        if not flags:
            decision = (
                f"Marketing metrics look solid. "
                + (f"Repeat rate {rr.result:.0f}%. " if rr else "")
                + (f"CLV {clv.result:,.0f} EGP." if clv else "")
            )
        else:
            decision = "Marketing/retention action needed: " + " | ".join(flags)

        return AreaResult(
            area_id=self.area_id,
            area_name=self.area_name,
            decision=decision,
            confidence="medium",
            label_type="calculated",
            formulas_used=[
                *(
                    [{"name": "customer_acquisition_cost", "formula": cac.formula_str,
                      "result": f"{cac.result:.0f} EGP/customer"}] if cac else []
                ),
                *(
                    [{"name": "repeat_rate", "formula": rr.formula_str,
                      "result": f"{rr.result:.0f}%"}] if rr else []
                ),
                *(
                    [{"name": "customer_lifetime_value", "formula": clv.formula_str,
                      "result": f"{clv.result:,.0f} EGP"}] if clv else []
                ),
            ],
            inputs_used={k: inputs.get(k) for k in
                         ["marketing_spend_egp","new_customers","returning_customers",
                          "review_score","delivery_pct","has_loyalty"]},
            output_summary=decision,
            action_steps=[
                "Reply to every review within 24 hours — Google ranks response rate.",
                "Launch a simple stamp-card or WhatsApp loyalty program (low cost in Egypt).",
                f"Cap platform delivery at {self.DELIVERY_MAX_PCT}% of revenue; build direct ordering.",
                "Track CAC monthly; if > 2× avg check, shift budget to retention.",
            ],
            risks=[
                "Paid social in Egypt has declining organic reach — budget escalation trap",
                "Delivery platforms raise commission without notice",
                "Fake reviews: respond professionally; report to platform",
            ],
            what_to_measure=[
                "Repeat rate monthly",
                "Review score weekly",
                "Delivery % of revenue",
                "CAC vs CLV ratio",
            ],
        )
