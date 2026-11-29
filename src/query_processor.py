"""Token-based normalization, transparent intent rules, and conservative city parsing."""
import re
import unicodedata


class QueryProcessor:
    GROUPS = (
        (r"\b(?:located|location|address|where)\b", "location"),
        (r"\b(?:reserve|reservation|reservations|booking|book)\b", "reservation"),
        (r"\b(?:opening|open|closing|close|hours)\b", "hours"),
        (r"\b(?:menu|food|dishes|cuisine|serve|serves)\b", "menu"),
        (r"\b(?:vegetarian|meatless)\b", "vegetarian"),
        (r"\b(?:deliver|delivery)\b", "delivery"),
        (r"\b(?:pay|payment|payments|cards|card)\b", "payment"),
    )

    def normalize(self, query):
        text = unicodedata.normalize("NFKC", query).casefold()
        return " ".join(re.findall(r"[^\W_]+", text))

    def process(self, query):
        text = self.normalize(query)
        text = re.sub(r"\b(?:the daily dish|restaurant)\b", " ", text)
        for pattern, replacement in self.GROUPS:
            text = re.sub(pattern, replacement, text)
        return " ".join(text.split())


class QueryRouter:
    WEATHER = set("weather rain raining rainy temperature hot cold humidity humid wind windy conditions".split())
    RESTAURANT = set("restaurant menu reservation reservations reserve book booking located location address opening open closing close hours food dishes cuisine serve serves vegetarian vegan delivery takeaway payment pay parking wifi allergies gluten pets catering".split())

    def route(self, query, memory):
        q = QueryProcessor().normalize(query)
        words = set(q.split())
        if words & {"forecast", "tomorrow", "yesterday", "historical"} or re.search(r"\b(?:next week|last week|next month|last month)\b", q):
            return "unsupported_time"
        weather = bool(words & self.WEATHER)
        # Mentioning the restaurant as a weather location is not a second intent.
        restaurant = bool(words & (self.RESTAURANT - {"restaurant", "location", "located"}))
        if weather and restaurant:
            return "ambiguous"
        if weather:
            return "weather"
        if q in {"hi", "hello", "hey", "good morning", "good evening"}:
            return "greeting"
        if q in {"help", "what can you do", "how does this work", "what are your capabilities"}:
            return "help"
        if q in {"what about there", "and there", "how about there"}:
            return "weather" if memory.recall("last_city") else "ambiguous"
        if q in {"tell me more", "more details", "what about it"}:
            return "restaurant_followup" if memory.recall("last_restaurant") else "ambiguous"
        if words & self.RESTAURANT or "daily dish" in q:
            return "restaurant"
        return "unsupported"


def extract_city(query, previous_city=None, restaurant_city=None, default_city="Jakarta"):
    """Return (city, error). Preserve accents and multiword names; no geocoding guesses."""
    q = query.strip().rstrip("?.!")
    if re.search(r"\b(?:near|at)\s+(?:the\s+)?(?:daily dish|restaurant)\b", q, re.I):
        return (restaurant_city, None) if restaurant_city else (None, "The restaurant city is not available in the loaded FAQ. Ask about a named city instead.")
    match = re.search(r"\b(?:in|for|at)\s+(.+)$", q, re.I)
    if match:
        city = re.sub(r"\s+(?:today|right now|now|currently)$", "", match.group(1), flags=re.I).strip()
        if city.casefold() not in {"there", "it", "here"}:
            if len(city) > 80 or not re.fullmatch(r"[^\W\d_][^\d_!?;:/\\]*", city, re.UNICODE):
                return None, "Please use a city name, for example: weather in New York."
            return city, None
    # Support the prompt's 'How humid is Singapore today?' form.
    match = re.search(r"\b(?:humid|hot|cold|windy)\s+is\s+(.+?)(?:\s+today)?$", q, re.I)
    if match and match.group(1).lower() not in {"it", "it there", "there"}:
        return extract_city("weather in " + match.group(1), default_city=default_city)
    if re.search(r"\bthere\b", q, re.I):
        return (previous_city, None) if previous_city else (None, "Which city do you mean? Try: weather in Jakarta.")
    return previous_city or default_city, None
