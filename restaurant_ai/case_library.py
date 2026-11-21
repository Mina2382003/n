"""
Case library — store, deduplicate, and retrieve restaurant problems and cases.
Phase 0: problems only.  Phase 1: cases (problem + solution).
"""
from __future__ import annotations
import hashlib
import json
import uuid
from dataclasses import dataclass
from pathlib import Path

from .db import get_connection, DB_PATH


# ─── DATA CLASSES ────────────────────────────────────────────────────────────

@dataclass
class Problem:
    statement: str
    category: str
    sub_category: str = ""
    venue_type: str = ""
    cuisine: str = ""
    country: str = "Egypt"
    city: str = ""
    data_signals: list[dict] | None = None
    source_url: str = ""
    source_date: str = ""
    id: str = ""

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())[:8]

    @property
    def dup_hash(self) -> str:
        normalized = " ".join(self.statement.lower().split())
        return hashlib.sha256(normalized.encode()).hexdigest()[:16]


@dataclass
class Case:
    problem_desc: str
    category: str
    solution_applied: str
    steps_taken: list[str]
    root_cause: str = ""
    sub_category: str = ""
    cuisine: str = ""
    venue_type: str = ""
    city: str = ""
    country: str = "Egypt"
    data_signals: list[dict] | None = None
    solution_cost_egp: float | None = None
    time_to_results: str = ""
    measured_result: str = ""
    profit_impact_pct: float | None = None
    source_url: str = ""
    source_date: str = ""
    confidence: str = "medium"
    problem_id: str | None = None
    id: str = ""

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())[:8]


# ─── LIBRARY ─────────────────────────────────────────────────────────────────

class CaseLibrary:
    def __init__(self, db_path: str | Path = DB_PATH):
        self.db_path = db_path

    # ── PROBLEMS ─────────────────────────────────────────────────────────────

    def add_problem(self, p: Problem) -> str:
        """Insert or increment frequency if duplicate. Returns problem id."""
        conn = get_connection(self.db_path)
        try:
            existing = conn.execute(
                "SELECT id FROM problems WHERE dup_hash = ?", (p.dup_hash,)
            ).fetchone()
            if existing:
                conn.execute(
                    "UPDATE problems SET freq_count = freq_count + 1 WHERE id = ?",
                    (existing["id"],),
                )
                conn.commit()
                return existing["id"]
            conn.execute(
                """INSERT INTO problems
                   (id,statement,category,sub_category,venue_type,cuisine,
                    country,city,data_signals,source_url,source_date,dup_hash)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    p.id, p.statement, p.category, p.sub_category,
                    p.venue_type, p.cuisine, p.country, p.city,
                    json.dumps(p.data_signals or []),
                    p.source_url, p.source_date, p.dup_hash,
                ),
            )
            conn.commit()
            return p.id
        finally:
            conn.close()

    def add_case(self, c: Case) -> str:
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """INSERT OR REPLACE INTO cases
                   (id,problem_id,category,sub_category,cuisine,venue_type,
                    city,country,problem_desc,root_cause,data_signals,
                    solution_applied,steps_taken,solution_cost_egp,
                    time_to_results,measured_result,profit_impact_pct,
                    source_url,source_date,confidence)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    c.id, c.problem_id, c.category, c.sub_category,
                    c.cuisine, c.venue_type, c.city, c.country,
                    c.problem_desc, c.root_cause,
                    json.dumps(c.data_signals or []),
                    c.solution_applied,
                    json.dumps(c.steps_taken),
                    c.solution_cost_egp, c.time_to_results,
                    c.measured_result, c.profit_impact_pct,
                    c.source_url, c.source_date, c.confidence,
                ),
            )
            conn.commit()
            return c.id
        finally:
            conn.close()

    # ── RETRIEVAL ────────────────────────────────────────────────────────────

    def find_similar_cases(
        self,
        category: str,
        venue_type: str = "",
        country: str = "Egypt",
        limit: int = 5,
    ) -> list[dict]:
        """Return best-matching cases by category, venue type, and country."""
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """SELECT * FROM cases
                   WHERE category = ?
                     AND (venue_type = ? OR ? = '')
                     AND country = ?
                   ORDER BY profit_impact_pct DESC NULLS LAST
                   LIMIT ?""",
                (category, venue_type, venue_type, country, limit),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def stats(self) -> dict:
        conn = get_connection(self.db_path)
        try:
            problems = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
            cases = conn.execute("SELECT COUNT(*) FROM cases").fetchone()[0]
            by_cat = conn.execute(
                "SELECT category, COUNT(*) n FROM problems GROUP BY category ORDER BY n DESC"
            ).fetchall()
            return {
                "total_problems": problems,
                "total_cases": cases,
                "by_category": [dict(r) for r in by_cat],
            }
        finally:
            conn.close()

    def search_problems(self, keyword: str, limit: int = 20) -> list[dict]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """SELECT * FROM problems
                   WHERE statement LIKE ?
                   ORDER BY freq_count DESC
                   LIMIT ?""",
                (f"%{keyword}%", limit),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()
