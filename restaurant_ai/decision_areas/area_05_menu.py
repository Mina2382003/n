"""Area 5: Menu and Pricing — menu engineering, dish margins, price changes."""
from __future__ import annotations
from typing import Any
from ._base import BaseDecisionArea, AreaResult
from ..formulas import contribution_margin, menu_item_food_cost_pct, menu_engineering_category


class MenuPricing(BaseDecisionArea):
    area_id = 5
    area_name = "Menu and Pricing"
    category = "menu_pricing"

    QUESTIONNAIRE = [
        {"question": "Number of menu items?",                           "key": "item_count",          "type": "int"},
        {"question": "Paste items as list? (name,cost_egp,price_egp)",  "key": "items",               "type": "json"},
        {"question": "Current avg food cost % (if known)?",             "key": "current_food_cost_pct","type": "float"},
        {"question": "Target food cost %?",                             "key": "target_food_cost_pct","type": "float", "default": 30.0},
        {"question": "Top 3 selling items (names)?",                    "key": "top_sellers",         "type": "text"},
        {"question": "Any items below 20% CM? (EGP)?",                  "key": "low_cm_items",        "type": "text"},
        {"question": "Last price increase? (months ago)",               "key": "last_price_change_mo","type": "int"},
        {"question": "Current Egypt CPI / inflation estimate %?",        "key": "inflation_pct",       "type": "float", "default": 25.0},
    ]

    REQUIRED_DATA = [
        "Recipe cost per dish (ingredients only)",
        "Competitor menu prices for same dishes",
        "Sales mix (covers × item = % of total)",
        "Egypt food CPI for key commodities",
    ]

    def analyze(self, inputs: dict[str, Any]) -> AreaResult:
        items: list[dict] = inputs.get("items") or []
        target_pct: float = inputs.get("target_food_cost_pct", 30.0)
        last_change: int  = inputs.get("last_price_change_mo", 12)
        inflation: float  = inputs.get("inflation_pct", 25.0)
        current_fc: float = inputs.get("current_food_cost_pct", 0.0)

        analysis_rows = []
        avg_cm = 0.0
        if items:
            cms = []
            for it in items:
                cost  = float(it.get("cost_egp", 0))
                price = float(it.get("price_egp", 0))
                if price == 0:
                    continue
                cm    = contribution_margin(price, cost).result
                fc_pct = menu_item_food_cost_pct(cost, price).result
                cms.append(cm)
                analysis_rows.append({
                    "name": it.get("name", "?"),
                    "cost_egp": cost,
                    "price_egp": price,
                    "cm_egp": cm,
                    "food_cost_pct": fc_pct,
                })
            avg_cm = sum(cms) / len(cms) if cms else 0
            # assign ME category — requires popularity data; use placeholder
            for row in analysis_rows:
                row["me_category"] = menu_engineering_category(70, row["cm_egp"], avg_cm)

        flags = []
        if current_fc and current_fc > target_pct:
            flags.append(f"food cost {current_fc:.1f}% > target {target_pct:.1f}%")
        if last_change > 6 and inflation > 15:
            flags.append(f"no price increase in {last_change} months despite {inflation}% inflation")
        dogs = [r for r in analysis_rows if r.get("me_category") == "Dog"]
        if dogs:
            flags.append(f"{len(dogs)} Dog item(s) dragging margin — consider removal or repricing")

        if not flags:
            decision = f"Menu structure looks healthy. Avg CM: {avg_cm:.0f} EGP. Target food cost {target_pct}%."
        else:
            decision = "Menu pricing action needed: " + " | ".join(flags)

        return AreaResult(
            area_id=self.area_id,
            area_name=self.area_name,
            decision=decision,
            confidence="medium",
            label_type="calculated",
            formulas_used=[
                {"name": "contribution_margin",      "formula": "sale_price - ingredient_cost"},
                {"name": "menu_item_food_cost_pct",  "formula": "ingredient_cost / sale_price × 100"},
                {"name": "menu_engineering_matrix",  "formula": "popularity × contribution_margin"},
            ],
            inputs_used={k: inputs.get(k) for k in
                         ["item_count","target_food_cost_pct","current_food_cost_pct","last_price_change_mo"]},
            output_summary=decision,
            action_steps=[
                "Engineer menu: promote Stars, reprice Plow Horses, test Puzzles, remove Dogs.",
                f"Raise prices by at least {inflation * 0.7:.0f}% if last increase > 6 months ago.",
                "Cost every recipe before next print run.",
                "Limit menu to ≤40 items (Egypt casual dining sweet-spot for kitchen speed).",
            ],
            risks=[
                "Price increase may push away price-sensitive customers",
                "Removing items may upset loyal regulars",
                "Egypt ingredient prices volatile — re-cost monthly",
            ],
            what_to_measure=[
                "Food cost % weekly",
                "Avg check per cover vs last month",
                "Sales mix shift after any menu change",
            ],
        )

    def analyze_items(self, items: list[dict]) -> list[dict]:
        cms = [contribution_margin(float(i.get("price_egp", 0)), float(i.get("cost_egp", 0))).result for i in items if i.get("price_egp")]
        avg = sum(cms) / len(cms) if cms else 0
        result = []
        for it, cm in zip(items, cms):
            fc = menu_item_food_cost_pct(float(it.get("cost_egp", 0)), float(it.get("price_egp", 0))).result
            result.append({**it, "cm_egp": cm, "food_cost_pct": fc,
                            "me_category": menu_engineering_category(70, cm, avg)})
        return result
