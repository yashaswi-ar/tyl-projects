"""Spoken Delivery / Presence Agent."""
from __future__ import annotations

from agents.base import Agent

FILLERS = {"um", "uh", "like", "basically", "actually", "sorta", "kinda", "you know"}


class PresenceAgent(Agent):
    name = "Presence Agent"
    role = "Analyzes spoken delivery pace, filler words, and clarity"
    goal = "Give actionable speaking feedback when voice turns are recorded"

    def analyze(self, turns: list[dict]) -> dict:
        spoken_turns = [t for t in (turns or []) if t.get("spoken")]
        if not spoken_turns:
            return {"score": 7.5, "wpm": None, "fillers": 0, "tips": []}

        words: list[str] = []
        total_sec = 0.0
        for t in spoken_turns:
            txt = (t.get("transcript") or "").strip()
            words.extend(txt.lower().split())
            total_sec += float(t.get("duration") or 0.0)

        wpm = int(round((len(words) / max(5.0, total_sec)) * 60.0)) if total_sec > 0 else None
        filler_count = sum(1 for w in words if w.strip(".,!?") in FILLERS)

        score = 8.0
        tips: list[str] = []
        if wpm is not None:
            if wpm > 175:
                score -= 1.0
                tips.append("Slow down slightly so key technical terms land clearly.")
            elif wpm < 95:
                score -= 0.5
                tips.append("Pick up pace slightly for smoother conversational flow.")
        if filler_count >= 3:
            score -= 0.8
            tips.append(f"Reduce filler words ({filler_count} detected); pause briefly instead.")
        if not tips:
            tips.append("Clear, steady delivery.")

        score = max(3.0, min(10.0, round(score, 1)))
        self.log(f"Delivery analyzed: score={score}/10, wpm={wpm}, fillers={filler_count}")
        return {"score": score, "wpm": wpm, "fillers": filler_count, "tips": tips}

    def summary(self, items: list[dict | None]) -> dict:
        valid = [x for x in (items or []) if x and x.get("score") is not None]
        if not valid:
            return {"score": 7.5, "wpm": None, "fillers": 0, "tips": []}
        avg_score = round(sum(x["score"] for x in valid) / len(valid), 1)
        wpms = [x["wpm"] for x in valid if x.get("wpm")]
        avg_wpm = int(round(sum(wpms) / len(wpms))) if wpms else None
        total_fillers = sum(int(x.get("fillers") or 0) for x in valid)
        tips: list[str] = []
        for x in valid:
            for tip in x.get("tips") or []:
                if tip not in tips:
                    tips.append(tip)
        return {"score": avg_score, "wpm": avg_wpm, "fillers": total_fillers, "tips": tips[:3]}
