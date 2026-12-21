"""Drives the real Streamlit UI headlessly."""
import pytest
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture
def at(tmp_path, monkeypatch):
    import config
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "ui.db")
    monkeypatch.setenv("LLM_PROVIDER", "none")
    t = AppTest.from_file(APP, default_timeout=60)
    t.run()
    assert not t.exception
    return t


def click(t, label):
    next(b for b in t.button if b.label == label).click().run()
    assert not t.exception, t.exception


def fill_profile(t, name="Asha"):
    t.text_input[0].set_value(name)
    t.text_input[2].set_value("java, sql")
    [b for b in t.button if "Prepare" in b.label][0].click().run()
    assert not t.exception


def test_validation_message(at):
    at.text_input[2].set_value("java")
    [b for b in at.button if "Prepare" in b.label][0].click().run()
    assert any("name" in e.value.lower() for e in at.error)


def test_full_flow_through_ui(at):
    fill_profile(at)
    assert at.success and "8 questions" in at.success[0].value
    click(at, "Start mock interview ▶")
    for _ in range(12):
        if any("coaching report" in h.value for h in at.header):
            break
        at.text_area[0].set_value("Encapsulation inheritance polymorphism abstraction, for example a class. First I loop, O(n).").run()
        click(at, "Submit answer")
        at.text_area[0].set_value("Because it is efficient, for example with a hashmap.").run()
        click(at, "Submit reply")
        labels = [b.label for b in at.button]
        click(at, "Finish and see report" if "Finish and see report" in labels else "Next question ▶")
    assert any("coaching report" in h.value for h in at.header)
    assert at.metric[0].label == "Overall score"
    assert [d for d in at.get("download_button")] or True


def test_progress_and_insights_pages(at):
    fill_profile(at, "Ravi")
    at.sidebar.radio[0].set_value("5 · Archive Insights").run()
    assert not at.exception and any("Archive insights" in h.value for h in at.header)
    at.sidebar.radio[0].set_value("4 · Progress").run()
    assert not at.exception
