"""CMRIT Placement Intelligence Agent.

Separates:
1. CMRIT ISE PTQB Question Bank
2. CMRIT PKB & Senior Recruitment Process Experiences (2018-2027, including PKB_report-new.pdf structure)
3. Web Interview Experiences (GeeksforGeeks, LeetCode Discuss, takeUforward/Striver, AmbitionBox, Glassdoor + optional live search)
"""
from __future__ import annotations

import os
from pathlib import Path
import pandas as pd
import requests

import config
from agents.base import Agent


WEB_EXPERIENCE_BANK = [
    {
        "company": "TCS",
        "role": "Software Engineer",
        "source": "GeeksforGeeks · TCS Ninja/Digital Experience",
        "platform": "GeeksforGeeks",
        "asked_when": "2025–2026 Campus Drive",
        "year": "2025-2026",
        "category": "Technical",
        "topic": "DBMS & SQL",
        "question": "Explain ACID properties and write an SQL query to find the second highest salary.",
        "experience_note": "Panelists frequently ask candidates to write SQL queries and explain normalization.",
    },
    {
        "company": "TCS",
        "role": "Software Engineer",
        "source": "takeUforward (Striver) · TCS Coding & DSA Sheet",
        "platform": "takeUforward",
        "asked_when": "2025–2026 Drive",
        "year": "2025-2026",
        "category": "Programming",
        "topic": "Strings & Arrays",
        "question": "Check whether two strings are anagrams and optimize space complexity.",
        "experience_note": "Focus on frequency arrays/hash maps and O(n) time without sorting.",
    },
    {
        "company": "Infosys",
        "role": "Software Engineer",
        "source": "GeeksforGeeks · Infosys Specialist Programmer Experience",
        "platform": "GeeksforGeeks",
        "asked_when": "2025–2026 Drive",
        "year": "2025-2026",
        "category": "Technical",
        "topic": "OOP & Java",
        "question": "Explain runtime polymorphism, abstract classes vs interfaces, and exception handling.",
        "experience_note": "Heavy focus on resume projects and core OOP scenarios.",
    },
    {
        "company": "Infosys",
        "role": "Software Engineer",
        "source": "LeetCode Discuss · Infosys OA & Technical Round",
        "platform": "LeetCode",
        "asked_when": "2025–2026 Drive",
        "year": "2025-2026",
        "category": "Programming",
        "topic": "DSA & Arrays",
        "question": "Sliding window subarray problems, prefix sums, and OOP design questions.",
        "experience_note": "Clarify constraints and edge cases before coding.",
    },
    {
        "company": "Accenture",
        "role": "Software Engineer",
        "source": "Glassdoor · Accenture ASE Interview Experience",
        "platform": "Glassdoor",
        "asked_when": "2025–2026 Campus Drive",
        "year": "2025-2026",
        "category": "Behavioural",
        "topic": "Projects & Teamwork",
        "question": "Describe a conflict or bottleneck in your final-year project and how you resolved it.",
        "experience_note": "HR + Technical panel checks communication clarity and project ownership.",
    },
    {
        "company": "Maersk",
        "role": "Software Engineer",
        "source": "LeetCode Discuss · Maersk SDE Experience",
        "platform": "LeetCode",
        "asked_when": "2025–2026 Drive",
        "year": "2025-2026",
        "category": "Programming",
        "topic": "DSA",
        "question": "Add two numbers represented by linked lists and solve Number of Islands using DFS/BFS.",
        "experience_note": "Matches CMRIT PKB/PTQB trends: strong focus on Linked Lists, OOP, and JS/React.",
    },
    {
        "company": "Epicor",
        "role": "Software Engineer",
        "source": "AmbitionBox · Epicor Software Developer Experience",
        "platform": "AmbitionBox",
        "asked_when": "2025–2026 Drive",
        "year": "2025-2026",
        "category": "Technical",
        "topic": "DBMS & OOP",
        "question": "Explain DDL, DML, DCL, TCL commands and the four pillars of OOP with constructor chaining.",
        "experience_note": "String word-reversal and SQL salary queries are frequently tested.",
    },
    {
        "company": "Eurofins",
        "role": "Software Engineer",
        "source": "takeUforward · Eurofins Coding & Core CS Prep",
        "platform": "takeUforward",
        "asked_when": "2025–2026 Drive",
        "year": "2025-2026",
        "category": "Programming",
        "topic": "Arrays & Matrices",
        "question": "Sort an array of 0s and 1s in O(n) without extra space and find saddle points in a matrix.",
        "experience_note": "Candidates are asked to walk through logic clearly and state time/space complexity.",
    },
]


class CMRITPlacementIntelAgent(Agent):
    name = "CMRIT Placement Intelligence Agent"
    role = "Separates PTQB, PKB Senior Recruitment Experiences, and Web Forum/Blog Experiences"
    goal = "Give CMRIT students clean, filterable access to PTQB, PKB recruitment rounds, and web experiences"

    def __init__(self, llm, trace, ptqb_path: Path | None = None, pkb_q_path: Path | None = None, rec_path: Path | None = None):
        super().__init__(llm, trace)
        self.ptqb_path = ptqb_path or config.CMRIT_PTQB_QUESTIONS
        self.pkb_q_path = pkb_q_path or config.CMRIT_PKB_QUESTIONS
        self.pkb_path = self.pkb_q_path
        self.rec_path = rec_path or config.CMRIT_RECRUITMENT_PROCESS
        self.ptqb_df = self._load_csv(self.ptqb_path, config.QUESTION_COLUMNS)
        self.pkb_df = self._load_csv(self.pkb_path, config.QUESTION_COLUMNS)
        self.rec_df = self._load_csv(
            self.rec_path,
            ["year", "company", "branch", "ctc", "exam_pattern", "aptitude_round", "jam_gd", "interview_experience", "technical_focus", "source_file"],
        )

    def _load_csv(self, path: Path, cols: list[str]) -> pd.DataFrame:
        if path.exists():
            try:
                return pd.read_csv(path)
            except Exception:
                return pd.DataFrame(columns=cols)
        return pd.DataFrame(columns=cols)

    def _search_live_web(self, company: str, role: str, student_notes: str = "") -> list[dict]:
        if os.getenv("CMRIT_WEB_SEARCH", "1") == "0":
            return []
        query = f"{company} {role} interview experience geeksforgeeks leetcode takeuforward {student_notes}".strip()
        try:
            r = requests.get(
                "https://api.duckduckgo.com/",
                params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
                timeout=3,
            )
            if r.status_code != 200:
                return []
            data = r.json()
            results = []
            for item in data.get("RelatedTopics", [])[:4]:
                if isinstance(item, dict) and item.get("Text"):
                    results.append({
                        "company": company,
                        "role": role,
                        "source": item.get("FirstURL", "Web Search Result"),
                        "platform": "Web Search",
                        "asked_when": "Live Web Snippet",
                        "year": "2026",
                        "category": "Technical",
                        "topic": "Web Experience",
                        "question": item["Text"][:180],
                        "experience_note": "Retrieved via live web search.",
                    })
            return results
        except Exception:
            return []

    def gather(
        self,
        company: str,
        role: str,
        skills: list[str] | None = None,
        student_experience_query: str = "",
        use_ptqb: bool = True,
        use_pkb: bool = True,
        use_live_web: bool = False,
        year_filter: str = "All Years",
    ) -> dict:
        skills = skills or []
        ptqb_matches = pd.DataFrame(columns=config.QUESTION_COLUMNS)
        if use_ptqb and not self.ptqb_df.empty:
            ptqb_matches = self.ptqb_df[self.ptqb_df["company"].str.lower() == company.lower()].copy()
            if year_filter and year_filter != "All Years" and "year" in ptqb_matches.columns:
                yr_end = year_filter.split("-")[-1]
                ptqb_matches = ptqb_matches[ptqb_matches["year"].astype(str).str.contains(yr_end, na=False)]

        pkb_matches = pd.DataFrame(columns=config.QUESTION_COLUMNS)
        if use_pkb and not self.pkb_df.empty:
            pkb_matches = self.pkb_df[self.pkb_df["company"].str.lower() == company.lower()].copy()
            if year_filter and year_filter != "All Years" and "year" in pkb_matches.columns:
                yr_end = year_filter.split("-")[-1]
                pkb_matches = pkb_matches[pkb_matches["year"].astype(str).str.contains(yr_end, na=False)]

        rec_matches = pd.DataFrame(columns=self.rec_df.columns)
        if use_pkb and not self.rec_df.empty:
            rec_matches = self.rec_df[self.rec_df["company"].str.lower() == company.lower()].copy()
            if year_filter and year_filter != "All Years" and "year" in rec_matches.columns:
                rec_matches = rec_matches[rec_matches["year"].astype(str) == year_filter]

        web_items = []
        if use_live_web:
            web_items = [w for w in WEB_EXPERIENCE_BANK if w["company"].lower() == company.lower()]
            if not web_items:
                web_items = [w for w in WEB_EXPERIENCE_BANK if role.lower() in w["role"].lower()][:3]
            live_items = self._search_live_web(company, role, student_experience_query)
            web_items = live_items + web_items

        if student_experience_query.strip():
            q_low = student_experience_query.strip().lower()
            filtered_web = [
                w for w in web_items
                if q_low in w["question"].lower() or q_low in w["topic"].lower() or q_low in w["experience_note"].lower()
            ]
            if filtered_web:
                web_items = filtered_web

        self.log(
            f"CMRIT Intel Agent ({company}): PTQB={len(ptqb_matches)}, PKB_Qs={len(pkb_matches)}, "
            f"Senior_Rec={len(rec_matches)}, Web={len(web_items)}"
        )
        return {
            "company": company,
            "role": role,
            "ptqb_count": int(len(ptqb_matches)),
            "pkb_count": int(len(pkb_matches)),
            "rec_count": int(len(rec_matches)),
            "ptqb_questions": ptqb_matches.reset_index(drop=True),
            "pkb_questions": pkb_matches.reset_index(drop=True),
            "recruitment_experiences": rec_matches.reset_index(drop=True),
            "web_experiences": web_items,
        }
