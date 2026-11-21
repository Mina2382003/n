"""
Main entry point for the Restaurant Decision Intelligence Engine.

Usage:
    from restaurant_ai import DecisionEngine

    engine = DecisionEngine()

    # Run a full 7-stage judgment pipeline
    result = engine.decide(
        situation="Food cost has risen to 38% over the past 3 months",
        target="Bring food cost back to 30% within 6 weeks",
        category="suppliers_inventory",
        venue_type="dine-in",
        metrics={"food_cost_pct": 38},
    )

    # Analyze a specific decision area
    result = engine.analyze_area(5, {
        "items": [
            {"name": "Kofta plate", "cost_egp": 45, "price_egp": 130},
            {"name": "Mixed grill",  "cost_egp": 90, "price_egp": 240},
        ],
        "target_food_cost_pct": 30,
    })
"""
from __future__ import annotations
from pathlib import Path

from .db import init_db, DB_PATH
from .case_library import CaseLibrary, Problem, Case
from .pipeline import JudgmentPipeline, PipelineInput, PipelineResult
from .decision_areas import AREAS


class DecisionEngine:
    def __init__(self, db_path: str | Path = DB_PATH):
        self.db_path = Path(db_path)
        init_db(self.db_path)
        self.library = CaseLibrary(self.db_path)
        self.pipeline = JudgmentPipeline(self.db_path)

    # ── FULL PIPELINE ────────────────────────────────────────────────────────

    def decide(
        self,
        situation: str,
        target: str,
        category: str,
        venue_type: str = "",
        city: str = "Cairo",
        country: str = "Egypt",
        metrics: dict | None = None,
        pass_threshold: int = 36,
    ) -> PipelineResult:
        """
        Run the full 7-stage judgment pipeline and return a decision.
        All intermediate stages are saved to the database.
        """
        inp = PipelineInput(
            user_situation=situation,
            user_target=target,
            category=category,
            venue_type=venue_type,
            city=city,
            country=country,
            metrics=metrics or {},
            pass_threshold=pass_threshold,
        )
        return self.pipeline.run(inp)

    # ── AREA ANALYSIS ────────────────────────────────────────────────────────

    def analyze_area(self, area_id: int, inputs: dict) -> dict:
        """
        Run one decision area analysis without the full 40-judge pipeline.
        Returns a structured result dict.
        """
        if area_id not in AREAS:
            raise ValueError(f"Area {area_id} does not exist. Valid: 1–10.")
        area = AREAS[area_id]()
        result = area.analyze(inputs)
        return {
            "area_id": result.area_id,
            "area_name": result.area_name,
            "decision": result.decision,
            "confidence": result.confidence,
            "label_type": result.label_type,
            "formulas_used": result.formulas_used,
            "inputs_used": result.inputs_used,
            "action_steps": result.action_steps,
            "risks": result.risks,
            "what_to_measure": result.what_to_measure,
        }

    # ── CASE LIBRARY ─────────────────────────────────────────────────────────

    def add_problem(self, statement: str, category: str, **kwargs) -> str:
        p = Problem(statement=statement, category=category, **kwargs)
        return self.library.add_problem(p)

    def add_case(self, problem_desc: str, category: str, solution: str,
                 steps: list[str], **kwargs) -> str:
        c = Case(problem_desc=problem_desc, category=category,
                 solution_applied=solution, steps_taken=steps, **kwargs)
        return self.library.add_case(c)

    def find_similar(self, category: str, venue_type: str = "", limit: int = 5) -> list[dict]:
        return self.library.find_similar_cases(category, venue_type, limit=limit)

    def library_stats(self) -> dict:
        return self.library.stats()

    def log_outcome(self, run_id: int, actual_result: str,
                    profit_change: float | None = None, notes: str = "") -> None:
        """Log a real outcome to enable the system to learn."""
        from .db import get_connection
        conn = get_connection(self.db_path)
        conn.execute(
            "INSERT INTO outcome_log (run_id,actual_result,profit_change,notes) VALUES (?,?,?,?)",
            (run_id, actual_result, profit_change, notes),
        )
        conn.commit()
        conn.close()

    # ── QUESTIONNAIRE ────────────────────────────────────────────────────────

    def questionnaire(self, area_id: int) -> list[dict]:
        if area_id not in AREAS:
            raise ValueError(f"Area {area_id} not found.")
        return AREAS[area_id]().questionnaire()

    def all_questionnaires(self) -> dict:
        return {aid: AREAS[aid]().questionnaire() for aid in sorted(AREAS)}
