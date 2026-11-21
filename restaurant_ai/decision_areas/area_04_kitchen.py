"""Area 4: Kitchen Design, Flooring, and Equipment — layout, materials, equipment list and cost."""
from __future__ import annotations
from typing import Any
from ._base import BaseDecisionArea, AreaResult


EQUIPMENT_LIST = [
    # (name, min_egp, max_egp, priority)
    ("6-burner range",          25_000, 60_000, "essential"),
    ("Commercial convection oven",15_000, 45_000, "essential"),
    ("Refrigerator (commercial)",18_000, 50_000, "essential"),
    ("Cold prep table",          12_000, 30_000, "essential"),
    ("Commercial dishwasher",    20_000, 60_000, "essential"),
    ("Exhaust hood + ventilation",15_000, 40_000, "essential"),
    ("Salamander / broiler",      8_000, 20_000, "recommended"),
    ("Blast chiller",            25_000, 70_000, "optional"),
    ("Fryer (commercial)",        6_000, 18_000, "conditional"),
    ("Mixer (commercial)",        8_000, 25_000, "conditional"),
    ("POS terminal",              3_000,  8_000, "essential"),
    ("Smallwares + utensils",     5_000, 15_000, "essential"),
]

FLOORING_OPTIONS = [
    {"type": "Anti-slip epoxy",        "cost_per_sqm_egp": 350,  "pros": "durable, easy to clean",  "cons": "slippery when wet if low-grade"},
    {"type": "Ceramic tiles",          "cost_per_sqm_egp": 200,  "pros": "affordable",              "cons": "grout lines hard to clean"},
    {"type": "Commercial vinyl sheet", "cost_per_sqm_egp": 180,  "pros": "seamless, hygienic",      "cons": "can crack under heavy equipment"},
    {"type": "Quarry tile",            "cost_per_sqm_egp": 280,  "pros": "food-safe, slip-resistant","cons": "heavy, harder to cut"},
]


class KitchenDesign(BaseDecisionArea):
    area_id = 4
    area_name = "Kitchen Design, Flooring, and Equipment"
    category = "kitchen_design"

    QUESTIONNAIRE = [
        {"question": "Kitchen area (sqm)?",                             "key": "kitchen_sqm",         "type": "float", "required": True},
        {"question": "Cuisine type (affects equipment list)?",          "key": "cuisine",             "type": "text",  "required": True},
        {"question": "Number of covers per peak shift?",                "key": "peak_covers",         "type": "int"},
        {"question": "Equipment budget (EGP)?",                         "key": "equipment_budget_egp","type": "float", "required": True},
        {"question": "New or second-hand equipment?",                   "key": "used_equipment",      "type": "bool",  "default": False},
        {"question": "Flooring budget (EGP/sqm)?",                      "key": "flooring_budget_sqm", "type": "float", "default": 250},
        {"question": "Kitchen layout preference?",                      "key": "layout",              "type": "choice",
         "options": ["assembly_line","island","galley","open_kitchen","zone"], "default": "zone"},
    ]

    REQUIRED_DATA = [
        "Local equipment suppliers (Cairo / Alexandria)",
        "Municipality kitchen dimensions and ventilation requirements",
        "Fire safety minimum aisle widths",
    ]

    def analyze(self, inputs: dict[str, Any]) -> AreaResult:
        sqm: float              = inputs.get("kitchen_sqm", 0)
        budget: float           = inputs.get("equipment_budget_egp", 0)
        used: bool              = inputs.get("used_equipment", False)
        flooring_sqm: float     = inputs.get("flooring_budget_sqm", 250)
        peak_covers: int        = inputs.get("peak_covers", 60)

        essential = [e for e in EQUIPMENT_LIST if e[3] == "essential"]
        est_low  = sum(e[1] for e in essential) * (0.6 if used else 1.0)
        est_high = sum(e[2] for e in essential) * (0.7 if used else 1.0)
        flooring_total = sqm * flooring_sqm

        sqm_per_cover = sqm / peak_covers if peak_covers else 0
        sqm_flag = sqm_per_cover < 0.5

        flags = []
        if budget < est_low:
            flags.append(f"equipment budget {budget:,.0f} EGP may be short (essential floor: ~{est_low:,.0f})")
        if sqm_flag:
            flags.append(f"kitchen sqm/cover = {sqm_per_cover:.2f} — below 0.5 sqm/cover guideline")

        decision = (
            f"Essential equipment range: {est_low:,.0f}–{est_high:,.0f} EGP ({'used' if used else 'new'}). "
            f"Flooring ~{flooring_total:,.0f} EGP."
        )
        if flags:
            decision += " Flags: " + " | ".join(flags)

        return AreaResult(
            area_id=self.area_id,
            area_name=self.area_name,
            decision=decision,
            confidence="medium",
            label_type="assumed",
            formulas_used=[
                {"name": "essential_equipment_low",  "formula": "sum(essential_items_min) × used_factor", "result": f"{est_low:,.0f} EGP"},
                {"name": "essential_equipment_high", "formula": "sum(essential_items_max) × used_factor", "result": f"{est_high:,.0f} EGP"},
                {"name": "sqm_per_cover",            "formula": "kitchen_sqm / peak_covers",             "result": f"{sqm_per_cover:.2f} sqm"},
            ],
            inputs_used={k: inputs.get(k) for k in ["kitchen_sqm","equipment_budget_egp","used_equipment","peak_covers"]},
            output_summary=decision,
            action_steps=[
                "Get 3 quotes from local suppliers (Cairo equipment market or online).",
                "Prioritize essential items; defer blast chiller if over budget.",
                "Use anti-slip epoxy or quarry tile for food-safety compliance.",
                "Submit kitchen layout to municipality for pre-approval before renovation.",
            ],
            risks=[
                "Second-hand equipment: 30–40% higher maintenance cost in year 1",
                "Ventilation underspec: failed fire safety audit means lost operating days",
                "Layout errors are expensive to redo — plan with a kitchen engineer",
            ],
            what_to_measure=[
                "Kitchen ticket time (target <8 min)",
                "Equipment downtime days per month",
                "Waste from layout inefficiency (steps per dish)",
            ],
        )

    def equipment_list(self, budget: float, used: bool = False) -> list[dict]:
        factor = 0.65 if used else 1.0
        result = []
        for name, mn, mx, priority in EQUIPMENT_LIST:
            result.append({
                "name": name,
                "est_cost_egp_low":  int(mn * factor),
                "est_cost_egp_high": int(mx * factor),
                "priority": priority,
            })
        return result
