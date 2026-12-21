"""Mock Interviewer Agent."""
from __future__ import annotations

from agents.base import Agent


class MockInterviewAgent(Agent):
    name = "Mock Interviewer Agent"
    role = "Conducts conversational prompts and targeted follow-up questions"
    goal = "Ask clear questions and probe depth based on candidate responses"

    def opener(self, q: dict, idx: int, total: int) -> str:
        cat = q.get("category", "Technical")
        topic = q.get("topic", "Core Concepts")
        return f"Question {idx + 1} of {total} · {cat} ({topic}):"

    def follow_up(self, q: dict, answer: str, prelim: dict, company: str) -> tuple[str, str]:
        topic = q.get("topic", "this topic")
        missing = prelim.get("missing") or []
        if not answer or not answer.strip():
            fu = f"Since you skipped that, how would you approach {topic} if asked in a {company} interview?"
        elif missing:
            fu = f"Good start. How would you also account for {missing[0]} in {topic}?"
        else:
            fu = f"Can you share a concrete example or edge case for {topic} in practice?"
        self.log(f"Generated follow-up for topic '{topic}'")
        return fu, "rules"
