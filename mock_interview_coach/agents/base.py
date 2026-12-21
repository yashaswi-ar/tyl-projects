"""Base Agent and Trace utilities."""
from __future__ import annotations

from datetime import datetime


class Trace:
    def __init__(self):
        self.events: list[dict] = []

    def add(self, agent_name: str, message: str):
        self.events.append({
            "time": datetime.now().strftime("%H:%M:%S"),
            "agent": agent_name,
            "event": message,
        })


class Agent:
    name = "Agent"
    role = ""
    goal = ""

    def __init__(self, llm, trace: Trace):
        self.llm = llm
        self.trace = trace

    def log(self, message: str):
        if self.trace is not None:
            self.trace.add(self.name, message)
