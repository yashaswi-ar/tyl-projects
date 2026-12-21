"""The institutional archive: loads questions/feedback and retrieves by similarity.

Supports:
1. Custom institutional CSV upload (via sidebar).
2. Built-in CMRIT ISE PTQB (2024-2025 & 2025-2026) merged with the base sample archive.
"""
from pathlib import Path

import math
import re
from collections import Counter

import pandas as pd

import config


class ArchiveError(ValueError):
    pass


STOP = set("a an and are as at be by for from how in is it of on or that the this to what when where which who why "
           "with you your do does did can could would should will we i me my our us not no yes".split())


def tokens(text: str) -> list[str]:
    """Lower-case words plus bigrams (pure Python, so no compiled libraries are needed)."""
    words = [w for w in re.findall(r"[a-z0-9+#.]+", text.lower()) if w not in STOP and len(w) > 1]
    return words + [a + " " + b for a, b in zip(words, words[1:])]


class TfidfIndex:
    """Small TF-IDF + cosine similarity index."""

    def __init__(self, docs: list[str]):
        toks = [tokens(d) for d in docs]
        df = Counter(t for ts in toks for t in set(ts))
        n = len(docs)
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}
        self.vecs = [self._vec(ts) for ts in toks]

    def _vec(self, ts: list[str]) -> dict:
        v = {t: (1 + math.log(c)) * self.idf[t] for t, c in Counter(ts).items() if t in self.idf}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norm for t, x in v.items()}

    def query(self, text: str) -> dict:
        return self._vec(tokens(text))

    def sim(self, qv: dict, doc_index: int) -> float:
        d = self.vecs[doc_index]
        return sum(x * d.get(t, 0.0) for t, x in qv.items())


def validate_questions(df: pd.DataFrame) -> pd.DataFrame:
    missing = [c for c in config.QUESTION_COLUMNS if c not in df.columns]
    if missing:
        raise ArchiveError("Questions file is missing columns: " + ", ".join(missing))
    df = df[config.QUESTION_COLUMNS].copy()
    df = df.dropna(subset=["company", "category", "question"])
    for col in ["company", "role", "category", "topic", "question", "expected_keywords", "follow_up"]:
        df[col] = df[col].fillna("").astype(str).str.strip()
    df["difficulty"] = pd.to_numeric(df["difficulty"], errors="coerce").fillna(2).astype(int)
    df["year"] = pd.to_numeric(df["year"], errors="coerce").fillna(2020).astype(int)
    df["times_asked"] = pd.to_numeric(df["times_asked"], errors="coerce").fillna(1).astype(int)
    bad = sorted(set(df["category"]) - set(config.CATEGORIES))
    if bad:
        raise ArchiveError(f"Unknown categories {bad}. Allowed: {config.CATEGORIES}")
    if df.empty:
        return df.reset_index(drop=True)
    return df.reset_index(drop=True)


def validate_feedback(df: pd.DataFrame) -> pd.DataFrame:
    missing = [c for c in config.FEEDBACK_COLUMNS if c not in df.columns]
    if missing:
        raise ArchiveError("Feedback file is missing columns: " + ", ".join(missing))
    df = df[config.FEEDBACK_COLUMNS].copy().dropna(subset=["company", "theme"])
    df["mentions"] = pd.to_numeric(df["mentions"], errors="coerce").fillna(0).astype(int)
    df["total_records"] = pd.to_numeric(df["total_records"], errors="coerce").fillna(1).clip(lower=1).astype(int)
    return df.reset_index(drop=True)


class Archive:
    def __init__(
        self,
        questions: pd.DataFrame | None = None,
        feedback: pd.DataFrame | None = None,
        use_ptqb: bool = True,
        use_pkb: bool = True,
        use_generic_sample: bool = False,
    ):
        self.use_ptqb = use_ptqb
        self.use_pkb = use_pkb
        self.use_generic_sample = use_generic_sample

        if questions is None:
            if config.CUSTOM_QUESTIONS.exists():
                self.source = "custom institutional CSV upload"
                questions = pd.read_csv(config.CUSTOM_QUESTIONS)
            else:
                parts = []
                active_labels = []
                if use_ptqb and config.CMRIT_PTQB_QUESTIONS.exists():
                    parts.append(pd.read_csv(config.CMRIT_PTQB_QUESTIONS))
                    active_labels.append("CMRIT PTQB")
                if use_pkb and config.CMRIT_PKB_QUESTIONS.exists():
                    parts.append(pd.read_csv(config.CMRIT_PKB_QUESTIONS))
                    active_labels.append("CMRIT PKB")
                if use_generic_sample and config.SAMPLE_QUESTIONS.exists():
                    parts.append(pd.read_csv(config.SAMPLE_QUESTIONS))
                    active_labels.append("Generic Sample Baseline")
                questions = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=config.QUESTION_COLUMNS)
                self.source = " + ".join(active_labels) if active_labels else "none"
        else:
            self.source = "provided data"
        if feedback is None:
            fpath = config.CUSTOM_FEEDBACK if config.CUSTOM_FEEDBACK.exists() else config.SAMPLE_FEEDBACK
            feedback = pd.read_csv(fpath) if Path(fpath).exists() else pd.DataFrame(columns=config.FEEDBACK_COLUMNS)
        self.questions = validate_questions(questions)
        self.feedback = validate_feedback(feedback)
        if not self.questions.empty:
            text = (self.questions["question"] + " " + self.questions["topic"] + " "
                    + self.questions["expected_keywords"].str.replace(r"[;|]", " ", regex=True))
            self._index = TfidfIndex(text.tolist())
        else:
            self._index = TfidfIndex([])

    @property
    def companies(self) -> list[str]:
        return sorted(self.questions["company"].unique())

    def roles(self) -> list[str]:
        return sorted(r for r in self.questions["role"].unique() if r.lower() != "any")

    def retrieve(self, company: str, role: str, skills: list[str], top_k: int = 60,
                 resume_text: str = "") -> pd.DataFrame:
        q = self.questions
        mask = (q["company"].str.lower() == company.lower()) & (
            q["role"].str.lower().isin([role.lower(), "any"]))
        sub = q[mask].copy()
        sub["fallback"] = False
        if sub.empty:
            sub = q[q["role"].str.lower().isin([role.lower(), "any"])].drop_duplicates("question").copy()
            sub["fallback"] = True
        query = " ".join(skills + [role, resume_text[:1500]]) or role
        qv = self._index.query(query)
        sims = pd.Series([self._index.sim(qv, i) for i in sub.index], index=sub.index)
        freq = sub["times_asked"] / max(1, sub["times_asked"].max())
        recency = (sub["year"] - sub["year"].min()) / max(1, sub["year"].max() - sub["year"].min())
        sub["score"] = (0.45 * freq + 0.35 * sims + 0.20 * recency).round(4)
        return sub.sort_values("score", ascending=False).head(top_k).reset_index(drop=True)

    def frequent_questions(self, company: str, n: int = 10) -> pd.DataFrame:
        sub = self.questions[self.questions["company"].str.lower() == company.lower()]
        return (sub.sort_values(["times_asked", "year"], ascending=False)
                [["question", "category", "topic", "times_asked", "year"]].head(n).reset_index(drop=True))

    def topic_frequency(self, company: str) -> pd.DataFrame:
        sub = self.questions[self.questions["company"].str.lower() == company.lower()]
        return (sub.groupby("topic")["times_asked"].sum().sort_values(ascending=False)
                .reset_index().rename(columns={"times_asked": "times_asked_total"}))

    def category_mix(self, company: str) -> pd.DataFrame:
        sub = self.questions[self.questions["company"].str.lower() == company.lower()]
        return (sub.groupby("category")["times_asked"].sum().reindex(config.CATEGORIES).dropna()
                .reset_index().rename(columns={"times_asked": "times_asked_total"}))

    def feedback_for(self, company: str) -> pd.DataFrame:
        f = self.feedback[self.feedback["company"].str.lower() == company.lower()].copy()
        f["share_pct"] = (100 * f["mentions"] / f["total_records"]).round(0).astype(int)
        return f.sort_values("mentions", ascending=False).reset_index(drop=True)
