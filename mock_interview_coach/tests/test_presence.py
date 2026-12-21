import sqlite3

from agents.base import Trace
from agents.presence import PresenceAgent, count_fillers, filler_score, pace_score
from db import Database

TEXT = " ".join(["stack is a linear data structure that follows last in first out order"] * 3)


def agent():
    return PresenceAgent(None, Trace())


def test_fillers_and_scales():
    assert count_fillers("um I like python and like basically you know it is actually good") == 5
    assert count_fillers("I like Java") == 0
    assert pace_score(130) == 10 and pace_score(220) < 6 and pace_score(60) < 7
    assert filler_score(1) == 10 and filler_score(10) == 0


def test_typed_answers_have_no_delivery():
    assert agent().analyze([{"spoken": False, "transcript": "typed"}]) is None


def test_good_delivery():
    r = agent().analyze([{"spoken": True, "transcript": TEXT, "duration": 20}])
    assert r["wpm"] == round(r["words"] * 3) and r["score"] > 8 and not r["tips"]


def test_bad_delivery_gives_tips():
    r = agent().analyze([{"spoken": True, "transcript": "um " * 20 + TEXT, "duration": 9}])
    joined = " ".join(r["tips"]).lower()
    assert r["score"] < 5 and "fast" in joined and "filler" in joined


def test_too_short_to_score():
    r = agent().analyze([{"spoken": True, "transcript": "yes", "duration": 2}])
    assert r["score"] is None


def test_summary():
    a = agent()
    r = a.analyze([{"spoken": True, "transcript": TEXT, "duration": 20}])
    s = a.summary([r, None, r])
    assert s["answers"] == 2 and s["wpm"] == r["wpm"] and a.summary([None]) is None


def test_db_migration_and_presence_roundtrip(tmp_path):
    path = tmp_path / "old.db"
    c = sqlite3.connect(path)   # an old database without the new columns
    c.executescript("""CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT UNIQUE, branch TEXT, skills TEXT, created_at TEXT);
    CREATE TABLE sessions (id INTEGER PRIMARY KEY, student_id INTEGER, company TEXT, role TEXT, started_at TEXT, finished_at TEXT, overall REAL, mode TEXT);
    CREATE TABLE answers (id INTEGER PRIMARY KEY, session_id INTEGER, question_id TEXT, category TEXT, topic TEXT, question TEXT,
      answer TEXT, follow_up TEXT, follow_up_answer TEXT, technical_accuracy REAL, concept_understanding REAL, problem_solving REAL,
      communication REAL, confidence REAL, overall REAL, missing TEXT, feedback TEXT);""")
    c.commit(); c.close()
    db = Database(path)
    sid = db.upsert_student("A"); ses = db.start_session(sid, "TCS", "SE", "rules")
    q = {"id": "q1", "category": "HR", "topic": "t", "question": "?"}
    ev = {"scores": dict(technical_accuracy=5, concept_understanding=5, problem_solving=5, communication=5, confidence=5),
          "overall": 5, "presence": {"score": 7.5, "wpm": 120}}
    db.save_answer(ses, q, ev); db.finish_session(ses, 5)
    assert db.session_answers(ses)["presence"].iloc[0] == 7.5
    assert db.student_sessions(sid)["presence"].iloc[0] == 7.5
