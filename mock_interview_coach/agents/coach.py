"""Feedback Coaching Agent and Markdown report generator."""
from __future__ import annotations

import config
from agents.base import Agent
from agents.profile import StudentProfile
from archive import Archive


def report_to_markdown(profile: StudentProfile, report: dict, results: list[dict]) -> str:
    lines = [
        f"# Mock Interview Coaching Report — {profile.name}",
        f"- **Target:** {profile.company} · {profile.role}",
        f"- **Overall Score:** {report.get('overall', 0)}/10 ({report.get('readiness', '')})",
        "",
        "## Summary",
        report.get("summary", ""),
        "",
        "## Strengths",
    ]
    for s in report.get("strengths") or ["Keep practising."]:
        lines.append(f"- {s}")
    lines.append("")
    lines.append("## Areas to Improve")
    for w in report.get("weaknesses") or ["No major weak areas."]:
        lines.append(f"- {w}")
    lines.append("")
    lines.append("## Question Review")
    for idx, item in enumerate(results, 1):
        q = item.get("q") or {}
        ev = item.get("ev") or {}
        lines.append(f"### {idx}. {q.get('question', '')} ({ev.get('overall', 0)}/10)")
        lines.append(f"- **Your Answer:** {ev.get('answer') or '(skipped)'}")
        lines.append(f"- **Feedback:** {ev.get('feedback', '')}")
    return chr(10).join(lines)


class FeedbackCoachingAgent(Agent):
    name = "Feedback Coaching Agent"
    role = "Synthesizes session scores, knowledge gaps, and company feedback patterns"
    goal = "Produce a structured coaching report and actionable next steps"

    def __init__(self, llm, trace, archive: Archive):
        super().__init__(llm, trace)
        self.archive = archive

    def report(self, profile: StudentProfile, results: list[dict], comparison: dict | None = None) -> dict:
        n = max(1, len(results))
        overall = round(sum(float(r["ev"]["overall"]) for r in results) / n, 1)

        criteria_avg = {}
        for k in config.CRITERIA:
            vals = [float(r["ev"]["scores"].get(k, overall)) for r in results]
            criteria_avg[k] = round(sum(vals) / n, 1)

        cat_buckets: dict[str, list[float]] = {}
        for r in results:
            cat = r["q"].get("category", "Technical")
            cat_buckets.setdefault(cat, []).append(float(r["ev"]["overall"]))
        category_avg = {cat: round(sum(vals) / len(vals), 1) for cat, vals in cat_buckets.items()}

        strengths = [
            f"Strong {label.lower()} ({val}/10)"
            for k, label in config.CRITERIA.items()
            for val in [criteria_avg[k]]
            if val >= 7.0
        ]
        weaknesses = [
            f"Focus on {label.lower()} ({val}/10)"
            for k, label in config.CRITERIA.items()
            for val in [criteria_avg[k]]
            if val < 6.5
        ]

        gaps = []
        for r in results:
            ev = r["ev"]
            q = r["q"]
            if ev.get("missing") or float(ev.get("overall", 0)) < 6.5:
                gaps.append({
                    "topic": q.get("topic", "General"),
                    "score": float(ev.get("overall", 0)),
                    "missing": ev.get("missing") or [],
                })

        fb_df = self.archive.feedback_for(profile.company)
        patterns = []
        for _, row in fb_df.iterrows():
            patterns.append({
                "theme": row.get("theme", ""),
                "detail": row.get("detail", ""),
                "mentions": int(row.get("mentions", 0)),
                "total": int(row.get("total_records", 1)),
                "share_pct": int(row.get("share_pct", 0)),
                "matches_you": any(g["topic"].lower() in str(row.get("linked_topic", "")).lower() for g in gaps),
            })

        if overall >= 8.0:
            readiness = "Interview Ready"
        elif overall >= 6.0:
            readiness = "Developing — Target Key Gaps"
        else:
            readiness = "Needs Foundational Practice"

        summary = (
            f"{profile.name} completed {len(results)} question(s) for {profile.company} ({profile.role}) "
            f"with an average score of {overall}/10 ({readiness})."
        )
        self.log(f"Generated coaching report: overall={overall}/10, readiness={readiness}")
        return {
            "overall": overall,
            "readiness": readiness,
            "comparison": comparison,
            "summary": summary,
            "criteria_avg": criteria_avg,
            "category_avg": category_avg,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "gaps": gaps,
            "patterns": patterns,
        }
