"""Resume text extraction, skill/project parsing, and role fit scoring."""
from __future__ import annotations

import io
import re
import config


def extract_resume_text(filename: str, data: bytes) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext == "txt":
        for enc in ("utf-8", "latin-1"):
            try:
                return data.decode(enc)
            except UnicodeDecodeError:
                continue
        return ""
    if ext == "docx":
        try:
            import docx
            doc = docx.Document(io.BytesIO(data))
            lines = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            for tbl in doc.tables:
                for row in tbl.rows:
                    cells = [c.text.strip() for c in row.cells if c.text.strip()]
                    if cells:
                        lines.append(" | ".join(cells))
            return chr(10).join(lines)
        except Exception:
            return ""
    if ext == "pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            return chr(10).join(
                (p.extract_text() or "").strip()
                for p in reader.pages
                if (p.extract_text() or "").strip()
            )
        except Exception:
            pass
        try:
            import pdfplumber
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                return chr(10).join(
                    (p.extract_text() or "").strip()
                    for p in pdf.pages
                    if (p.extract_text() or "").strip()
                )
        except Exception:
            return ""
    return data.decode("utf-8", errors="ignore")


def parse_resume_details(text: str) -> dict:
    clean = re.sub(r"\s+", " ", text or "").strip()
    low = clean.lower()

    known_skills = [
        "python", "java", "c++", "c#", "c", "javascript", "typescript", "sql",
        "html", "css", "react", "node.js", "spring boot", "dsa", "data structures",
        "algorithms", "oop", "dbms", "os", "operating system", "networks",
        "git", "docker", "kubernetes", "aws", "cloud", "linux", "pandas",
        "excel", "statistics", "machine learning", "data cleaning", "visualisation",
    ]
    found_skills: list[str] = []
    for sk in known_skills:
        pattern = r"(?<![a-z0-9+#.])" + re.escape(sk) + r"(?![a-z0-9+#.])"
        if re.search(pattern, low) and sk not in found_skills:
            found_skills.append(sk)

    project_lines: list[str] = []
    for line in (text or "").splitlines():
        s = line.strip(" -•*\t")
        if len(s) >= 12 and any(
            k in s.lower()
            for k in ["project", "system", "app", "portal", "model", "dashboard", "built", "developed"]
        ):
            project_lines.append(s)
            if len(project_lines) >= 4:
                break

    return {
        "raw_text": clean[:4000],
        "skills": found_skills,
        "projects": chr(10).join(project_lines),
    }


def recommend_roles(skills: list[str], roles: list[str]) -> list[dict]:
    user_sk = {s.strip().lower() for s in (skills or []) if s.strip()}
    results: list[dict] = []

    for r_name in roles:
        meta = config.ROLE_CATALOG.get(r_name, {})
        req_sk = [s.lower() for s in meta.get("skills", ["sql", "python", "data structures", "oop"])]
        matched = sorted(sk for sk in req_sk if sk in user_sk)
        pct = int(round((len(matched) / max(1, len(req_sk))) * 100)) if user_sk else 0
        results.append({
            "role": r_name,
            "match_pct": pct,
            "matched_skills": matched,
            "summary": meta.get("summary", "Role-aligned technical and problem-solving preparation."),
            "recommended": False,
        })

    results.sort(key=lambda x: x["match_pct"], reverse=True)
    if results and results[0]["match_pct"] > 0:
        results[0]["recommended"] = True
    return results
