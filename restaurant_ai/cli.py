#!/usr/bin/env python3
"""
Restaurant Decision Intelligence CLI
Usage:
  python -m restaurant_ai.cli decide
  python -m restaurant_ai.cli area <1-10>
  python -m restaurant_ai.cli stats
  python -m restaurant_ai.cli demo
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

from .engine import DecisionEngine


def _print_result(label: str, data) -> None:
    print(f"\n{'='*60}")
    print(f"  {label}")
    print('='*60)
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, list):
                print(f"\n{k}:")
                for item in v:
                    print(f"  • {item}")
            elif isinstance(v, dict):
                print(f"\n{k}:")
                for sk, sv in v.items():
                    print(f"  {sk}: {sv}")
            else:
                print(f"{k}: {v}")
    else:
        print(data)


def cmd_demo() -> None:
    engine = DecisionEngine()

    # Demo 1: analyze area 1 (concept feasibility)
    r1 = engine.analyze_area(1, {
        "cuisine": "Egyptian street food",
        "target_customer": "office workers, 25–45",
        "venue_type": "dine-in",
        "seats": 40,
        "avg_check_egp": 180,
        "covers_per_day": 90,
        "open_days_per_week": 6,
        "food_cost_target_pct": 30,
        "fixed_costs_egp": 55_000,
        "investment_egp": 450_000,
    })
    _print_result("AREA 1 — Concept & Feasibility Demo", r1)

    # Demo 2: menu pricing area
    r5 = engine.analyze_area(5, {
        "items": [
            {"name": "Kofta plate",    "cost_egp": 45,  "price_egp": 130},
            {"name": "Mixed grill",    "cost_egp": 90,  "price_egp": 240},
            {"name": "Chicken shawarma","cost_egp": 30, "price_egp": 85},
            {"name": "Fattoush salad", "cost_egp": 12,  "price_egp": 55},
            {"name": "Soft drink",     "cost_egp": 10,  "price_egp": 30},
        ],
        "target_food_cost_pct": 30,
        "current_food_cost_pct": 36,
        "last_price_change_mo": 10,
        "inflation_pct": 25,
    })
    _print_result("AREA 5 — Menu & Pricing Demo", r5)

    # Demo 3: staffing area
    r7 = engine.analyze_area(7, {
        "labor_cost_egp": 48_000,
        "revenue_egp":    180_000,
        "food_cost_egp":  58_000,
        "headcount":      12,
        "turnover_pct":   45,
        "overtime_hours": 60,
        "peak_mapped":    False,
    })
    _print_result("AREA 7 — Staffing & Labor Demo", r7)

    # Demo 4: full pipeline
    print("\n\nRunning full 7-stage judgment pipeline…")
    res = engine.decide(
        situation="Food cost has risen from 29% to 37% over the past 2 months due to chicken and oil price shocks",
        target="Bring food cost back to ≤31% within 6 weeks without hurting customer satisfaction",
        category="suppliers_inventory",
        venue_type="dine-in",
        city="Cairo",
        metrics={"food_cost_pct": 37, "prime_cost_pct": 65},
    )
    fd = res.final_decision
    print(f"\n{'='*60}")
    print("  FULL PIPELINE — FINAL DECISION")
    print(f"{'='*60}")
    print(f"Decision:      {fd.get('decision')}")
    print(f"Passed:        {fd.get('passed')} ({fd.get('vote_count')}/{fd.get('vote_threshold')} judges)")
    print(f"Rounds taken:  {fd.get('rounds_taken')}")
    print(f"Profit impact: {fd.get('profit_impact')}")
    print(f"Time:          {fd.get('time_to_impact')}")
    print(f"Confidence:    {fd.get('confidence')}")
    print("\nSteps:")
    for s in fd.get("steps", []):
        print(f"  → {s}")
    print("\nRisks:")
    for r in fd.get("risks", [])[:3]:
        print(f"  ⚠ {r}")
    print(f"\nNote: {fd.get('note')}")
    print(f"\nRun ID: {res.run_id} — log your real outcome with engine.log_outcome({res.run_id}, '...')")


def cmd_stats() -> None:
    engine = DecisionEngine()
    stats = engine.library_stats()
    _print_result("Case Library Stats", stats)


def cmd_area(area_id: int) -> None:
    engine = DecisionEngine()
    q = engine.questionnaire(area_id)
    area_names = {
        1: "Concept & Feasibility", 2: "Location & Lease", 3: "Funding, Legal & Licensing",
        4: "Kitchen Design", 5: "Menu & Pricing", 6: "Suppliers & Inventory",
        7: "Staffing & Labor", 8: "Service & Reservations", 9: "Marketing & Sales",
        10: "Finance & Growth",
    }
    print(f"\nArea {area_id}: {area_names.get(area_id, '')}")
    print("─" * 50)
    answers = {}
    for item in q:
        default = item.get("default", "")
        prompt = f"{item['question']}"
        if default != "":
            prompt += f" [default: {default}]"
        prompt += ": "
        try:
            val = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            val = ""
        if val == "" and default != "":
            val = default
        if val:
            t = item.get("type", "text")
            try:
                if t == "int":
                    val = int(val)
                elif t == "float":
                    val = float(val)
                elif t == "bool":
                    val = val.lower() in ("yes", "true", "1", "y")
                elif t == "json":
                    val = json.loads(val)
            except (ValueError, json.JSONDecodeError):
                pass
            answers[item["key"]] = val

    result = engine.analyze_area(area_id, answers)
    _print_result(f"Area {area_id} Result", result)


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] == "demo":
        cmd_demo()
    elif args[0] == "stats":
        cmd_stats()
    elif args[0] == "area" and len(args) > 1:
        cmd_area(int(args[1]))
    else:
        print("Usage: python -m restaurant_ai.cli [demo|stats|area <1-10>]")


if __name__ == "__main__":
    main()
