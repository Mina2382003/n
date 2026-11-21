"""Area 6: Suppliers and Inventory — purchasing, par levels, waste, price shocks."""
from __future__ import annotations
from typing import Any
from ._base import BaseDecisionArea, AreaResult
from ..formulas import par_level, waste_pct, food_cost_pct


class SuppliersInventory(BaseDecisionArea):
    area_id = 6
    area_name = "Suppliers and Inventory"
    category = "suppliers_inventory"

    QUESTIONNAIRE = [
        {"question": "Number of active suppliers?",                     "key": "supplier_count",     "type": "int"},
        {"question": "Top supplier spend % of total (1 supplier)?",     "key": "top_supplier_pct",   "type": "float"},
        {"question": "Current waste cost (EGP/month)?",                 "key": "waste_cost_egp",     "type": "float"},
        {"question": "Total food cost (EGP/month)?",                    "key": "food_cost_egp",      "type": "float"},
        {"question": "Total food revenue (EGP/month)?",                 "key": "food_revenue_egp",   "type": "float"},
        {"question": "Avg supplier lead time (days)?",                  "key": "lead_time_days",     "type": "int",   "default": 2},
        {"question": "Safety stock days on hand?",                      "key": "safety_stock_days",  "type": "int",   "default": 2},
        {"question": "Top item daily usage (units)?",                   "key": "top_item_daily",     "type": "float"},
        {"question": "Any ingredient up >20% in price last 3 months?",  "key": "price_shock",        "type": "bool",  "default": False},
        {"question": "Do you do weekly stock counts?",                  "key": "weekly_counts",      "type": "bool",  "default": False},
    ]

    REQUIRED_DATA = [
        "Current supplier price list (last 3 months)",
        "Inventory count sheets",
        "Egypt commodity price index (cooking oil, flour, meat, chicken)",
        "Delivery frequency per supplier",
    ]

    WASTE_TARGET_PCT = 4.0
    TOP_SUPPLIER_MAX = 50.0   # single-supplier concentration risk

    def analyze(self, inputs: dict[str, Any]) -> AreaResult:
        waste: float        = inputs.get("waste_cost_egp", 0)
        fc: float           = inputs.get("food_cost_egp", 0)
        revenue: float      = inputs.get("food_revenue_egp", 0)
        lead: int           = inputs.get("lead_time_days", 2)
        safety: int         = inputs.get("safety_stock_days", 2)
        daily_top: float    = inputs.get("top_item_daily", 10.0)
        top_sup_pct: float  = inputs.get("top_supplier_pct", 0)
        price_shock: bool   = inputs.get("price_shock", False)
        weekly: bool        = inputs.get("weekly_counts", False)
        n_suppliers: int    = inputs.get("supplier_count", 1)

        waste_r  = waste_pct(waste, fc)
        par      = par_level(daily_top, lead, safety)
        fc_r     = food_cost_pct(fc, revenue) if revenue else None

        flags = []
        if waste_r.result > self.WASTE_TARGET_PCT:
            flags.append(f"waste {waste_r.result:.1f}% > target {self.WASTE_TARGET_PCT}%")
        if top_sup_pct > self.TOP_SUPPLIER_MAX:
            flags.append(f"single supplier = {top_sup_pct:.0f}% of spend — concentration risk")
        if price_shock:
            flags.append("ingredient price shock detected — renegotiate or find alternative")
        if not weekly:
            flags.append("no weekly stock counts — blind to shrinkage/theft")

        if not flags:
            decision = f"Inventory appears controlled. Waste {waste_r.result:.1f}%. PAR level for top item: {par.result:.0f} units."
        else:
            decision = "Supplier/inventory action needed: " + " | ".join(flags)

        return AreaResult(
            area_id=self.area_id,
            area_name=self.area_name,
            decision=decision,
            confidence="medium",
            label_type="calculated",
            formulas_used=[
                {"name": "waste_pct", "formula": waste_r.formula_str, "result": f"{waste_r.result:.1f}%"},
                {"name": "par_level", "formula": par.formula_str,     "result": f"{par.result:.0f} units"},
            ],
            inputs_used={k: inputs.get(k) for k in
                         ["waste_cost_egp","food_cost_egp","supplier_count","top_supplier_pct","lead_time_days"]},
            output_summary=decision,
            action_steps=[
                f"Set PAR level for top item at {par.result:.0f} units (lead {lead}d + safety {safety}d).",
                "Introduce weekly stock counts — count after close, every Sunday.",
                f"Diversify: no single supplier > {self.TOP_SUPPLIER_MAX}% of spend.",
                "Hedge price shocks: lock 60-day prices for top-5 ingredients.",
            ],
            risks=[
                "Egypt supply chain: local supplier quality inconsistency",
                "EGP devaluation raises import ingredient costs fast",
                "Overstocking = cash tied up + spoilage risk",
            ],
            what_to_measure=[
                "Waste % weekly",
                "Food cost % monthly",
                "Stock variance (count vs POS usage)",
                "Supplier delivery-on-time %",
            ],
        )
