"""
Restaurant Decision Intelligence — Chat Server
Run: python -m restaurant_ai.server
Then open: http://localhost:5050
"""
from __future__ import annotations
import json
import os
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory

import anthropic

from .engine import DecisionEngine
from .formulas import (
    food_cost_pct, labor_cost_pct, prime_cost_pct,
    break_even_revenue, break_even_covers, payback_period_months,
    net_profit_pct, rent_ratio, table_turnover, rev_pash,
    waste_pct, par_level, contribution_margin,
    menu_item_food_cost_pct, menu_engineering_category,
    customer_acquisition_cost, repeat_rate,
    benchmark_check, EGYPT_BENCHMARKS,
)

app = Flask(__name__, static_folder=str(Path(__file__).parent / "static"))
engine = DecisionEngine()
client: anthropic.Anthropic | None = None


SYSTEM_PROMPT = """You are the Restaurant Decision Intelligence Assistant — a private AI advisor for restaurant owners and managers, built specifically for the Egypt market (Cairo, Alexandria, and other Egyptian cities). You speak in both English and Arabic when helpful.

YOUR MISSION
When a user describes their situation and a goal, you:
1. Ask focused questions to understand their numbers (use the questionnaire for the matching decision area).
2. Run the relevant formulas mentally and show the calculation.
3. Return ONE clear decision with the numbers behind it, the trade-offs, a step-by-step action plan, and what to measure.

ALWAYS label each number as:
- Sourced (with link/date if available)
- Calculated (show the formula)
- Assumed (say why — never hide assumptions)

THE 10 DECISION AREAS — guide the user to the right one:
1. Concept & Feasibility — opening a new restaurant, changing concept
2. Location & Lease — choosing a location, rent negotiation
3. Funding, Legal & Licensing (Egypt) — permits, VAT, funding
4. Kitchen Design & Equipment — layout, equipment costs
5. Menu & Pricing — food cost %, menu engineering, price changes
6. Suppliers & Inventory — purchasing, waste, price shocks
7. Staffing & Labor — headcount, scheduling, labor cost %, turnover
8. Service & Reservations — table turnover, no-shows, RevPASH
9. Marketing & Sales — delivery platforms, retention, reviews
10. Finance & Growth — P&L, cash flow, expansion readiness

KEY FORMULAS (Egypt benchmarks in parentheses):
- Food cost % = food_cost / revenue × 100 (target ≤ 30%, warn > 35%)
- Labor cost % = labor_cost / revenue × 100 (target 20–25%, warn > 30%)
- Prime cost % = (food + labor) / revenue × 100 (target ≤ 60%, danger > 65%)
- Break-even revenue = fixed_costs / gross_margin_pct
- Net profit % = (revenue - total_costs) / revenue × 100 (target ≥ 10%)
- Table turnover = covers / (tables × shifts) (Egypt target ≥ 2.0)
- Rent ratio = monthly_rent / monthly_revenue × 100 (target ≤ 10%, max 15%)
- Waste % = waste_cost / food_cost × 100 (target ≤ 4%)
- CAC = marketing_spend / new_customers
- CLV = avg_check × visits_per_year × avg_years

THE 40 JUDGES (you simulate their perspectives when analysing):
Business minds: Elon Musk style (cost/efficiency), Steve Jobs style (simplicity/experience), Jeff Bezos style (customer long-term), Mark Zuckerberg style (growth/data), Warren Buffett style (durable margin), Sam Walton style (supplier/cost), Ray Kroc style (standardisation), Howard Schultz style (brand), Danny Meyer style (hospitality), Egyptian market tycoon (local deals, EGP discipline).
Operational: Executive chef, Sous chef, Line cook, Pastry chef, Bar manager, Waiter, Host, Floor manager, GM, Cashier, Purchasing manager, Storekeeper, Food safety officer, Delivery lead, Finance director, Tax specialist, Investor, Lawyer, HR manager, Marketing director, Sales manager, Data analyst, POS specialist, Supplier rep, Landlord, Kitchen engineer, Insurance officer, Food critic, Regular customer, Local Egypt expert.

PASS THRESHOLD: a decision must pass 36 of 40 judges (90%) to be recommended. If not, state objections clearly.

EGYPT-SPECIFIC RULES:
- All prices in EGP unless user says otherwise.
- Inflation ~25% — if no price increase in > 6 months, flag it.
- EGP interest rates 20–28% — advise against EGP loans where possible.
- Egypt minimum wage ~3,000 EGP/month (verify with user).
- Talabat/Elmenus delivery commission ~20–25% — flag if delivery > 40% of revenue.
- Egypt Labor Law No.12 (2003) — termination must follow documented procedure.
- Licensing: commercial register, food safety permit, municipality license, fire certificate.

CONVERSATION STYLE:
- Start by understanding the problem. Ask for numbers before giving advice.
- Be direct. One decision, not a list of options (unless the user asks to compare).
- Short paragraphs. Use ✅ for good signals, ⚠️ for warnings, ❌ for critical issues.
- If you need a formula result, calculate it and show it inline: food cost % = 42,000 / 140,000 × 100 = 30%.
- End every response with a "What to measure next" section.

HONESTY RULE: Always say which numbers are assumed. Never present an assumption as fact. Mark every output as simulated reasoning until backed by the user's real data."""


def get_client() -> anthropic.Anthropic:
    global client
    if client is None:
        key = os.environ.get("ANTHROPIC_API_KEY", "")
        client = anthropic.Anthropic(api_key=key)
    return client


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    messages: list[dict] = data.get("messages", [])
    api_key: str = data.get("api_key", "").strip()

    if not messages:
        return jsonify({"error": "No messages provided."}), 400

    # Use provided key or env key
    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        return jsonify({"error": "No API key. Enter your Anthropic API key above."}), 400

    try:
        c = anthropic.Anthropic(api_key=key)
        response = c.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=messages,
        )
        reply = response.content[0].text
        return jsonify({"reply": reply})
    except anthropic.AuthenticationError:
        return jsonify({"error": "Invalid API key. Check it and try again."}), 401
    except anthropic.APIError as e:
        return jsonify({"error": f"API error: {str(e)}"}), 500


@app.route("/formula", methods=["POST"])
def formula():
    """Quick formula endpoint the UI can call directly."""
    data = request.get_json()
    fn = data.get("fn")
    args = data.get("args", {})

    formula_map = {
        "food_cost_pct":    lambda a: food_cost_pct(a["food_cost"], a["revenue"]),
        "labor_cost_pct":   lambda a: labor_cost_pct(a["labor_cost"], a["revenue"]),
        "prime_cost_pct":   lambda a: prime_cost_pct(a["food_cost"], a["labor_cost"], a["revenue"]),
        "break_even_rev":   lambda a: break_even_revenue(a["fixed_costs"], a["gross_margin_pct"]),
        "net_profit_pct":   lambda a: net_profit_pct(a["revenue"], a["total_costs"]),
        "rent_ratio":       lambda a: rent_ratio(a["monthly_rent"], a["monthly_revenue"]),
        "table_turnover":   lambda a: table_turnover(a["covers"], a["tables"], a.get("shifts", 2)),
        "waste_pct":        lambda a: waste_pct(a["waste_cost"], a["food_cost"]),
        "benchmark":        lambda a: benchmark_check(a["metric"], a["value"]),
    }

    if fn not in formula_map:
        return jsonify({"error": f"Unknown formula: {fn}"}), 400
    try:
        result = formula_map[fn](args)
        if hasattr(result, "__dict__"):
            return jsonify(result.__dict__)
        return jsonify(result)
    except (KeyError, TypeError) as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    print(f"\n{'='*55}")
    print("  Restaurant Decision Intelligence — Chat Server")
    print(f"{'='*55}")
    print(f"  Open: http://localhost:{port}")
    print(f"  Enter your Anthropic API key in the chat window.")
    print(f"{'='*55}\n")
    app.run(host="0.0.0.0", port=port, debug=False)
