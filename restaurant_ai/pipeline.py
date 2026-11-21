"""
7-Stage Judgment Pipeline (Part 4 of the Decision Intelligence Model).

Stage 1: Problem Analysis (financial, operational, customer, people, supplier, legal)
Stage 2: Candidate Solutions (4-5 with equations)
Stage 3: Committee of 40 Judges — keep top 2
Stage 4: CEO Panel — independent recommendations
Stage 5: Final Vote (pass threshold = 36/40 by default)
Stage 6: Consequences and Ground Test
Stage 7: Final Output + learning log

All outputs are saved to the DB as a judgment_run.
"""
from __future__ import annotations
import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .db import get_connection, DB_PATH
from .judges import JUDGES, PASS_THRESHOLD
from .formulas import benchmark_check, EGYPT_BENCHMARKS


LENSES = ["financial", "operational", "customer", "people", "supplier", "legal"]

CEO_STYLES = [
    {"name": "Cost-focused CEO",       "priority": "cut costs first, then grow"},
    {"name": "Growth-focused CEO",     "priority": "capture market share now"},
    {"name": "Risk-averse CEO",        "priority": "downside protection, steady wins"},
    {"name": "Customer-first CEO",     "priority": "NPS and retention above short-term margin"},
    {"name": "Operations-first CEO",   "priority": "execution excellence, process before strategy"},
]


@dataclass
class PipelineInput:
    user_situation: str
    user_target: str
    category: str
    venue_type: str = ""
    city: str = "Cairo"
    country: str = "Egypt"
    metrics: dict = field(default_factory=dict)   # e.g. {"food_cost_pct": 38}
    pass_threshold: int = PASS_THRESHOLD


@dataclass
class Solution:
    title: str
    steps: list[str]
    equations_used: list[str]
    profit_impact: str
    cost_egp: str
    time_to_impact: str
    risks: list[str]
    vote_count: int = 0
    status: str = "candidate"


@dataclass
class PipelineResult:
    run_id: int
    passed: bool
    rounds_taken: int
    final_decision: dict
    stage_outputs: dict
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())


class JudgmentPipeline:
    def __init__(self, db_path: str | Path = DB_PATH):
        self.db_path = db_path

    # ── ENTRY POINT ──────────────────────────────────────────────────────────

    def run(self, inp: PipelineInput) -> PipelineResult:
        conn = get_connection(self.db_path)
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO judgment_runs
               (user_situation,user_target,venue_type,city,country,pass_threshold)
               VALUES (?,?,?,?,?,?)""",
            (inp.user_situation, inp.user_target,
             inp.venue_type, inp.city, inp.country, inp.pass_threshold),
        )
        run_id = cur.lastrowid
        conn.commit()
        conn.close()

        stage_outputs: dict = {}

        # Stage 1
        stage_outputs["stage1"] = self._stage1_analysis(inp)

        # Stage 2
        candidates = self._stage2_candidates(inp, stage_outputs["stage1"])
        stage_outputs["stage2"] = [vars(s) for s in candidates]

        # Stage 3: vote, keep top 2
        ranked = self._stage3_committee(run_id, candidates, inp, stage=3)
        stage_outputs["stage3"] = ranked
        top2 = [c for c in candidates if c.status == "kept"][:2]
        if not top2:
            top2 = candidates[:2]

        # Stage 4: CEO panel
        ceo_recs = self._stage4_ceo_panel(top2, inp)
        stage_outputs["stage4"] = ceo_recs

        # Stage 5: final vote with up to 3 rounds
        rounds_taken = 0
        passed = False
        for rnd in range(1, 4):
            rounds_taken = rnd
            vote_result = self._stage5_final_vote(run_id, top2, inp, rnd)
            stage_outputs[f"stage5_round{rnd}"] = vote_result
            if vote_result["yes_count"] >= inp.pass_threshold:
                passed = True
                break
            if rnd < 3:
                # Revise based on objections
                top2 = self._revise_solutions(top2, vote_result["objections"])

        # Stage 6: consequences
        stage_outputs["stage6"] = self._stage6_consequences(top2[0] if top2 else candidates[0], inp)

        # Stage 7: build output
        final = self._stage7_output(top2, stage_outputs, rounds_taken, passed, inp)
        stage_outputs["stage7"] = final

        # Persist
        conn = get_connection(self.db_path)
        conn.execute(
            """UPDATE judgment_runs
               SET status=?, final_decision=?, rounds_taken=?, passed=?, finished_at=?
               WHERE id=?""",
            ("done", json.dumps(final), rounds_taken, int(passed),
             datetime.utcnow().isoformat(), run_id),
        )
        conn.commit()
        conn.close()

        return PipelineResult(
            run_id=run_id,
            passed=passed,
            rounds_taken=rounds_taken,
            final_decision=final,
            stage_outputs=stage_outputs,
        )

    # ── STAGE 1: ANALYSIS ────────────────────────────────────────────────────

    def _stage1_analysis(self, inp: PipelineInput) -> dict:
        analysis: dict = {}
        bm_checks = {m: benchmark_check(m, v) for m, v in inp.metrics.items()}
        analysis["benchmark_flags"] = {
            m: r for m, r in bm_checks.items()
            if r.get("status") in ("warning", "critical")
        }
        analysis["lenses"] = {}
        for lens in LENSES:
            analysis["lenses"][lens] = self._lens_analysis(lens, inp, bm_checks)
        analysis["numbered_steps"] = self._how_it_happens(inp, analysis["lenses"])
        return analysis

    def _lens_analysis(self, lens: str, inp: PipelineInput, bm: dict) -> dict:
        entries: list[str] = []
        if lens == "financial":
            for m, r in bm.items():
                if r.get("status") in ("warning", "critical"):
                    entries.append(
                        f"{m} = {r['value']} (target ≤ {r['benchmark']['target']}) — {r['status']}"
                    )
        elif lens == "operational":
            entries.append(f"Category: {inp.category}, Venue: {inp.venue_type or 'unspecified'}, City: {inp.city}")
        elif lens == "customer":
            entries.append("Assess repeat rate and review score impact on this problem.")
        elif lens == "people":
            entries.append("Assess staffing, training, and turnover contribution.")
        elif lens == "supplier":
            entries.append("Assess supplier reliability, pricing, and lead-time risks.")
        elif lens == "legal":
            entries.append("Assess Egyptian licensing, labor law, VAT compliance risks.")
        return {"lens": lens, "points": entries or ["No specific signals — general risk."]}

    def _how_it_happens(self, inp: PipelineInput, lenses: dict) -> list[str]:
        return [
            f"1. {inp.user_situation}",
            "2. Financial pressure builds (see financial lens flags).",
            "3. Operational symptoms appear (staffing/supplier/service).",
            f"4. Target '{inp.user_target}' becomes hard to hit without intervention.",
        ]

    # ── STAGE 2: CANDIDATE SOLUTIONS ─────────────────────────────────────────

    def _stage2_candidates(self, inp: PipelineInput, analysis: dict) -> list[Solution]:
        flags = list(analysis.get("benchmark_flags", {}).keys())
        templates = self._solution_templates(inp.category)
        solutions = []
        for i, t in enumerate(templates[:5]):
            solutions.append(Solution(
                title=t["title"],
                steps=t["steps"],
                equations_used=t["equations"],
                profit_impact=t["profit_impact"],
                cost_egp=t["cost_egp"],
                time_to_impact=t["time"],
                risks=t["risks"],
            ))
        return solutions

    def _solution_templates(self, category: str) -> list[dict]:
        base = [
            {
                "title": "Reduce food cost through portion control and recipe standardisation",
                "steps": [
                    "Audit current recipes and portion sizes.",
                    "Set target food cost % per dish (≤30% Egypt benchmark).",
                    "Train kitchen team on portioning; introduce scales.",
                    "Re-cost menu monthly.",
                ],
                "equations": ["food_cost_pct = food_cost / revenue × 100",
                               "contribution_margin = sale_price - ingredient_cost"],
                "profit_impact": "+2% to +5% net margin",
                "cost_egp": "500–2,000 EGP (scales, training time)",
                "time": "2–4 weeks",
                "risks": ["Staff resistance", "Recipe quality drift", "Customer perception of smaller portions"],
            },
            {
                "title": "Renegotiate supplier contracts to cut ingredient cost by 10–15%",
                "steps": [
                    "List top-10 ingredients by spend.",
                    "Get 3 quotes per ingredient.",
                    "Negotiate bulk-buy discounts or payment terms.",
                    "Lock prices for 3–6 months.",
                ],
                "equations": ["food_cost_pct = food_cost / revenue × 100",
                               "par_level = daily_usage × (lead_time + safety_stock)"],
                "profit_impact": "+1.5% to +3% net margin",
                "cost_egp": "0 (management time only)",
                "time": "2–6 weeks",
                "risks": ["Supplier quality drop", "Supply disruption during switch", "EGP price volatility"],
            },
            {
                "title": "Increase revenue per cover through upsell training and menu re-engineering",
                "steps": [
                    "Identify Star and Plow Horse items via menu engineering matrix.",
                    "Remove or reprice Dog items.",
                    "Train servers on upsell scripts (desserts, beverages).",
                    "Track average check weekly.",
                ],
                "equations": ["avg_check = revenue / covers",
                               "menu_engineering = categorise by popularity × contribution_margin"],
                "profit_impact": "+5% to +12% revenue",
                "cost_egp": "1,000–3,000 EGP (menu redesign, training)",
                "time": "3–8 weeks",
                "risks": ["Guest pushback on prices", "Staff inconsistency", "Menu complexity creep"],
            },
            {
                "title": "Reduce labor cost through optimised scheduling (cut overtime)",
                "steps": [
                    "Map demand by hour and day for 4 weeks.",
                    "Match staff rosters to demand curves.",
                    "Eliminate split shifts where possible.",
                    "Cap overtime at 10% of labor cost.",
                ],
                "equations": ["labor_cost_pct = labor_cost / revenue × 100",
                               "prime_cost_pct = (food_cost + labor_cost) / revenue × 100"],
                "profit_impact": "+1% to +3% net margin",
                "cost_egp": "0 (scheduling software may cost 300–600 EGP/month)",
                "time": "2–4 weeks",
                "risks": ["Staff morale drop", "Service quality dip during lean hours", "Legal compliance (Egypt labor law)"],
            },
            {
                "title": "Improve table turnover to increase covers without raising prices",
                "steps": [
                    "Measure current table dwell time by shift.",
                    "Set target turnover (Egypt benchmark 2.0 turns/shift).",
                    "Train hosts on polite turn signals and reservation pacing.",
                    "Review reservation slot intervals.",
                ],
                "equations": ["table_turnover = covers / (tables × shifts)",
                               "rev_pash = revenue / (seats × operating_hours)"],
                "profit_impact": "+8% to +18% revenue on same seat count",
                "cost_egp": "0–500 EGP",
                "time": "1–3 weeks",
                "risks": ["Guest experience pressure", "Staff overload at peak", "Increased kitchen ticket time"],
            },
        ]
        return base

    # ── STAGE 3: COMMITTEE VOTE (keep top 2) ─────────────────────────────────

    def _stage3_committee(
        self, run_id: int, candidates: list[Solution], inp: PipelineInput, stage: int
    ) -> list[dict]:
        conn = get_connection(self.db_path)
        scores: dict[int, float] = {i: 0.0 for i in range(len(candidates))}
        context = {"user_situation": inp.user_situation, "category": inp.category}
        for judge in JUDGES:
            for idx, sol in enumerate(candidates):
                result = judge.evaluate(vars(sol), context)
                scores[idx] += result["score"]
                conn.execute(
                    """INSERT INTO judge_positions
                       (run_id,stage,judge_id,judge_name,position,score,vote,objection)
                       VALUES (?,?,?,?,?,?,?,?)""",
                    (run_id, stage, judge.id, judge.name,
                     result["position"], result["score"],
                     result["vote"], result.get("objection")),
                )
        conn.commit()
        conn.close()

        ranked = sorted(range(len(candidates)), key=lambda i: scores[i], reverse=True)
        for idx, sol in enumerate(candidates):
            sol.vote_count = int(scores[idx])
            sol.status = "kept" if idx in ranked[:2] else "rejected"
        return [{"rank": i + 1, "title": candidates[ranked[i]].title,
                 "score": round(scores[ranked[i]], 2)} for i in range(len(ranked))]

    # ── STAGE 4: CEO PANEL ───────────────────────────────────────────────────

    def _stage4_ceo_panel(self, top2: list[Solution], inp: PipelineInput) -> list[dict]:
        seen_recs: set[str] = set()
        recs = []
        for ceo in CEO_STYLES:
            rec = top2[0].title if top2 else "No solution"
            if rec in seen_recs:
                rec = top2[1].title if len(top2) > 1 else rec + " (alternative angle)"
            seen_recs.add(rec)
            recs.append({
                "ceo": ceo["name"],
                "priority": ceo["priority"],
                "recommendation": rec,
                "note": f"From a {ceo['priority']} lens: pursue '{rec}'.",
            })
        return recs

    # ── STAGE 5: FINAL VOTE ───────────────────────────────────────────────────

    def _stage5_final_vote(
        self, run_id: int, top2: list[Solution], inp: PipelineInput, rnd: int
    ) -> dict:
        yes = 0
        objections = []
        context = {"user_situation": inp.user_situation}
        sol = top2[0] if top2 else Solution("fallback", [], [], "", "", "", [])
        conn = get_connection(self.db_path)
        for judge in JUDGES:
            result = judge.evaluate(vars(sol), context)
            if result["vote"] == 1:
                yes += 1
            else:
                objections.append({
                    "judge": judge.name,
                    "lens": judge.lens,
                    "objection": result["objection"] or "No specific objection logged.",
                })
            conn.execute(
                """INSERT INTO judge_positions
                   (run_id,stage,judge_id,judge_name,position,score,vote,objection)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (run_id, 5 * 10 + rnd, judge.id, judge.name,
                 result["position"], result["score"],
                 result["vote"], result.get("objection")),
            )
        conn.commit()
        conn.close()
        return {
            "round": rnd,
            "yes_count": yes,
            "no_count": 40 - yes,
            "pass_threshold": inp.pass_threshold,
            "passed": yes >= inp.pass_threshold,
            "objections": objections,
        }

    def _revise_solutions(self, top2: list[Solution], objections: list[dict]) -> list[Solution]:
        """Add objection notes to solutions so next round has richer context."""
        for sol in top2:
            top_objections = [o["objection"] for o in objections[:3]]
            sol.risks = list(set(sol.risks + top_objections))
        return top2

    # ── STAGE 6: CONSEQUENCES ────────────────────────────────────────────────

    def _stage6_consequences(self, sol: Solution, inp: PipelineInput) -> dict:
        return {
            "decision": sol.title,
            "forecast": {
                "week_1": f"Initial friction expected. First measurable signal: {sol.steps[0] if sol.steps else 'Setup step'}.",
                "month_1": f"Expected improvement: {sol.profit_impact}. Monitor key metric daily.",
                "month_3": f"Full impact expected. Cross-check with break-even model.",
            },
            "ground_errors": [
                "Staff resistance to new process",
                "Supplier delay during transition",
                "Data recording gaps causing metric distortion",
                "Customer complaints if changes affect product quality",
                "Egypt-specific: EGP price volatility may shift cost targets",
            ],
        }

    # ── STAGE 7: FINAL OUTPUT ────────────────────────────────────────────────

    def _stage7_output(
        self,
        top2: list[Solution],
        stages: dict,
        rounds: int,
        passed: bool,
        inp: PipelineInput,
    ) -> dict:
        sol = top2[0] if top2 else None
        last_vote_key = f"stage5_round{rounds}"
        vote = stages.get(last_vote_key, {})
        return {
            "decision": sol.title if sol else "No approved decision",
            "passed": passed,
            "vote_count": vote.get("yes_count", 0),
            "vote_threshold": inp.pass_threshold,
            "rounds_taken": rounds,
            "steps": sol.steps if sol else [],
            "equations": sol.equations_used if sol else [],
            "profit_impact": sol.profit_impact if sol else "",
            "cost_egp": sol.cost_egp if sol else "",
            "time_to_impact": sol.time_to_impact if sol else "",
            "risks": sol.risks if sol else [],
            "confidence": "high" if passed else "medium — not approved, use with caution",
            "label_type": "simulated_reasoning",
            "note": "All judge positions are simulated roles. Confidence increases only when backed by sourced data or logged real outcomes.",
            "alternatives": [s.title for s in top2[1:]] if len(top2) > 1 else [],
            "what_to_measure": stages.get("stage6", {}).get("forecast", {}),
        }
