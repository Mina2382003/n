"""SQLite database schema and connection for the Restaurant Decision Intelligence Model."""
import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "restaurant_ai.db"


def get_connection(path: str | Path = DB_PATH) -> sqlite3.Connection:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(path: str | Path = DB_PATH) -> None:
    conn = get_connection(path)
    cur = conn.cursor()
    cur.executescript("""
    -- ─── PHASE 0: PROBLEMS ───────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS problems (
        id              TEXT PRIMARY KEY,
        statement       TEXT NOT NULL,
        category        TEXT NOT NULL,
        sub_category    TEXT,
        venue_type      TEXT,
        cuisine         TEXT,
        country         TEXT DEFAULT 'Egypt',
        city            TEXT,
        data_signals    TEXT,   -- JSON array of {metric, value}
        source_url      TEXT,
        source_date     TEXT,
        dup_hash        TEXT UNIQUE,
        freq_count      INTEGER DEFAULT 1,
        created_at      TEXT DEFAULT (datetime('now'))
    );

    -- ─── PHASE 1: CASE LIBRARY ───────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS cases (
        id                  TEXT PRIMARY KEY,
        problem_id          TEXT REFERENCES problems(id),
        category            TEXT NOT NULL,
        sub_category        TEXT,
        cuisine             TEXT,
        venue_type          TEXT,
        city                TEXT,
        country             TEXT DEFAULT 'Egypt',
        problem_desc        TEXT NOT NULL,
        root_cause          TEXT,
        data_signals        TEXT,   -- JSON
        solution_applied    TEXT,
        steps_taken         TEXT,   -- JSON array
        solution_cost_egp   REAL,
        time_to_results     TEXT,
        measured_result     TEXT,
        profit_impact_pct   REAL,
        source_url          TEXT,
        source_date         TEXT,
        confidence          TEXT CHECK(confidence IN ('high','medium','low')),
        created_at          TEXT DEFAULT (datetime('now'))
    );

    -- ─── METRICS DICTIONARY ──────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS metrics (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT UNIQUE NOT NULL,
        formula     TEXT,
        unit        TEXT,
        type        TEXT CHECK(type IN ('horizontal','vertical')),
        decision    TEXT,
        benchmark   TEXT   -- JSON {egypt_avg, global_avg, target}
    );

    -- ─── JUDGMENT RUNS ───────────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS judgment_runs (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        problem_id      TEXT REFERENCES problems(id),
        user_situation  TEXT NOT NULL,
        user_target     TEXT,
        venue_type      TEXT,
        city            TEXT,
        country         TEXT DEFAULT 'Egypt',
        status          TEXT DEFAULT 'pending',   -- pending | running | done | failed
        final_decision  TEXT,   -- JSON full output
        pass_threshold  INTEGER DEFAULT 36,
        rounds_taken    INTEGER DEFAULT 0,
        passed          INTEGER,  -- 0/1
        created_at      TEXT DEFAULT (datetime('now')),
        finished_at     TEXT
    );

    -- judge positions per run
    CREATE TABLE IF NOT EXISTS judge_positions (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id      INTEGER REFERENCES judgment_runs(id),
        stage       INTEGER,
        judge_id    INTEGER,
        judge_name  TEXT,
        position    TEXT,
        score       REAL,
        vote        INTEGER,  -- 1 yes / 0 no
        objection   TEXT,
        created_at  TEXT DEFAULT (datetime('now'))
    );

    -- candidate solutions per run
    CREATE TABLE IF NOT EXISTS candidate_solutions (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id          INTEGER REFERENCES judgment_runs(id),
        rank            INTEGER,
        title           TEXT,
        steps           TEXT,  -- JSON
        equations_used  TEXT,  -- JSON
        profit_impact   TEXT,
        cost_egp        TEXT,
        time_to_impact  TEXT,
        risks           TEXT,  -- JSON
        vote_count      INTEGER DEFAULT 0,
        status          TEXT DEFAULT 'candidate'  -- candidate | kept | rejected | approved
    );

    -- learning log
    CREATE TABLE IF NOT EXISTS outcome_log (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id          INTEGER REFERENCES judgment_runs(id),
        actual_result   TEXT,
        profit_change   REAL,
        notes           TEXT,
        logged_at       TEXT DEFAULT (datetime('now'))
    );
    """)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Database initialised at {DB_PATH}")
