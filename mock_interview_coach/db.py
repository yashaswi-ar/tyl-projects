"""SQLite persistence for student profiles, sessions, and question results."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path


class Database:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_columns(self, c: sqlite3.Connection, table: str, column_defs: dict[str, str]):
        existing = {row[1] for row in c.execute(f"PRAGMA table_info({table})").fetchall()}
        for col_name, col_type in column_defs.items():
            if col_name not in existing:
                c.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}")

    def _init_schema(self):
        with self._conn() as c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    branch TEXT DEFAULT '',
                    cgpa REAL DEFAULT 0.0,
                    skills_json TEXT DEFAULT '[]',
                    projects TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                )
            """)
            self._ensure_columns(
                c,
                "students",
                {
                    "branch": "TEXT DEFAULT ''",
                    "cgpa": "REAL DEFAULT 0.0",
                    "skills_json": "TEXT DEFAULT '[]'",
                    "projects": "TEXT DEFAULT ''",
                    "created_at": "TEXT DEFAULT ''",
                },
            )
            c.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL,
                    company TEXT NOT NULL,
                    role TEXT NOT NULL,
                    mode TEXT DEFAULT 'rules',
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    overall REAL,
                    FOREIGN KEY(student_id) REFERENCES students(id)
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS answers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    question_id TEXT DEFAULT '',
                    category TEXT DEFAULT '',
                    topic TEXT DEFAULT '',
                    overall REAL DEFAULT 0.0,
                    matched_json TEXT DEFAULT '[]',
                    missing_json TEXT DEFAULT '[]',
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                )
            """)

    def upsert_student(self, name: str, branch: str = "", cgpa: float = 0.0, skills: list[str] | None = None, projects: str = "") -> int:
        clean_name = name.strip()
        skills_json = json.dumps(skills or [])
        with self._conn() as c:
            row = c.execute("SELECT id FROM students WHERE LOWER(name) = LOWER(?)", (clean_name,)).fetchone()
            if row:
                sid = int(row["id"])
                c.execute(
                    "UPDATE students SET branch=?, cgpa=?, skills_json=?, projects=? WHERE id=?",
                    (branch, float(cgpa or 0.0), skills_json, projects, sid),
                )
                return sid
            cur = c.execute(
                "INSERT INTO students (name, branch, cgpa, skills_json, projects, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (clean_name, branch, float(cgpa or 0.0), skills_json, projects, datetime.now().isoformat(timespec="seconds")),
            )
            return int(cur.lastrowid)

    def find_student(self, name: str) -> int | None:
        with self._conn() as c:
            row = c.execute("SELECT id FROM students WHERE LOWER(name) = LOWER(?)", (name.strip(),)).fetchone()
            return int(row["id"]) if row else None

    def create_session(self, student_id: int, company: str, role: str, mode: str = "rules") -> int:
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO sessions (student_id, company, role, mode, started_at) VALUES (?, ?, ?, ?, ?)",
                (student_id, company, role, mode, datetime.now().isoformat(timespec="seconds")),
            )
            return int(cur.lastrowid)

    def finish_session(self, session_id: int, overall: float):
        with self._conn() as c:
            c.execute(
                "UPDATE sessions SET finished_at=?, overall=? WHERE id=?",
                (datetime.now().isoformat(timespec="seconds"), overall, session_id),
            )

    def add_answer(self, session_id: int, q: dict, ev: dict):
        with self._conn() as c:
            c.execute(
                """INSERT INTO answers (session_id, question_id, category, topic, overall, matched_json, missing_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    session_id,
                    str(q.get("id", "")),
                    str(q.get("category", "")),
                    str(q.get("topic", "")),
                    float(ev.get("overall", 0.0)),
                    json.dumps(ev.get("matched", [])),
                    json.dumps(ev.get("missing", [])),
                ),
            )

    def list_sessions(self, student_id: int) -> list[dict]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM sessions WHERE student_id=? AND overall IS NOT NULL ORDER BY id ASC",
                (student_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def answers_for_student(self, student_id: int, company: str | None = None) -> list[dict]:
        sql = """
            SELECT a.*, s.company FROM answers a
            JOIN sessions s ON a.session_id = s.id
            WHERE s.student_id = ?
        """
        params: list = [student_id]
        if company:
            sql += " AND LOWER(s.company) = LOWER(?)"
            params.append(company)
        with self._conn() as c:
            return [dict(r) for r in c.execute(sql, params).fetchall()]
