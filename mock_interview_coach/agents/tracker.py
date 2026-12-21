"""Performance Tracking Agent."""
from __future__ import annotations

import pandas as pd
from agents.base import Agent
from agents.profile import StudentProfile
from db import Database


class PerformanceTrackingAgent(Agent):
    name = "Performance Tracking Agent"
    role = "Tracks student sessions, historical scores, weak categories, and seen questions"
    goal = "Persist mock interview progress across sessions"

    def __init__(self, llm, trace, db: Database):
        super().__init__(llm, trace)
        self.db = db

    def register(self, profile: StudentProfile) -> int:
        sid = self.db.upsert_student(
            name=profile.name,
            branch=profile.branch,
            cgpa=profile.cgpa,
            skills=profile.skills,
            projects=profile.projects,
        )
        self.log(f"Registered/updated student '{profile.name}' (id={sid})")
        return sid

    def start(self, student_id: int, profile: StudentProfile, mode: str = "rules") -> int:
        session_id = self.db.create_session(student_id, profile.company, profile.role, mode=mode)
        self.log(f"Started session {session_id} for {profile.company} · {profile.role}")
        return session_id

    def record(self, session_id: int, q: dict, ev: dict):
        self.db.add_answer(session_id, q, ev)

    def finish(self, session_id: int, overall: float):
        self.db.finish_session(session_id, overall)
        self.log(f"Finished session {session_id} with overall score {overall}/10")

    def weak_categories(self, student_id: int, company: str | None = None) -> list[str]:
        rows = self.db.answers_for_student(student_id, company=company)
        if not rows:
            return []
        df = pd.DataFrame(rows)
        cat_means = df.groupby("category")["overall"].mean()
        return [str(cat) for cat, val in cat_means.items() if float(val) < 6.5]

    def seen_ids(self, student_id: int, company: str | None = None) -> set[str]:
        rows = self.db.answers_for_student(student_id, company=company)
        return {str(r.get("question_id")) for r in rows if r.get("question_id")}

    def compare(self, student_id: int, current_session_id: int) -> dict | None:
        sessions = self.db.list_sessions(student_id)
        if len(sessions) < 2:
            return None
        prev_score = float(sessions[-2].get("overall") or 0.0)
        curr_score = float(sessions[-1].get("overall") or 0.0)
        return {"previous": prev_score, "current": curr_score, "delta": round(curr_score - prev_score, 1)}

    def history(self, student_id: int) -> pd.DataFrame:
        sessions = self.db.list_sessions(student_id)
        if not sessions:
            return pd.DataFrame(columns=["session", "started_at", "company", "role", "questions", "overall", "presence"])
        rows = []
        for idx, s in enumerate(sessions, 1):
            ans_rows = self.db.answers_for_student(student_id)
            q_cnt = sum(1 for a in ans_rows if a.get("session_id") == s["id"])
            rows.append({
                "session": idx,
                "started_at": str(s.get("started_at") or "")[:16],
                "company": s.get("company", ""),
                "role": s.get("role", ""),
                "questions": q_cnt,
                "overall": float(s.get("overall") or 0.0),
                "presence": "7.5/10",
            })
        return pd.DataFrame(rows)
