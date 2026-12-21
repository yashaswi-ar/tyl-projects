"""Response Evaluation Agent and spoken ideal answer builder."""
from __future__ import annotations

import re
from agents.base import Agent


def build_ideal_answer(question_row: dict) -> str:
    """Return a concise spoken model answer for a question dictionary/row."""
    if not isinstance(question_row, dict):
        return ""
    for key in ("ideal_answer", "model_answer", "sample_answer", "answer"):
        val = question_row.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()

    topic = str(question_row.get("topic") or question_row.get("category") or "this topic").strip()
    question = str(question_row.get("question") or "").strip()
    raw_kw = str(question_row.get("expected_keywords") or "")
    kws = [
        k.split("|")[0].strip()
        for k in raw_kw.replace(",", ";").split(";")
        if k.strip()
    ][:4]

    if kws:
        kw_summary = ", ".join(kws[:-1]) + f", and {kws[-1]}" if len(kws) > 1 else kws[0]
        return (
            f"Start by directly answering {question.lower().rstrip('?') if question else topic} "
            f"in plain terms, then cover key points like {kw_summary}, and close with a brief "
            f"practical example and trade-off or time/space complexity."
        )
    return (
        f"For {topic}, state the core definition first, walk through how it works step by step "
        f"with a concrete example, and mention edge cases or real-world trade-offs."
    )


class ResponseEvaluationAgent(Agent):
    name = "Response Evaluation Agent"
    role = "Evaluates candidate answers against expected concepts and follow-ups"
    goal = "Provide clear criterion scores, matched/missing concepts, and constructive feedback"

    def _extract_keywords(self, q: dict) -> list[str]:
        raw = str(q.get("expected_keywords") or "")
        parts = [p.split("|")[0].strip() for p in raw.replace(",", ";").split(";") if p.strip()]
        seen: list[str] = []
        for p in parts:
            if p.lower() not in {x.lower() for x in seen}:
                seen.append(p)
        return seen[:6]

    def _match_keywords(self, combined_text: str, keywords: list[str]) -> tuple[list[str], list[str]]:
        low = combined_text.lower()
        matched: list[str] = []
        missing: list[str] = []
        for kw in keywords:
            tokens = [t for t in re.findall(r"[a-z0-9+#.]+", kw.lower()) if len(t) > 1]
            if not tokens:
                continue
            if all(re.search(r"(?<![a-z0-9+#.])" + re.escape(tok) + r"(?![a-z0-9+#.])", low) for tok in tokens):
                matched.append(kw)
            else:
                missing.append(kw)
        return matched, missing

    def quick(self, q: dict, answer: str) -> dict:
        kws = self._extract_keywords(q)
        matched, missing = self._match_keywords(answer or "", kws)
        return {"matched": matched, "missing": missing}

    def evaluate(self, q: dict, answer: str, follow_up: str, follow_up_answer: str, company: str, presence: dict | None = None) -> dict:
        ans_clean = (answer or "").strip()
        fu_clean = (follow_up_answer or "").strip()
        combined = f"{ans_clean} {fu_clean}".strip()
        kws = self._extract_keywords(q)
        matched, missing = self._match_keywords(combined, kws)

        if not ans_clean and not fu_clean:
            base_score = 2.0
        else:
            ratio = (len(matched) / max(1, len(kws))) if kws else min(1.0, len(combined.split()) / 25.0)
            length_bonus = min(1.5, len(combined.split()) / 40.0)
            fu_bonus = 0.5 if fu_clean else 0.0
            base_score = min(9.5, round(4.5 + 3.5 * ratio + length_bonus + fu_bonus, 1))

        scores = {
            "technical_accuracy": base_score,
            "concept_understanding": round(min(10.0, base_score + (0.3 if matched else -0.4)), 1),
            "problem_solving": round(min(10.0, base_score + (0.2 if fu_clean else -0.2)), 1),
            "communication": round(min(10.0, (presence or {}).get("score", base_score)), 1),
            "confidence": round(min(10.0, base_score + (0.2 if len(combined.split()) >= 15 else -0.3)), 1),
        }
        overall = round(sum(scores.values()) / len(scores), 1)
        ideal = build_ideal_answer(q)

        if not combined:
            feedback = f"Question skipped. Review {q.get('topic', 'this topic')} and practice stating a direct answer first."
        elif missing:
            feedback = (
                f"Solid attempt for {company}. You covered {', '.join(matched) if matched else 'the core idea'}, "
                f"and can strengthen your answer by also mentioning {', '.join(missing[:3])}."
            )
        else:
            feedback = f"Strong, structured response covering the key points for {q.get('topic', 'this topic')}."

        self.log(f"Evaluated '{q.get('topic', 'Question')}' -> {overall}/10")
        return {
            "overall": overall,
            "scores": scores,
            "answer": ans_clean,
            "follow_up": follow_up or "",
            "follow_up_answer": fu_clean,
            "matched": matched,
            "missing": missing,
            "ideal_answer": ideal,
            "feedback": feedback,
        }
