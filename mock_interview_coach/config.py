"""Central configuration."""
import os
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
DB_PATH = Path(os.getenv("COACH_DB", str(BASE_DIR / "coach.db")))

SAMPLE_QUESTIONS = DATA_DIR / "sample_questions.csv"
SAMPLE_FEEDBACK = DATA_DIR / "sample_feedback.csv"
CUSTOM_QUESTIONS = DATA_DIR / "custom_questions.csv"
CUSTOM_FEEDBACK = DATA_DIR / "custom_feedback.csv"
CMRIT_PTQB_QUESTIONS = DATA_DIR / "cmrit_ptqb_questions.csv"
CMRIT_PKB_QUESTIONS = DATA_DIR / "cmrit_pkb_questions.csv"
CMRIT_RECRUITMENT_PROCESS = DATA_DIR / "cmrit_recruitment_process.csv"
CMRIT_JOB_DESCRIPTIONS = DATA_DIR / "cmrit_job_descriptions.csv"

QUESTION_COLUMNS = ["id", "company", "role", "category", "topic", "difficulty", "year",
                    "times_asked", "question", "expected_keywords", "follow_up"]
FEEDBACK_COLUMNS = ["company", "theme", "linked_category", "linked_topic", "detail",
                    "mentions", "total_records"]

CATEGORIES = ["Aptitude", "Technical", "Programming", "Behavioural", "HR"]

CRITERIA = {
    "technical_accuracy": "Technical accuracy",
    "concept_understanding": "Concept understanding",
    "problem_solving": "Problem solving",
    "communication": "Communication",
    "confidence": "Confidence",
}

SESSION_PLANS = {
    "Quick (5 questions)": {"Aptitude": 1, "Technical": 2, "Programming": 1, "HR": 1},
    "Standard (8 questions)": {"Aptitude": 1, "Technical": 3, "Programming": 2, "Behavioural": 1, "HR": 1},
    "Full (12 questions)": {"Aptitude": 2, "Technical": 4, "Programming": 3, "Behavioural": 2, "HR": 1},
}

_TODAY = date.today()
COMPANY_SCHEDULE = {
    "TCS": {"next_date": (_TODAY + timedelta(days=10)).isoformat(), "drive_type": "TCS Ninja / Digital On-Campus", "venue": "Main Auditorium & Placement Block"},
    "Infosys": {"next_date": (_TODAY + timedelta(days=18)).isoformat(), "drive_type": "Infosys Specialist Programmer / SE", "venue": "CS Seminar Hall"},
    "Cognizant": {"next_date": (_TODAY + timedelta(days=25)).isoformat(), "drive_type": "Cognizant GenC / GenC Next", "venue": "Placement Cell Lab 1"},
    "Wipro": {"next_date": None, "drive_type": "Not scheduled yet", "venue": "TBA"},
    "Accenture": {"next_date": None, "drive_type": "Not scheduled yet", "venue": "TBA"},
}

ROLE_CATALOG = {
    "Software Engineer": {
        "archive_role": "Software Engineer",
        "skills": ["java", "python", "c++", "data structures", "oop", "sql", "git", "algorithms"],
        "summary": "Core software development, DSA problem solving, OOP, and backend/system fundamentals.",
        "focus": ["DSA & Coding", "OOP & Java/Python", "DBMS & SQL", "OS & Networks"],
    },
    "Data Analyst": {
        "archive_role": "Data Analyst",
        "skills": ["sql", "python", "pandas", "excel", "statistics", "machine learning", "visualisation", "data cleaning"],
        "summary": "SQL querying, exploratory data analysis, statistics, dashboards, and business insights.",
        "focus": ["Advanced SQL", "Pandas & Data Cleaning", "Statistics & A/B Testing", "Data Visualisation"],
    },
    "Backend Developer": {
        "archive_role": "Software Engineer",
        "skills": ["java", "python", "node.js", "sql", "databases", "spring boot", "web", "git", "cloud"],
        "summary": "REST APIs, relational/NoSQL databases, concurrency, caching, and scalable backend services.",
        "focus": ["REST APIs & HTTP", "SQL & Indexing", "OS Concurrency & Threads", "System Design Basics"],
    },
    "Full Stack Developer": {
        "archive_role": "Software Engineer",
        "skills": ["javascript", "react", "node.js", "html", "css", "sql", "web", "git", "python"],
        "summary": "End-to-end web application development across modern frontend UI and RESTful backend APIs.",
        "focus": ["JavaScript & React", "REST APIs & Auth", "Database Design", "Web Architecture"],
    },
    "Cloud & DevOps Engineer": {
        "archive_role": "Software Engineer",
        "skills": ["cloud", "aws", "docker", "kubernetes", "linux", "python", "git", "networks", "os"],
        "summary": "Cloud infrastructure (IaaS/PaaS/SaaS), networking, Linux OS, CI/CD pipelines, and containers.",
        "focus": ["Cloud Models (IaaS/PaaS/SaaS)", "Networking & DNS/TCP", "Linux & OS Processes", "Git & CI/CD"],
    },
}

PROVIDERS = {
    "ollama": {"base": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
               "model": os.getenv("OLLAMA_MODEL", "qwen3:1.7b"), "key_env": None},
    "groq": {"base": "https://api.groq.com/openai/v1",
             "model": os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"), "key_env": "GROQ_API_KEY"},
    "gemini": {"base": "https://generativelanguage.googleapis.com/v1beta/openai",
               "model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"), "key_env": "GEMINI_API_KEY"},
}
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "none").lower()
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "8"))
