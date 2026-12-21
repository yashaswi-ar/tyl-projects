"""Concise, company-aware concept revision planner."""
from datetime import date, timedelta
import config


def get_company_schedule(company: str, custom_date_str: str | None = None) -> dict:
    """Return schedule info using an explicit user-provided date if given, else configured schedule."""
    today = date.today()
    if custom_date_str:
        try:
            target = date.fromisoformat(str(custom_date_str).strip())
            days_left = max(1, (target - today).days)
            return {
                "scheduled": True,
                "next_date": target.isoformat(),
                "days_left": days_left,
                "drive_type": "Scheduled by Student / Placement Cell",
                "venue": "Candidate Schedule",
            }
        except ValueError:
            pass

    entry = config.COMPANY_SCHEDULE.get(company, {})
    raw_date = entry.get("next_date")
    if raw_date:
        target = date.fromisoformat(raw_date)
        days_left = max(1, (target - today).days)
        return {
            "scheduled": True,
            "next_date": target.isoformat(),
            "days_left": days_left,
            "drive_type": entry.get("drive_type", "Campus Placement Drive"),
            "venue": entry.get("venue", "Placement Block"),
        }
    return {
        "scheduled": False,
        "next_date": None,
        "days_left": None,
        "drive_type": entry.get("drive_type", "Not scheduled yet"),
        "venue": entry.get("venue", "TBA"),
    }


def _default_topics_for_company_role(company: str, role: str, company_topics: list[str] | None = None) -> list[str]:
    base = list(company_topics or [])
    role_focus = config.ROLE_CATALOG.get(role, {}).get("focus", [])
    for item in role_focus:
        clean = item.split(":")[0].strip()
        if clean and clean not in base:
            base.append(clean)
    for fallback in ["DBMS & SQL", "OOP & Core CS", "DSA & Coding", "Aptitude & HR"]:
        if fallback not in base:
            base.append(fallback)
    return base[:8]


def generate_daily_plan(
    company: str,
    role: str,
    prep_level: str,
    weak_topics: list[str] | None = None,
    custom_days: int = 14,
    company_topics: list[str] | None = None,
    already_read: list[str] | None = None,
    partially_read: list[str] | None = None,
    start_date: date | None = None,
) -> list[dict]:
    """Build a concise day-by-day revision schedule.

    Topics marked 'already_read' get light quick revision;
    topics marked 'partially_read' get moderate practice;
    remaining/weak topics automatically receive higher weight (more days/time),
    while all company-expected topics remain included.
    """
    days = max(1, min(int(custom_days or 14), 60))
    base_dt = start_date or date.today()
    topics = _default_topics_for_company_role(company, role, company_topics)

    weak_set = {t.lower().strip() for t in (weak_topics or []) if t.strip()}
    read_set = {t.lower().strip() for t in (already_read or []) if t.strip()}
    partial_set = {t.lower().strip() for t in (partially_read or []) if t.strip()}

    # Weight per topic: remaining/unmarked = 3 (more time), weak + remaining = 4, partial = 2, already read = 1
    weighted_pool: list[tuple[str, str]] = []
    for t in topics:
        tl = t.lower().strip()
        if tl in read_set and tl not in weak_set:
            weight = 1
            status_tag = "Quick Revise (Read)"
        elif tl in partial_set and tl not in weak_set:
            weight = 2
            status_tag = "Practice More (Partial)"
        else:
            weight = 4 if tl in weak_set else 3
            status_tag = "Priority Focus (Remaining)"
        for _ in range(weight):
            weighted_pool.append((t, status_tag))

    rows: list[dict] = []
    for idx in range(days):
        cur_dt = base_dt + timedelta(days=idx)
        topic, status_tag = weighted_pool[idx % len(weighted_pool)]
        week_num = (idx // 7) + 1

        if status_tag.startswith("Quick Revise"):
            revise_task = f"Skim notes & key points: {topic}"
            practice_task = "1 quick recall question"
            time_hint = "30–45 min"
        elif status_tag.startswith("Practice More"):
            revise_task = f"Fill gaps in {topic}"
            practice_task = f"2 {company} {role} practice Qs"
            time_hint = "60–90 min"
        else:
            revise_task = f"Core concepts & examples: {topic}"
            practice_task = f"2–3 {company} Qs + 1 coding/SQL check"
            time_hint = "90–120 min"

        rows.append({
            "Day": f"Day {idx + 1}",
            "Date": cur_dt.strftime("%b %d"),
            "Week": f"Week {week_num}",
            "Topic": topic,
            "Status": status_tag,
            "Time": time_hint,
            "Revise": revise_task,
            "Practice": practice_task,
        })
    return rows
