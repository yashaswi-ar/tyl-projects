import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

import config
from agents.evaluator import keyword_coverage, rule_scores
from archive import Archive, ArchiveError, validate_questions
from llm import LLM, extract_json, strip_think
from pipeline import CoachPipeline

FORM = {"name": "Test Student", "branch": "ISE", "cgpa": 8.1, "skills": "Java, SQL, py, java",
        "company": "TCS", "role": "Software Engineer", "projects": ""}

GOOD = {
    "Aptitude": "Speed is distance by time, 150 / 15 = 10 m/s, which is 36 km/h. Also 72 work, 8 days, 4 percent, 42, 6 days",
    "Technical": "Encapsulation, inheritance, polymorphism and abstraction are the four pillars, for example a class and object. "
                 "Process and thread share memory, atomicity consistency isolation durability, stack lifo fifo push pop.",
    "Programming": "My approach: first reverse the string and compare using a loop, time complexity is O(n), handle the edge case "
                   "of empty input. Use a hashmap, two variables for largest, recursion with a base case.",
    "Behavioural": "In my project the situation was a team conflict. My role was the task of coordinating, the action I took was "
                   "that I discussed it, and the result was that I learned to communicate.",
    "HR": "I did my btech in college, my skills include technology and a project, my goal is to learn and grow with the company.",
}


@pytest.fixture
def pipe(tmp_path):
    return CoachPipeline(db_path=tmp_path / "t.db", llm=LLM("none"))


def run_session(pipe, answer_fn, form=None, plan="Standard (8 questions)"):
    ctx = pipe.prepare(form or FORM, plan)
    assert not ctx["issues"], ctx["issues"]
    results = []
    for q in ctx["plan"]:
        a = answer_fn(q)
        prelim = pipe.first_look(q, a)
        fu = pipe.follow_up(q, a, prelim, ctx["profile"].company)
        ev = pipe.evaluate(q, a, fu, "", ctx["profile"].company)
        pipe.record(ctx["session_id"], q, ev)
        results.append({"q": q, "ev": ev})
    return ctx, results, pipe.finish(ctx, results)


# ---------------- evaluation ----------------
def test_keyword_alternatives_and_boundaries():
    m, miss = keyword_coverage("It is 36 km/h", "10;36;speed|distance")
    assert "36" in m and "10" in miss
    m, _ = keyword_coverage("answer is 100", "10")  # '10' must not match inside '100'
    assert m == []


def test_good_answer_beats_bad_answer():
    spec = "encapsulation;inheritance;polymorphism;abstraction"
    good = rule_scores("Encapsulation hides data, inheritance reuses code, polymorphism allows many forms and "
                       "abstraction hides detail. For example a class Dog.", spec, "Technical")["scores"]
    bad = rule_scores("I don't know", spec, "Technical")["scores"]
    empty = rule_scores("", spec, "Technical")["scores"]
    assert sum(good.values()) > sum(bad.values()) >= sum(empty.values()) == 0
    assert all(0 <= v <= 10 for v in good.values())


def test_hedging_lowers_confidence():
    spec = "stack"
    sure = rule_scores("A stack is lifo and I use it for undo.", spec, "Technical")["scores"]["confidence"]
    unsure = rule_scores("Maybe a stack, I think, not sure, probably lifo.", spec, "Technical")["scores"]["confidence"]
    assert unsure < sure


def test_aptitude_short_numeric_answer_not_penalised():
    s = rule_scores("36 km/h, speed is 10 m/s", "10;36;speed|distance|time", "Aptitude")["scores"]
    assert s["technical_accuracy"] >= 8


# ---------------- agents / pipeline ----------------
def test_profile_validation(pipe):
    ctx = pipe.prepare({**FORM, "name": "", "skills": "", "company": "Nowhere"}, "Quick (5 questions)")
    assert len(ctx["issues"]) == 3
    ctx = pipe.prepare({**FORM, "cgpa": 11}, "Quick (5 questions)")
    assert any("CGPA" in i for i in ctx["issues"])


def test_skills_normalised(pipe):
    ctx = pipe.prepare(FORM, "Quick (5 questions)")
    assert ctx["profile"].skills == ["java", "sql", "python"]


@pytest.mark.parametrize("plan,n", [("Quick (5 questions)", 5), ("Standard (8 questions)", 8), ("Full (12 questions)", 12)])
def test_plan_sizes_and_order(pipe, plan, n):
    ctx = pipe.prepare(FORM, plan)
    cats = [q["category"] for q in ctx["plan"]]
    assert len(ctx["plan"]) == n
    assert cats == sorted(cats, key=config.CATEGORIES.index)
    assert len({q["question"] for q in ctx["plan"]}) == n
    assert all(q["company"] == "TCS" for q in ctx["plan"])


def test_role_filter(pipe):
    ctx = pipe.prepare({**FORM, "role": "Data Analyst"}, "Standard (8 questions)")
    assert all(q["role"] in ("Data Analyst", "Any") for q in ctx["plan"])


def test_full_session_and_report(pipe):
    ctx, results, report = run_session(pipe, lambda q: GOOD[q["category"]])
    assert 0 <= report["overall"] <= 10
    assert set(report["criteria_avg"]) == set(config.CRITERIA)
    assert report["patterns"] and "# Mock Interview Report" in report["markdown"]
    assert report["comparison"] is None  # first session


def test_poor_session_gets_gaps_and_recommendations(pipe):
    _, _, report = run_session(pipe, lambda q: "not sure maybe")
    assert report["overall"] < 4 and report["readiness"] == "Needs focused practice"
    assert report["gaps"] and report["recommendations"] and report["practice"]
    assert any(p["matches_you"] for p in report["patterns"])


def test_progress_tracking_across_sessions(pipe):
    _, _, r1 = run_session(pipe, lambda q: "maybe i think")
    ctx2, _, r2 = run_session(pipe, lambda q: GOOD[q["category"]])
    assert r2["comparison"]["delta"] > 0
    hist = pipe.tracker.history(ctx2["student_id"])
    assert len(hist) == 2 and hist["overall"].iloc[1] > hist["overall"].iloc[0]
    assert len(pipe.tracker.criteria_trend(ctx2["student_id"])) == 2


def test_second_session_avoids_seen_questions_and_targets_weak_area(pipe):
    ctx1, _, _ = run_session(pipe, lambda q: "maybe" if q["category"] == "Aptitude" else GOOD[q["category"]])
    ctx2 = pipe.prepare(FORM, "Standard (8 questions)")
    ids1, ids2 = {q["id"] for q in ctx1["plan"]}, {q["id"] for q in ctx2["plan"]}
    assert len(ids1 & ids2) < len(ids1)
    assert sum(q["category"] == "Aptitude" for q in ctx2["plan"]) == 2  # weak category gets +1


def test_unfinished_sessions_not_counted(pipe):
    ctx = pipe.prepare(FORM, "Quick (5 questions)")
    assert pipe.tracker.history(ctx["student_id"]).empty


def test_archive_validation_errors():
    import pandas as pd
    with pytest.raises(ArchiveError):
        validate_questions(pd.DataFrame({"company": ["x"]}))
    bad = Archive().questions.head(2).copy()
    bad["category"] = "Nonsense"
    with pytest.raises(ArchiveError):
        validate_questions(bad)


def test_pattern_tables():
    a = Archive()
    assert len(a.frequent_questions("TCS", 5)) == 5
    assert a.topic_frequency("Infosys").iloc[0]["times_asked_total"] > 0
    assert set(a.category_mix("Wipro")["category"]) <= set(config.CATEGORIES)


# ---------------- LLM path with a fake OpenAI-compatible server ----------------
class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"{}")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        user = body["messages"][-1]["content"]
        if "Return JSON" in user:
            content = ('<think>hmm</think>Sure! {"technical_accuracy":10,"concept_understanding":10,"problem_solving":10,'
                       '"communication":10,"confidence":10,"feedback":"Excellent answer."}')
        elif "follow-up" in user.lower() or "follow-up" in body["messages"][0]["content"].lower():
            content = "<think>x</think>Why is that approach efficient?"
        else:
            content = "Great effort overall."
        out = json.dumps({"choices": [{"message": {"content": content}}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(out)


@pytest.fixture
def fake_llm(monkeypatch):
    srv = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setitem(config.PROVIDERS, "ollama",
                        {"base": f"http://127.0.0.1:{srv.server_port}/v1", "model": "qwen3:1.7b", "key_env": None})
    yield LLM("ollama")
    srv.shutdown()


def test_llm_helpers():
    assert strip_think("<think>a</think>hi") == "hi"
    assert extract_json('noise {"a": {"b": 1}} tail') == {"a": {"b": 1}}
    assert extract_json("no json") is None


def test_llm_path_blends_scores_and_marks_mode(tmp_path, fake_llm):
    pipe = CoachPipeline(db_path=tmp_path / "l.db", llm=fake_llm)
    assert fake_llm.available(force=True)
    ctx = pipe.prepare(FORM, "Quick (5 questions)")
    q = ctx["plan"][1]
    ev = pipe.evaluate(q, "maybe not sure", "Why is that efficient?", "", "TCS")
    assert ev["mode"] == "llm+rules" and ev["feedback"] == "Excellent answer."
    assert 4 <= ev["scores"]["technical_accuracy"] <= 6  # 50/50 blend of LLM 10 and rules ~0
    fu = pipe.follow_up(q, "some answer", {"technical_accuracy": 8}, "TCS")
    assert fu == "Why is that approach efficient?"


def test_llm_down_falls_back_to_rules(tmp_path, monkeypatch):
    monkeypatch.setitem(config.PROVIDERS, "ollama", {"base": "http://127.0.0.1:9/v1", "model": "x", "key_env": None})
    pipe = CoachPipeline(db_path=tmp_path / "d.db", llm=LLM("ollama"))
    _, _, report = run_session(pipe, lambda q: GOOD[q["category"]])
    assert report["overall"] > 0 and report["summary"]
