"""
Restaurant formulas — every calculation in one place.
Every function returns a dict with: result, formula_str, inputs_used.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class FormulaResult:
    result: float
    formula_str: str
    inputs_used: dict
    unit: str = ""
    label_type: str = "calculated"  # sourced | calculated | assumed


# ─── COST METRICS ────────────────────────────────────────────────────────────

def food_cost_pct(food_cost: float, revenue: float) -> FormulaResult:
    r = (food_cost / revenue) * 100 if revenue else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="food_cost / revenue × 100",
        inputs_used={"food_cost": food_cost, "revenue": revenue},
        unit="%",
    )


def beverage_cost_pct(bev_cost: float, bev_revenue: float) -> FormulaResult:
    r = (bev_cost / bev_revenue) * 100 if bev_revenue else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="bev_cost / bev_revenue × 100",
        inputs_used={"bev_cost": bev_cost, "bev_revenue": bev_revenue},
        unit="%",
    )


def prime_cost(food_cost: float, labor_cost: float) -> FormulaResult:
    r = food_cost + labor_cost
    return FormulaResult(
        result=round(r, 2),
        formula_str="food_cost + labor_cost",
        inputs_used={"food_cost": food_cost, "labor_cost": labor_cost},
        unit="EGP",
    )


def prime_cost_pct(food_cost: float, labor_cost: float, revenue: float) -> FormulaResult:
    pc = food_cost + labor_cost
    r = (pc / revenue) * 100 if revenue else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="(food_cost + labor_cost) / revenue × 100",
        inputs_used={"food_cost": food_cost, "labor_cost": labor_cost, "revenue": revenue},
        unit="%",
    )


def labor_cost_pct(labor_cost: float, revenue: float) -> FormulaResult:
    r = (labor_cost / revenue) * 100 if revenue else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="labor_cost / revenue × 100",
        inputs_used={"labor_cost": labor_cost, "revenue": revenue},
        unit="%",
    )


def gross_margin(revenue: float, cogs: float) -> FormulaResult:
    r = ((revenue - cogs) / revenue) * 100 if revenue else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="(revenue - COGS) / revenue × 100",
        inputs_used={"revenue": revenue, "cogs": cogs},
        unit="%",
    )


def net_profit(revenue: float, total_costs: float) -> FormulaResult:
    r = revenue - total_costs
    return FormulaResult(
        result=round(r, 2),
        formula_str="revenue - total_costs",
        inputs_used={"revenue": revenue, "total_costs": total_costs},
        unit="EGP",
    )


def net_profit_pct(revenue: float, total_costs: float) -> FormulaResult:
    p = revenue - total_costs
    r = (p / revenue) * 100 if revenue else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="(revenue - total_costs) / revenue × 100",
        inputs_used={"revenue": revenue, "total_costs": total_costs},
        unit="%",
    )


# ─── BREAK-EVEN ──────────────────────────────────────────────────────────────

def break_even_covers(
    fixed_costs: float,
    avg_check: float,
    variable_cost_pct: float,
) -> FormulaResult:
    contribution = avg_check * (1 - variable_cost_pct / 100)
    r = fixed_costs / contribution if contribution else 0
    return FormulaResult(
        result=round(r, 1),
        formula_str="fixed_costs / (avg_check × (1 - variable_cost_pct/100))",
        inputs_used={
            "fixed_costs": fixed_costs,
            "avg_check": avg_check,
            "variable_cost_pct": variable_cost_pct,
        },
        unit="covers/month",
    )


def break_even_revenue(fixed_costs: float, gross_margin_pct: float) -> FormulaResult:
    r = fixed_costs / (gross_margin_pct / 100) if gross_margin_pct else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="fixed_costs / (gross_margin_pct / 100)",
        inputs_used={"fixed_costs": fixed_costs, "gross_margin_pct": gross_margin_pct},
        unit="EGP/month",
    )


def payback_period_months(
    investment: float, monthly_net_profit: float
) -> FormulaResult:
    r = investment / monthly_net_profit if monthly_net_profit else float("inf")
    return FormulaResult(
        result=round(r, 1),
        formula_str="investment / monthly_net_profit",
        inputs_used={"investment": investment, "monthly_net_profit": monthly_net_profit},
        unit="months",
    )


# ─── REVENUE EFFICIENCY ───────────────────────────────────────────────────────

def rev_pash(
    revenue: float,
    available_seats: int,
    operating_hours: float,
) -> FormulaResult:
    """Revenue Per Available Seat Hour."""
    denom = available_seats * operating_hours
    r = revenue / denom if denom else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="revenue / (seats × operating_hours)",
        inputs_used={
            "revenue": revenue,
            "available_seats": available_seats,
            "operating_hours": operating_hours,
        },
        unit="EGP/seat·hour",
    )


def table_turnover(total_covers: int, tables: int, shifts: int = 1) -> FormulaResult:
    r = total_covers / (tables * shifts) if (tables * shifts) else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="total_covers / (tables × shifts)",
        inputs_used={"total_covers": total_covers, "tables": tables, "shifts": shifts},
        unit="turns/table/shift",
    )


def seat_utilization(covers: int, seats: int, hours: float, avg_dwell_hr: float = 1.0) -> FormulaResult:
    capacity = (seats * hours) / avg_dwell_hr if avg_dwell_hr else 0
    r = (covers / capacity) * 100 if capacity else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="covers / (seats × hours / avg_dwell) × 100",
        inputs_used={"covers": covers, "seats": seats, "hours": hours, "avg_dwell_hr": avg_dwell_hr},
        unit="%",
    )


# ─── MENU ENGINEERING ────────────────────────────────────────────────────────

def contribution_margin(sale_price: float, food_cost: float) -> FormulaResult:
    r = sale_price - food_cost
    return FormulaResult(
        result=round(r, 2),
        formula_str="sale_price - food_cost",
        inputs_used={"sale_price": sale_price, "food_cost": food_cost},
        unit="EGP",
    )


def menu_item_food_cost_pct(ingredient_cost: float, sale_price: float) -> FormulaResult:
    r = (ingredient_cost / sale_price) * 100 if sale_price else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="ingredient_cost / sale_price × 100",
        inputs_used={"ingredient_cost": ingredient_cost, "sale_price": sale_price},
        unit="%",
    )


def menu_engineering_category(popularity_pct: float, cm: float, avg_cm: float) -> str:
    """
    Star:   high popularity, high CM
    Plow:   high popularity, low CM
    Puzzle: low popularity, high CM
    Dog:    low popularity, low CM
    """
    high_pop = popularity_pct >= 70
    high_cm = cm >= avg_cm
    if high_pop and high_cm:
        return "Star"
    if high_pop and not high_cm:
        return "Plow Horse"
    if not high_pop and high_cm:
        return "Puzzle"
    return "Dog"


# ─── CUSTOMER METRICS ────────────────────────────────────────────────────────

def customer_acquisition_cost(marketing_spend: float, new_customers: int) -> FormulaResult:
    r = marketing_spend / new_customers if new_customers else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="marketing_spend / new_customers",
        inputs_used={"marketing_spend": marketing_spend, "new_customers": new_customers},
        unit="EGP/customer",
    )


def customer_lifetime_value(avg_check: float, visits_per_year: float, avg_years: float) -> FormulaResult:
    r = avg_check * visits_per_year * avg_years
    return FormulaResult(
        result=round(r, 2),
        formula_str="avg_check × visits_per_year × avg_years",
        inputs_used={"avg_check": avg_check, "visits_per_year": visits_per_year, "avg_years": avg_years},
        unit="EGP",
    )


def repeat_rate(returning_customers: int, total_customers: int) -> FormulaResult:
    r = (returning_customers / total_customers) * 100 if total_customers else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="returning_customers / total_customers × 100",
        inputs_used={"returning_customers": returning_customers, "total_customers": total_customers},
        unit="%",
    )


# ─── INVENTORY & WASTE ───────────────────────────────────────────────────────

def waste_pct(waste_cost: float, food_cost: float) -> FormulaResult:
    r = (waste_cost / food_cost) * 100 if food_cost else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="waste_cost / food_cost × 100",
        inputs_used={"waste_cost": waste_cost, "food_cost": food_cost},
        unit="%",
    )


def par_level(daily_usage: float, lead_time_days: int, safety_stock_days: int = 2) -> FormulaResult:
    r = daily_usage * (lead_time_days + safety_stock_days)
    return FormulaResult(
        result=round(r, 2),
        formula_str="daily_usage × (lead_time_days + safety_stock_days)",
        inputs_used={
            "daily_usage": daily_usage,
            "lead_time_days": lead_time_days,
            "safety_stock_days": safety_stock_days,
        },
        unit="units",
    )


# ─── RENT RATIO ──────────────────────────────────────────────────────────────

def rent_ratio(monthly_rent: float, monthly_revenue: float) -> FormulaResult:
    r = (monthly_rent / monthly_revenue) * 100 if monthly_revenue else 0
    return FormulaResult(
        result=round(r, 2),
        formula_str="monthly_rent / monthly_revenue × 100",
        inputs_used={"monthly_rent": monthly_rent, "monthly_revenue": monthly_revenue},
        unit="%",
    )


# ─── NO-SHOW IMPACT ──────────────────────────────────────────────────────────

def no_show_revenue_loss(no_shows: int, avg_check: float, avg_covers_per_reservation: float = 2.5) -> FormulaResult:
    r = no_shows * avg_covers_per_reservation * avg_check
    return FormulaResult(
        result=round(r, 2),
        formula_str="no_shows × avg_covers_per_reservation × avg_check",
        inputs_used={
            "no_shows": no_shows,
            "avg_check": avg_check,
            "avg_covers_per_reservation": avg_covers_per_reservation,
        },
        unit="EGP",
    )


# ─── CONVENIENCE ─────────────────────────────────────────────────────────────

EGYPT_BENCHMARKS = {
    "food_cost_pct":    {"low": 25, "target": 30, "high": 35},
    "beverage_cost_pct":{"low": 18, "target": 22, "high": 28},
    "prime_cost_pct":   {"low": 55, "target": 60, "high": 68},
    "labor_cost_pct":   {"low": 20, "target": 25, "high": 30},
    "rent_ratio":       {"low": 8,  "target": 10, "high": 15},
    "net_profit_pct":   {"low": 5,  "target": 10, "high": 20},
    "table_turnover":   {"low": 1.5,"target": 2.0,"high": 3.0},
    "waste_pct":        {"low": 2,  "target": 4,  "high": 8},
}


def benchmark_check(metric: str, value: float) -> dict:
    if metric not in EGYPT_BENCHMARKS:
        return {"metric": metric, "value": value, "status": "no_benchmark"}
    bm = EGYPT_BENCHMARKS[metric]
    if value <= bm["low"]:
        status = "excellent"
    elif value <= bm["target"]:
        status = "good"
    elif value <= bm["high"]:
        status = "warning"
    else:
        status = "critical"
    return {"metric": metric, "value": value, "benchmark": bm, "status": status}
