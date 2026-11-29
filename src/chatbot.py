"""Orchestration is explicit: validate, route, call one agent, remember the turn."""
from .agents import MemoryAgent, WeatherAgent, DailyDishAgent, result
from .query_processor import QueryProcessor, QueryRouter, extract_city


class Chatbot:
    def __init__(self, api_key=None, pdf_path=None, default_city="Jakarta", *, restaurant=None, get=None):
        self.memory = MemoryAgent()
        self.processor = QueryProcessor()
        self.router = QueryRouter()
        self.restaurant = restaurant or DailyDishAgent(pdf_path)
        self.weather = WeatherAgent(api_key, self.memory, get=get)
        self.default_city = default_city

    def clear(self):
        self.memory.clear()

    def answer(self, query):
        if not isinstance(query, str) or not query.strip() or len(query) > 500:
            return result("Please enter a question between 1 and 500 characters.", "QueryRouter", intent="invalid")
        query = query.strip()
        intent = self.router.route(query, self.memory)
        if intent == "weather":
            city, error = extract_city(query, self.memory.recall("last_city"), self.restaurant.restaurant_city, self.default_city)
            response = result(error, "QueryRouter") if error else self.weather.answer(city)
        elif intent == "restaurant":
            response = self.restaurant.answer(query)
            if "matched_question" in response:
                self.memory.store("last_restaurant", response)
        elif intent == "restaurant_followup":
            previous = self.memory.recall("last_restaurant")
            response = result("The FAQ provides this information; I have no additional details: " + previous["text"], "DailyDishAgent", source=previous.get("source"))
        else:
            messages = {
                "greeting": "Hello! Ask me about current weather in a city or The Daily Dish's documented restaurant information.",
                "help": "I retrieve current weather, search a restaurant FAQ, and remember supported follow-ups during this session. Try 'weather in Jakarta' then 'how humid is it there?'. I cannot make bookings or provide forecasts.",
                "ambiguous": "Please ask one specific question: current weather in a city, or a restaurant topic such as hours or reservations.",
                "unsupported_time": "I only retrieve current weather. I cannot provide forecasts or historical weather; previous observations are only readings retrieved during this session.",
                "unsupported": "I can help with current weather and documented restaurant questions. Try 'weather in New York' or 'what are the opening hours?'.",
            }
            response = result(messages[intent], "QueryRouter")
        response.setdefault("processed_query", self.processor.process(query))
        response["intent"] = intent
        self.memory.history.append({"query": query, "response": response})
        return response
