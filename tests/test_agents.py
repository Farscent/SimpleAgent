from pathlib import Path
from unittest.mock import Mock
import pytest
import requests
import pymupdf

from src.agents import MemoryAgent, WeatherAgent, DailyDishAgent, load_faq_pdf, parse_faq
from src.chatbot import Chatbot
from src.query_processor import QueryProcessor, QueryRouter, extract_city


def payload(**changes):
    return {"name": "Jakarta", "main": {"temp": 29, "humidity": 80}, "weather": [{"description": "light rain"}], "wind": {"speed": 3}, "dt": 1700000000, **changes}


def test_memory_isolation_reset_and_copy():
    a, b = MemoryAgent(), MemoryAgent()
    a.store("x", {"a": 1})
    value = a.recall("x")
    value["a"] = 9
    assert a.recall("x") == {"a": 1}
    assert b.recall("x") is None
    for i in range(60):
        a.history.append(i)
    assert len(a.history) == 40
    a.clear()
    assert a.recall() == {} and not a.history


@pytest.mark.parametrize("city", ["Jakarta", "New York", "Yogyakarta", "Singapore", "São Paulo", "Paris,FR"])
def test_weather_valid_city(city):
    get = Mock(return_value=Mock(status_code=200, json=lambda: payload(name=city)))
    agent = WeatherAgent("test-placeholder", MemoryAgent(), get=get)
    answer = agent.answer(city)
    assert answer["weather"]["city"] == city
    assert answer["weather"]["humidity"] == 80
    assert get.call_args.kwargs["timeout"] == (3.05, 8)
    assert get.call_args.args[0].startswith("https://")
    assert get.call_args.kwargs["allow_redirects"] is False


@pytest.mark.parametrize("status,expected", [(401,"authentication"), (403,"authentication"), (404,"find that city"), (429,"limit"), (500,"unavailable"), (302,"unavailable")])
def test_weather_api_errors(status, expected):
    a = WeatherAgent("test-placeholder", MemoryAgent(), get=Mock(return_value=Mock(status_code=status)))
    assert expected in a.answer("Bad city")["text"]
    assert a.memory.recall("last_city") is None


@pytest.mark.parametrize("exception,expected", [(requests.Timeout("secret-in-url"), "timed out"), (requests.ConnectionError("secret-in-url"), "connect")])
def test_weather_network_failure(exception, expected):
    a = WeatherAgent("test-placeholder", MemoryAgent(), get=Mock(side_effect=exception))
    answer = a.answer("Jakarta")
    assert expected in answer["text"]
    assert "secret-in-url" not in str(answer)


def test_missing_key_does_not_call_api():
    get = Mock()
    answer = WeatherAgent(None, MemoryAgent(), get=get).answer("Jakarta")
    assert "not configured" in answer["text"]
    get.assert_not_called()


@pytest.mark.parametrize("data", [{}, {"main": {}}, payload(main={"temp": None}), payload(main={"temp": float("nan")}), payload(dt="bad"), [], payload(weather=[{}], main={"temp": "30"})])
def test_malformed_weather(data):
    a = WeatherAgent("test-placeholder", MemoryAgent(), get=Mock(return_value=Mock(status_code=200, json=lambda: data)))
    assert "invalid data" in a.answer("Jakarta")["text"]


def test_weather_json_failure_and_optional_fields():
    a = WeatherAgent("test-placeholder", MemoryAgent(), get=Mock(return_value=Mock(status_code=200, json=Mock(side_effect=ValueError()))))
    assert "invalid data" in a.answer("Jakarta")["text"]
    a.get = Mock(return_value=Mock(status_code=200, json=lambda: {"main": {"temp": 20}}))
    r = a.answer("Jakarta")
    assert set(r["weather"]) == {"city", "temperature"}
    assert "Observation time was not supplied" in r["text"]


def test_context_previous_observations_and_clear(restaurant):
    get = Mock(return_value=Mock(status_code=200, json=lambda: payload()))
    a = Chatbot("test-placeholder", restaurant=restaurant, get=get)
    b = Chatbot("test-placeholder", restaurant=restaurant, get=get)
    a.answer("weather in Jakarta")
    r = a.answer("How humid is it there?")
    assert get.call_args.kwargs["params"]["q"] == "Jakarta"
    assert "Previous retrieved observation" in r["text"]
    assert "Which city" in b.answer("How humid is it there?")["text"]
    a.clear()
    assert "Which city" in a.answer("How humid is it there?")["text"]


@pytest.mark.parametrize("query,expected", [
    ("weather in New York?", "New York"), ("temperature in Yogyakarta", "Yogyakarta"),
    ("How humid is Singapore today?", "Singapore"), ("How humid is Jakarta?", "Jakarta"),
    ("Is it raining in Jakarta?", "Jakarta"), ("weather in São Paulo", "São Paulo"),
    ("weather in Paris,FR", "Paris,FR"), ("weather", "Jakarta"), ("Is it raining?", "Jakarta"),
])
def test_city_extraction(query, expected):
    assert extract_city(query)[0] == expected


def test_restaurant_city_and_input(restaurant):
    assert restaurant.restaurant_city == "Exampleville"
    assert extract_city("weather near The Daily Dish", restaurant_city=restaurant.restaurant_city)[0] == "Exampleville"
    assert extract_city("weather near the restaurant")[0] is None
    assert extract_city("weather in <script>123")[0] is None


@pytest.mark.parametrize("query,intent", [
    ("weather in New York", "weather"), ("How humid is Singapore today?", "weather"),
    ("What are opening hours?", "restaurant"), ("Where is The Daily Dish located?", "restaurant"),
    ("hello", "greeting"), ("help", "help"), ("what can you do?", "help"),
    ("write an essay", "unsupported"), ("What about there?", "ambiguous"),
    ("weather and opening hours", "ambiguous"), ("forecast tomorrow", "unsupported_time"),
    ("hot menu dishes", "ambiguous"), ("hotels in Paris", "unsupported"),
    ("What time do you open?", "restaurant"), ("weather near The Daily Dish", "weather"),
])
def test_router(query, intent):
    assert QueryRouter().route(query, MemoryAgent()) == intent


def test_normalization_is_token_based():
    p = QueryProcessor()
    assert p.process("  WHERE is THE DAILY DISH located?? ") == "location is location"
    assert p.process("somewhere") == "somewhere"
    assert p.process("vegan") != p.process("vegetarian")
    assert p.process("takeaway") != p.process("delivery")


def test_pdf_parser_variants():
    pairs = parse_faq("Title\n1. Q: Where?\nA: A multi\nline answer.\n2. Q: When? A: Today.\nQ: Why? A: Because.")
    assert len(pairs) == 3
    assert pairs[0]["answer"] == "A multi line answer."
    assert parse_faq("No structured knowledge") == []


def write_pdf(path, text):
    with pymupdf.open() as doc:
        p = doc.new_page()
        p.insert_text((50, 50), text)
        doc.save(path)


def test_real_pdf_extraction(tmp_path):
    path = tmp_path / "faq.pdf"
    write_pdf(path, "Q: Where is the restaurant located?\nA: Synthetic fixture. Located in Exampleville.\nQ: What are opening hours?\nA: Synthetic hours only.")
    assert len(load_faq_pdf(path)) == 2
    assert DailyDishAgent(path).answer("Where is the restaurant located?")["matched_question"]


@pytest.mark.parametrize("kind", ["missing", "invalid", "empty", "blank"])
def test_missing_invalid_pdf(tmp_path, kind):
    path = tmp_path / "faq.pdf"
    if kind == "invalid":
        path.write_bytes(b"not a pdf")
    elif kind in ("empty", "blank"):
        write_pdf(path, "No FAQ content" if kind == "empty" else "")
    agent = DailyDishAgent(path)
    assert "unavailable" in agent.answer("opening hours")["text"]


def test_empty_vocabulary_and_missing_pairs():
    assert DailyDishAgent(pairs=[]).error
    assert DailyDishAgent(pairs=[{"question": "the and", "answer": "x"}]).error


def test_original_questions_and_paraphrases(restaurant, pairs):
    for pair in pairs:
        r = restaurant.answer(pair["question"])
        assert r["text"] == pair["answer"]
        assert r["score"] >= .30
    assert restaurant.answer("How do I book?")["text"] == pairs[2]["answer"]
    assert restaurant.answer("What time do you open?")["text"] == pairs[1]["answer"]
    assert restaurant.answer("What cuisine do you serve?")["text"] == pairs[3]["answer"]


@pytest.mark.parametrize("query", ["Who won the world cup?", "What is the restaurant's bitcoin price?", "Does it offer vegan sushi?", "What is the chef's salary?", "", "menu for quantum physics"])
def test_unsupported_retrieval(restaurant, query):
    assert "matched_question" not in restaurant.answer(query)


def test_ambiguous_and_threshold(restaurant):
    assert "matched_question" not in restaurant.answer("location reservation")
    restaurant.threshold = 1.01
    assert "matched_question" not in restaurant.answer("opening hours")


def test_not_configured_weather_keeps_restaurant_working(restaurant):
    bot = Chatbot(restaurant=restaurant)
    assert "not configured" in bot.answer("weather in Jakarta")["text"]
    assert "matched_question" in bot.answer("opening hours")
    assert "no additional details" in bot.answer("tell me more")["text"]
    assert bot.answer("x" * 501)["intent"] == "invalid"
    assert bot.answer("")["intent"] == "invalid"
