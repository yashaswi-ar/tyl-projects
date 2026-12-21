"""Question Retrieval Agent."""
from __future__ import annotations

import pandas as pd
from agents.base import Agent
from archive import Archive
from agents.profile import StudentProfile


class QuestionRetrievalAgent(Agent):
    name = "Question Retrieval Agent"
    role = "Retrieves company- and role-relevant questions from the archive"
    goal = "Rank candidate questions by frequency, relevance, and recency"

    def __init__(self, llm, trace, archive: Archive):
        super().__init__(llm, trace)
        self.archive = archive

    def run(self, profile: StudentProfile, top_k: int = 60) -> pd.DataFrame:
        df = self.archive.retrieve(
            company=profile.company,
            role=profile.role,
            skills=profile.skills,
            top_k=top_k,
            resume_text=profile.resume_text,
        )
        self.log(f"Retrieved {len(df)} questions for {profile.company} · {profile.role}")
        return df
