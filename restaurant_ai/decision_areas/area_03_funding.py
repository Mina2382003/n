"""Area 3: Funding, Legal, and Licensing (Egypt) — startup budget, options, permits, taxes."""
from __future__ import annotations
from typing import Any
from ._base import BaseDecisionArea, AreaResult


EGYPT_LICENSES = [
    {"name": "Commercial register (سجل تجاري)",          "cost_egp": "5,000–15,000",   "time": "2–4 weeks"},
    {"name": "Food safety permit (رخصة تشغيل غذاء)",     "cost_egp": "2,000–8,000",    "time": "4–8 weeks"},
    {"name": "Municipality trade license",                  "cost_egp": "3,000–10,000",   "time": "2–6 weeks"},
    {"name": "Fire safety certificate",                     "cost_egp": "1,000–5,000",    "time": "2–4 weeks"},
    {"name": "VAT registration (if revenue > 500K EGP/yr)","cost_egp": "0",             "time": "1–2 weeks"},
    {"name": "Labor office registration",                   "cost_egp": "500–2,000",      "time": "1–3 weeks"},
    {"name": "Alcohol license (if applicable)",             "cost_egp": "50,000–200,000","time": "3–9 months"},
]

EGYPT_FUNDING_OPTIONS = [
    {"type": "Owner equity",           "rate": "0%",         "note": "Preferred — no debt"},
    {"type": "Silent partner (شريك)", "rate": "negotiated", "note": "Common in Egypt; agree profit split in writing"},
    {"type": "Bank loan (CIB, QNB…)", "rate": "20–28% EGP", "note": "High rate in EGP; use only for equipment"},
    {"type": "Micro-finance (Tanmeyah, etc.)", "rate": "12–20%", "note": "For < 500K EGP"},
    {"type": "Family/friends loan",    "rate": "varies",     "note": "Common; document with signed agreement"},
    {"type": "Equity crowdfunding",    "rate": "equity",     "note": "Emerging in Egypt — check EFSA rules"},
]


class FundingLegal(BaseDecisionArea):
    area_id = 3
    area_name = "Funding, Legal, and Licensing (Egypt)"
    category = "funding_legal"

    QUESTIONNAIRE = [
        {"question": "Total startup investment needed (EGP)?",          "key": "total_investment_egp", "type": "float", "required": True},
        {"question": "Owner equity available (EGP)?",                   "key": "owner_equity_egp",     "type": "float", "required": True},
        {"question": "Funding gap (auto-calculated if 0)?",             "key": "funding_gap_egp",      "type": "float", "default": 0},
        {"question": "Will you serve alcohol?",                         "key": "serves_alcohol",       "type": "bool",  "default": False},
        {"question": "Number of employees at opening?",                 "key": "employee_count",       "type": "int"},
        {"question": "Expected annual revenue (EGP)?",                  "key": "annual_revenue_egp",   "type": "float"},
        {"question": "Target net profit (EGP/month)?",                  "key": "target_profit_egp",    "type": "float"},
    ]

    REQUIRED_DATA = [
        "Current CBE base rate (affects loan cost)",
        "Egypt income tax bracket (22.5% corporate)",
        "Local municipality licensing requirements",
        "EFSA crowdfunding eligibility rules",
    ]

    EGYPT_VAT_RATE = 14.0        # %
    EGYPT_CORP_TAX = 22.5        # %
    MIN_VAT_THRESHOLD = 500_000  # EGP/year

    def analyze(self, inputs: dict[str, Any]) -> AreaResult:
        total: float    = inputs.get("total_investment_egp", 0)
        equity: float   = inputs.get("owner_equity_egp", 0)
        gap: float      = inputs.get("funding_gap_egp", 0) or max(0, total - equity)
        alcohol: bool   = inputs.get("serves_alcohol", False)
        employees: int  = inputs.get("employee_count", 0)
        annual_rev: float = inputs.get("annual_revenue_egp", 0)

        equity_pct = (equity / total * 100) if total else 0
        needs_vat = annual_rev >= self.MIN_VAT_THRESHOLD
        est_tax = annual_rev * 0.1 * (self.EGYPT_CORP_TAX / 100)  # rough: 10% profit margin

        # Licensing list
        licenses = [l for l in EGYPT_LICENSES if not (l["name"] == "Alcohol license (if applicable)" and not alcohol)]
        total_license_low  = 11_500 + (50_000 if alcohol else 0)
        total_license_high = 40_000 + (200_000 if alcohol else 0)

        flags = []
        if equity_pct < 50:
            flags.append(f"equity only {equity_pct:.0f}% of investment — high debt risk in EGP environment")
        if gap > 0:
            flags.append(f"funding gap {gap:,.0f} EGP — needs external source")
        if alcohol:
            flags.append("alcohol license needed — 3–9 months lead time, up to 200K EGP cost")

        if not flags:
            decision = f"Funding structure looks solid. Equity {equity_pct:.0f}%. Licensing budget: {total_license_low:,}–{total_license_high:,} EGP."
        else:
            decision = "Funding/legal attention needed: " + " | ".join(flags)

        return AreaResult(
            area_id=self.area_id,
            area_name=self.area_name,
            decision=decision,
            confidence="medium",
            label_type="sourced",
            formulas_used=[
                {"name": "equity_pct", "formula": "owner_equity / total_investment × 100", "result": f"{equity_pct:.1f}%"},
                {"name": "est_tax",    "formula": "annual_revenue × assumed_profit_pct × corp_tax_rate",
                 "result": f"{est_tax:,.0f} EGP/year (assumed — verify with accountant)"},
            ],
            inputs_used={k: inputs.get(k) for k in
                         ["total_investment_egp","owner_equity_egp","serves_alcohol","employee_count","annual_revenue_egp"]},
            output_summary=decision,
            action_steps=[
                "Start commercial register and food safety permit first (longest lead time).",
                "Engage a licensed Egyptian accountant for VAT registration before opening.",
                "Sign a formal shareholder agreement if using a silent partner.",
                "Budget 15% contingency on top of license cost estimates.",
            ],
            risks=[
                "EGP interest rates (20–28%) make loans expensive — minimize debt",
                "Licensing delays are common — start 3 months before target open date",
                "Tax audit risk if bookkeeping is informal",
            ],
            what_to_measure=[
                "Days until all licenses secured",
                "Actual license cost vs budget",
                "Monthly VAT liability vs cash position",
            ],
        )

    def licensing_checklist(self, serves_alcohol: bool = False) -> list[dict]:
        return [l for l in EGYPT_LICENSES
                if not (l["name"] == "Alcohol license (if applicable)" and not serves_alcohol)]

    def funding_options(self) -> list[dict]:
        return EGYPT_FUNDING_OPTIONS
