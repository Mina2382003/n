"""Area 2: Location and Lease — site choice, rent vs revenue, foot traffic, competitors."""
from __future__ import annotations
from typing import Any
from ._base import BaseDecisionArea, AreaResult
from ..formulas import rent_ratio


class LocationLease(BaseDecisionArea):
    area_id = 2
    area_name = "Location and Lease"
    category = "location_lease"

    QUESTIONNAIRE = [
        {"question": "Monthly rent (EGP)?",                             "key": "monthly_rent_egp",  "type": "float", "required": True},
        {"question": "Expected monthly revenue (EGP)?",                 "key": "monthly_revenue_egp","type": "float", "required": True},
        {"question": "Lease term (years)?",                             "key": "lease_years",        "type": "float", "required": True},
        {"question": "Security deposit (months)?",                      "key": "deposit_months",     "type": "int",   "default": 3},
        {"question": "Foot traffic estimate (people/day past door)?",   "key": "foot_traffic_day",   "type": "int"},
        {"question": "Number of direct competitors within 500m?",       "key": "competitors_nearby", "type": "int"},
        {"question": "Renovation required (EGP)?",                      "key": "renovation_egp",     "type": "float", "default": 0},
        {"question": "Annual rent escalation % agreed?",                "key": "rent_escalation_pct","type": "float", "default": 10.0},
        {"question": "Delivery-only or walk-in?",                       "key": "delivery_only",      "type": "bool",  "default": False},
    ]

    REQUIRED_DATA = [
        "Competitor density map within 500m",
        "Area demographics (income level, age bracket)",
        "Local council or landlord rent history",
        "Foot traffic count (manual or Google Maps popular times)",
    ]

    # Egypt benchmarks
    RENT_RATIO_TARGET = 10.0   # % of revenue
    RENT_RATIO_MAX    = 15.0

    def analyze(self, inputs: dict[str, Any]) -> AreaResult:
        rent: float    = inputs.get("monthly_rent_egp", 0)
        revenue: float = inputs.get("monthly_revenue_egp", 0)
        lease: float   = inputs.get("lease_years", 0)
        deposit: int   = inputs.get("deposit_months", 3)
        traffic: int   = inputs.get("foot_traffic_day", 0)
        competitors: int = inputs.get("competitors_nearby", 0)
        renovation: float = inputs.get("renovation_egp", 0)
        escalation: float = inputs.get("rent_escalation_pct", 10.0)
        delivery_only: bool = inputs.get("delivery_only", False)

        rr = rent_ratio(rent, revenue)
        total_upfront = deposit * rent + renovation
        rent_at_end = rent * ((1 + escalation / 100) ** lease)

        flags = []
        if rr.result > self.RENT_RATIO_MAX:
            flags.append(f"rent ratio {rr.result:.1f}% exceeds max {self.RENT_RATIO_MAX}% — HIGH RISK")
        elif rr.result > self.RENT_RATIO_TARGET:
            flags.append(f"rent ratio {rr.result:.1f}% above target {self.RENT_RATIO_TARGET}% — monitor closely")
        if competitors >= 3 and not delivery_only:
            flags.append(f"{competitors} competitors within 500m — differentiation critical")
        if traffic > 0 and traffic < 500 and not delivery_only:
            flags.append(f"foot traffic {traffic}/day is low for walk-in model")
        if escalation > 15:
            flags.append(f"rent escalation {escalation}% per year is aggressive")

        if not flags:
            decision = f"Location viable. Rent ratio {rr.result:.1f}% is within target. Upfront cost {total_upfront:,.0f} EGP."
        else:
            decision = "Location has risk flags: " + " | ".join(flags)

        confidence = "medium" if not flags else "low" if len(flags) >= 2 else "medium"

        return AreaResult(
            area_id=self.area_id,
            area_name=self.area_name,
            decision=decision,
            confidence=confidence,
            label_type="calculated",
            formulas_used=[
                {"name": "rent_ratio", "formula": rr.formula_str, "result": f"{rr.result:.1f}%"},
            ],
            inputs_used={k: inputs.get(k) for k in
                         ["monthly_rent_egp","monthly_revenue_egp","lease_years","foot_traffic_day","competitors_nearby"]},
            output_summary=decision,
            action_steps=[
                f"Negotiate rent to keep ratio ≤ {self.RENT_RATIO_TARGET}% of projected revenue.",
                "Cap annual escalation at 10% or link to Egypt CPI.",
                "Count foot traffic manually for 3 days before signing.",
                "Review all lease exit clauses with an Egyptian commercial lawyer.",
            ],
            risks=[
                "EGP devaluation raises real rent burden",
                "Competitor opens next door after signing",
                "Renovation cost overruns (Egypt avg +20–30% over estimate)",
            ],
            what_to_measure=[
                "Monthly rent ratio vs actual revenue",
                "Weekly covers as % of foot traffic",
                "Competitor pricing changes quarterly",
            ],
        )
