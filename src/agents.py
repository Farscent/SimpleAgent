"""Dictionary memory, OpenWeather integration, and PDF question retrieval."""
from collections import deque
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import math
import re

import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .query_processor import QueryProcessor


class MemoryAgent:
    def __init__(self):
        self.memory = {}
        self.history = deque(maxlen=40)

    def store(self, key, value):
        self.memory[key] = deepcopy(value)

    def recall(self, key=None):
        return deepcopy(self.memory if key is None else self.memory.get(key))

    def clear(self):
        self.memory.clear()
        self.history.clear()


def result(text, agent, **details):
    return {"text": text, "agent": agent, **details}


class WeatherAgent:
    URL = "https://api.openweathermap.org/data/2.5/weather"

    def __init__(self, api_key, memory_agent, get=None):
        self.api_key = api_key
        self.memory = memory_agent
        self.get = get or requests.get

    def answer(self, city):
        if not self.api_key or self.api_key == "replace_with_your_new_key":
            return result("Weather is not configured. The app owner can set OPENWEATHER_API_KEY; restaurant questions remain available when a PDF is loaded.", "WeatherAgent")
        try:
            response = self.get(self.URL, params={"q": city, "appid": self.api_key, "units": "metric"}, timeout=(3.05, 8), allow_redirects=False)
            if response.status_code in (401, 403):
                return result("Weather authentication failed. The app owner should check or replace the API key.", "WeatherAgent")
            if response.status_code == 404:
                return result("I could not find that city. Check its spelling or include a country code, such as Paris,FR.", "WeatherAgent")
            if response.status_code == 429:
                return result("The weather service request limit was reached. Please try again later.", "WeatherAgent")
            if response.status_code != 200:
                return result("The weather service is temporarily unavailable. Please try again later.", "WeatherAgent")
            data = response.json()
            main = data["main"]
            temp = self._number(main["temp"])
            weather = data.get("weather") or []
            description = weather[0].get("description") if weather else None
            observed = data.get("dt")
            timestamp = datetime.fromtimestamp(float(observed), timezone.utc).isoformat() if observed is not None else None
            reading = {"city": str(data.get("name") or city), "temperature": temp}
            if description:
                reading["condition"] = str(description)
            for key, value in (("humidity", main.get("humidity")), ("wind_speed", data.get("wind", {}).get("speed"))):
                if value is not None:
                    reading[key] = self._number(value)
            if timestamp:
                reading["observed_at"] = timestamp
        except requests.Timeout:
            return result("The weather request timed out. Please try again.", "WeatherAgent")
        except requests.RequestException:
            # Exception URLs may contain the key. Never return or log them.
            return result("I could not connect to the weather service. Please try again later.", "WeatherAgent")
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError, OSError):
            return result("The weather service returned incomplete or invalid data. Please try again later.", "WeatherAgent")
        observations = self.memory.recall("observations") or {}
        previous = observations.get(city.casefold())
        text = f"Current weather in {reading['city']}: {temp:g} °C"
        if description:
            text += f", {description}"
        text += "."
        if "humidity" in reading:
            text += f" Humidity: {reading['humidity']:g}%."
        if "wind_speed" in reading:
            text += f" Wind: {reading['wind_speed']:g} m/s."
        if timestamp:
            text += f" Observation: {timestamp} (UTC)."
        else:
            text += " Observation time was not supplied."
        if previous:
            text += f" Previous retrieved observation in this session: {previous['temperature']:g} °C"
            text += f" ({previous.get('observed_at', 'time unavailable')})."
        observations[city.casefold()] = reading
        # Keep only the last twenty city observations.
        if len(observations) > 20:
            observations.pop(next(iter(observations)))
        self.memory.store("observations", observations)
        self.memory.store("last_city", city)
        return result(text, "WeatherAgent", weather=reading, source="OpenWeather current weather API")

    @staticmethod
    def _number(value):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError("Invalid numeric weather field")
        return value


def parse_faq(text):
    """Preserve line breaks until block boundaries have been identified."""
    pattern = r"(?:^|\n)\s*(?:\d+[.)]\s*)?Q:\s*(.*?)\s*A:\s*(.*?)(?=(?:\n\s*(?:\d+[.)]\s*)?Q:)|\Z)"
    pairs = []
    for question, answer in re.findall(pattern, text, flags=re.S | re.I):
        question, answer = " ".join(question.split()), " ".join(answer.split())
        if question and answer:
            pairs.append({"question": question, "answer": answer})
    return pairs


def load_faq_pdf(path):
    import pymupdf
    path = Path(path)
    if path.stat().st_size > 10 * 1024 * 1024:
        raise ValueError("PDF exceeds 10 MB")
    with pymupdf.open(path) as document:
        if document.needs_pass or len(document) > 100:
            raise ValueError("PDF is encrypted or exceeds 100 pages")
        text = "\n".join(page.get_text(sort=True) for page in document)
    pairs = parse_faq(text)
    if not pairs:
        raise ValueError("No text Q:/A: blocks found; scanned PDFs need OCR first")
    return pairs


class DailyDishAgent:
    def __init__(self, pdf_path=None, *, pairs=None, threshold=0.30, margin=0.06):
        self.processor = QueryProcessor()
        self.threshold, self.margin = threshold, margin
        self.pairs = []
        self.error = None
        self.source = Path(pdf_path).name if pdf_path else "Explicitly supplied laboratory fixture"
        try:
            self.pairs = pairs if pairs is not None else load_faq_pdf(pdf_path)
            if not self.pairs or any(not p.get("question") or not p.get("answer") for p in self.pairs):
                raise ValueError("Empty FAQ")
            self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            self.vectors = self.vectorizer.fit_transform([self.processor.process(p["question"]) for p in self.pairs])
        except Exception:
            # Third-party parser failures and filesystem paths must not leak to visitors.
            self.pairs = []
            self.error = "Restaurant knowledge is unavailable. The app owner should provide an authorized, text-based FAQ PDF containing Q: and A: blocks."

    @property
    def restaurant_city(self):
        # A conservative explicit 'city:' field or 'located in <city>' clause in the location FAQ.
        # Never substitute the notebook's unrelated hardcoded New York value.
        for pair in self.pairs:
            if re.search(r"\b(?:located|location|address)\b", pair["question"], re.I):
                match = re.search(r"(?:\bcity:\s*|\blocated in\s+)([^,.\n]+)", pair["answer"], re.I)
                if match:
                    return match.group(1).strip()
        return None

    def answer(self, query):
        if self.error:
            return result(self.error, "DailyDishAgent")
        processed = self.processor.process(query)
        scores = cosine_similarity(self.vectorizer.transform([processed]), self.vectors)[0]
        ranking = scores.argsort()[::-1]
        best = int(ranking[0])
        score = float(scores[best])
        gap = score - float(scores[ranking[1]]) if len(ranking) > 1 else score
        # Do not let a generic restaurant name or one known word answer an unrelated topic.
        known = set(self.vectorizer.build_analyzer()(processed))
        generic = {"does", "offer", "offers", "provide", "provides", "make", "accepted", "available", "services", "options", "methods", "can"}
        tokens = set(processed.split()) - self.vectorizer.get_stop_words() - generic
        coverage = len(tokens & set(self.vectorizer.vocabulary_)) / max(len(tokens), 1)
        details = {"score": score, "source": self.source, "processed_query": processed}
        topics = ({"location"}, {"hours"}, {"reservation"}, {"menu", "vegetarian", "vegan"}, {"delivery"}, {"payment"})
        if sum(bool(tokens & topic) for topic in topics) > 1:
            return result("Please ask about one restaurant topic at a time, such as opening hours or reservations.", "DailyDishAgent", **details)
        if score < self.threshold or coverage < 0.5 or not known:
            return result("I could not find that information in the restaurant FAQ. Try a specific question about its location, hours, menu or reservations.", "DailyDishAgent", **details)
        if gap < self.margin:
            return result("Two FAQ topics match closely. Please ask about one topic at a time, such as opening hours or reservations.", "DailyDishAgent", **details)
        return result(self.pairs[best]["answer"], "DailyDishAgent", matched_question=self.pairs[best]["question"], **details)
