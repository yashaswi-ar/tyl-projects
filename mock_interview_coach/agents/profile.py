"""Student Profile Agent."""
from __future__ import annotations

from dataclasses import dataclass, field
from agents.base import Agent


@dataclass
class StudentProfile:
    name: str
    branch: str = ""
    cgpa: float = 0.0
    skills: list[str] = field(default_factory=list)
    company: str = ""
    role: str = "Software Engineer"
    projects: str = ""
    resume_text: str = ""


class StudentProfileAgent(Agent):
    name = "Student Profile Agent"
    role = "Validates and normalizes student profile details"
    goal = "Build a clean candidate profile for question retrieval and planning"

    def build(self, form: dict, companies: list[str], roles: list[str]) -> tuple[StudentProfile, list[str]]:
        name = (form.get("name") or "").strip()
        branch = (form.get("branch") or "").strip()
        cgpa = float(form.get("cgpa") or 0.0)
        raw_skills = form.get("skills") or ""
        if isinstance(raw_skills, list):
            skills = [str(s).strip() for s in raw_skills if str(s).strip()]
        else:
            skills = [s.strip() for s in str(raw_skills).replace(";", ",").split(",") if s.strip()]
        company = (form.get("company") or (companies[0] if companies else "TCS")).strip()
        role = (form.get("role") or (roles[0] if roles else "Software Engineer")).strip()
        projects = (form.get("projects") or "").strip()
        resume_text = (form.get("resume_text") or "").strip()

        issues: list[str] = []
        if not name:
            issues.append("Please enter your name.")
        if not skills and not resume_text:
            issues.append("Please enter at least one technical skill or upload a resume.")

        profile = StudentProfile(
            name=name or "Candidate",
            branch=branch,
            cgpa=cgpa,
            skills=skills,
            company=company,
            role=role,
            projects=projects,
            resume_text=resume_text,
        )
        self.log(f"Built profile for {profile.name} ({profile.company} · {profile.role}, {len(profile.skills)} skills)")
        return profile, issues
