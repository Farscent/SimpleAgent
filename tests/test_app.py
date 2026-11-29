from pathlib import Path
from streamlit.testing.v1 import AppTest
from unittest.mock import Mock
import sys
import pymupdf

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_missing_dotenv_keeps_app_and_environment_configuration_working(monkeypatch):
    monkeypatch.setitem(sys.modules, "dotenv", None)
    monkeypatch.setenv("DEFAULT_CITY", "Yogyakarta")
    monkeypatch.setenv("RESTAURANT_PDF_PATH", "data/missing-test.pdf")
    app = AppTest.from_file(APP).run(timeout=30)
    assert not app.exception
    assert app.session_state["page"] == "Home"
    assert app.session_state["bot"].default_city == "Yogyakarta"
    app.radio[0].set_value("AI Assistant").run()
    app.chat_input[0].set_value("hello").run()
    assert not app.exception
    assert app.session_state["messages"][-1]["response"]["intent"] == "greeting"


def test_navigation_suggestion_history_and_reset(monkeypatch):
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)
    monkeypatch.setenv("RESTAURANT_PDF_PATH", "data/missing-test.pdf")
    app = AppTest.from_file(APP).run(timeout=30)
    assert not app.exception
    assert app.session_state["page"] == "Home"
    next(b for b in app.button if b.label == "Start Chatting").click().run()
    assert app.session_state["page"] == "AI Assistant"
    next(b for b in app.button if b.label == "Where is The Daily Dish located?").click().run()
    assert len(app.session_state["messages"]) == 2
    assert "unavailable" in app.session_state["messages"][1]["response"]["text"]
    app.chat_input[0].set_value("hello").run()
    assert len(app.session_state["messages"]) == 4
    app.run()
    assert len(app.session_state["messages"]) == 4
    next(b for b in app.button if b.label == "Clear conversation").click().run()
    assert not app.session_state["messages"]
    assert app.session_state["bot"].memory.recall() == {}
    for page in ["FAQ", "About the Project", "Home"]:
        app.radio[0].set_value(page).run()
        assert not app.exception


def test_two_app_sessions_have_separate_memory():
    first = AppTest.from_file(APP).run(timeout=30)
    second = AppTest.from_file(APP).run(timeout=30)
    first.session_state["bot"].memory.store("last_city", "Jakarta")
    assert second.session_state["bot"].memory.recall("last_city") is None


def test_successful_weather_restaurant_and_context(monkeypatch, tmp_path):
    path = tmp_path / "synthetic.pdf"
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((50, 50), "Q: What are the opening hours?\nA: SYNTHETIC test hours only.\nQ: Where is the restaurant located?\nA: SYNTHETIC fixture. Located in Exampleville.")
        document.save(path)
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-placeholder")
    monkeypatch.setenv("RESTAURANT_PDF_PATH", str(path))
    get = Mock(return_value=Mock(status_code=200, json=lambda: {"name": "New York", "main": {"temp": 20, "humidity": 60}, "dt": 1700000000}))
    monkeypatch.setattr("src.agents.requests.get", get)
    app = AppTest.from_file(APP).run(timeout=30)
    app.radio[0].set_value("AI Assistant").run()
    app.chat_input[0].set_value("weather in New York").run()
    assert not app.exception
    assert [m.label for m in app.metric] == ["Temperature", "Humidity"]
    app.chat_input[0].set_value("How humid is it there?").run()
    assert get.call_args.kwargs["params"]["q"] == "New York"
    assert "Previous retrieved observation" in app.session_state["messages"][-1]["response"]["text"]
    app.chat_input[0].set_value("opening hours").run()
    assert "SYNTHETIC test hours only" in app.session_state["messages"][-1]["response"]["text"]
    assert not app.exception
    next(b for b in app.button if b.label == "Clear conversation").click().run()
    assert not app.session_state["bot"].memory.history
