"""Create only the new enhanced lab. Never open the original for writing."""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "notebooks/Building AI Agents from Scratch - Enhanced Multi-Agent System.ipynb"
cells = []


def markdown(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip()))


def code(text):
    cells.append(nbf.v4.new_code_cell(text.strip()))


def lesson(title, overview, motivation, theory, implementation, comparison, demonstration):
    markdown(f"## {title}\n\n**Overview.** {overview}\n\n**Motivation.** {motivation}\n\n**Theoretical background.** {theory}\n\n**Implementation.** {implementation}\n\n**Comparison with the original.** {comparison}\n\n**Demonstration.** {demonstration}")


markdown("""
# Building AI Agents from Scratch — Enhanced Multi-Agent System

A guided Python laboratory extending **Building AI Agents from Scratch with Python**.

Original authors: **Sowmyaa** and **Sathya Priya**. **© Copyright IBM Corporation. All rights reserved.** The untouched original notebook remains the baseline. This separately created engineering extension adds robust reusable implementations, deterministic demonstrations and evaluation. It does not change or imply a license for the original materials. Keep this derived educational notebook private until redistribution permission is established.

The original learning objectives are retained: understand AI agents and multi-agent systems; build a weather agent using an API; retrieve restaurant answers from a PDF; implement memory; and coordinate specialized agents through routing. The new objectives are to distinguish observations from forecasts, reject unsupported questions, isolate sessions and validate behavior with reproducible tests.

No LLM, agent framework, vector database or UI framework is used in this lab. The web application is a separate consumer of the same core modules. Run all cells in order from this repository using `requirements-dev.txt`. The default run requires neither a network connection nor credentials: synthetic data are explicitly labeled and weather is mocked. Real restaurant retrieval additionally requires an authorized text PDF. Do not confuse the synthetic fixture with actual restaurant facts.
""")
lesson("1. AI agents and system architecture",
       "Coordinate agents that perceive a query, use a tool or document, and return evidence.",
       "Specialization makes the system understandable without hiding decisions in a framework.",
       "An agent here is a small task-oriented component, not an autonomous general reasoner. A router is a deterministic policy. Memory supplies state between turns.",
       "User → Chatbot → QueryProcessor / QueryRouter → WeatherAgent or DailyDishAgent → response. WeatherAgent uses OpenWeather HTTPS. DailyDishAgent indexes a PDF. Chatbot and WeatherAgent use a session-owned MemoryAgent.",
       "The baseline architecture remains intact; shared modules replace notebook globals.",
       "Load the same classes used by the application and confirm that the repository root was located.")
code('''from pathlib import Path
import sys
ROOT = Path.cwd().resolve()
if not (ROOT / "src").is_dir() and (ROOT.parent / "src").is_dir():
    ROOT = ROOT.parent
assert (ROOT / "src").is_dir(), "Run this notebook inside the supplied project."
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.agents import MemoryAgent, WeatherAgent, DailyDishAgent, parse_faq
from src.query_processor import QueryProcessor, QueryRouter, extract_city
from src.chatbot import Chatbot
import inspect
import json
print("Shared core modules loaded.")''')
lesson("2. Environment and reproducibility",
       "Use requests, scikit-learn and PyMuPDF for the core laboratory.",
       "Runtime resource downloads and shell-specific commands make clean execution fragile.",
       "Dependency declarations describe the execution environment; mocked external boundaries make experiments repeatable.",
       "Install requirements-dev.txt outside the notebook. Use standard Python tokenization, avoiding unused NLTK downloads. Configuration contains placeholders only. Never print credentials or raw request exceptions.",
       "The original downloads punkt and invokes pip/wget inside cells. This lab has no installation side effects and does not copy its embedded credential.",
       "Display package versions only, without environment variables or secrets.")
code('''from importlib.metadata import version
for package in ("scikit-learn", "requests", "PyMuPDF"):
    print(package, version(package))''')
lesson("3. MemoryAgent: small, isolated contextual memory",
       "Retain key-value context and at most 40 recent turns per Chatbot.",
       "A global dictionary leaks conversation context between users and grows without bounds.",
       "Session state is ephemeral storage. Deep copies prevent accidental mutations by callers. A bounded deque evicts the oldest turns.",
       "store and recall preserve the original API; clear resets all context. Each Chatbot constructs its own MemoryAgent. Weather observations are bounded to 20 city keys.",
       "The original dictionary mechanism is preserved with reset, bounds and ownership.",
       "Store a city, verify another memory is empty, and clear the first. Read the actual class implementation.")
code('''print(inspect.getsource(MemoryAgent))
memory = MemoryAgent()
other = MemoryAgent()
memory.store("last_city", "Jakarta")
assert memory.recall("last_city") == "Jakarta"
assert other.recall("last_city") is None
memory.clear()
assert memory.recall("last_city") is None
print("Isolation and reset verified.")''')
lesson("4. WeatherAgent: reliable current observations",
       "Retrieve temperature and available conditions, humidity, wind and observation time.",
       "Networks and APIs fail; incomplete data should not crash the conversation or disclose credentials.",
       "An HTTP API is an external tool. A timeout bounds waiting. UTC timestamps identify observations. Two readings retrieved in a session are not a historical weather service or a forecast.",
       "Use HTTPS, metric units, fixed connect/read timeouts and explicit status handling. Remember the last successful location and previous reading. Missing optional fields are omitted; missing temperature rejects the response.",
       "Replaces HTTP without timeouts and unchecked fields while preserving session temperature comparison. Redirects are rejected so a key is not forwarded to an unexpected endpoint.",
       "Inspect the implementation and use a mocked JSON response. The displayed weather is synthetic, not live.")
code('''from unittest.mock import Mock
print(inspect.getsource(WeatherAgent))
def mock_weather_get(url, **kwargs):
    return Mock(status_code=200, json=lambda: {
        "name": kwargs["params"]["q"],
        "main": {"temp": 28, "humidity": 75},
        "weather": [{"description": "synthetic clear conditions"}],
        "wind": {"speed": 2}, "dt": 1700000000,
    })
weather_memory = MemoryAgent()
weather = WeatherAgent("laboratory-placeholder", weather_memory, get=mock_weather_get)
print("SYNTHETIC API RESPONSE:", weather.answer("Jakarta")["text"])
print(weather.answer("Jakarta")["text"])''')
lesson("5. Dynamic cities and supported follow-ups",
       "Extract multiword city names and resolve ‘there’ from the last successful request.",
       "The baseline ignores the requested city and always queries New York.",
       "Rule-based slot extraction separates intent (weather) from its parameter (city). Anaphora resolution here handles only a few explicit pronouns, not arbitrary conversational references.",
       "Parse ‘in/for/at <city>’ and ‘How humid is <city>?’. Preserve accents. Default to configured Jakarta when no city/context is supplied. Restaurant-relative queries require an explicit city supported by the loaded location answer; otherwise ask for a named city.",
       "No hardcoded restaurant city is inferred from the original configuration.",
       "Test New York, Yogyakarta, Singapore and a follow-up. Then inspect a missing restaurant-location fallback.")
code('''for query in ["weather in New York?", "temperature in Yogyakarta", "How humid is Singapore today?", "How humid is it there?"]:
    print(query, "→", extract_city(query, previous_city="Jakarta"))
assert extract_city("weather near The Daily Dish")[0] is None
print(extract_city("weather near The Daily Dish")[1])''')
lesson("6. DailyDishAgent: PDF parsing and provenance",
       "Extract text and parse FAQ Q:/A: blocks without inventing document content.",
       "The repository lacks the original FAQ PDF. Its course URL was inaccessible during development, and redistribution permission is unresolved.",
       "A retrieval system needs a trusted corpus. Parsing boundaries must precede whitespace normalization. Scanned PDFs contain images and need OCR, which is outside this lab.",
       "PyMuPDF extracts page text; a regular expression supports numbered and unnumbered FAQ blocks. Reject absent, malformed, encrypted, oversized and empty documents. Keep synthetic examples separate from application data.",
       "Replaces unchecked PyPDF2 extraction with validated loading and helpful missing-source behavior. The actual PDF must still be tested before real restaurant use.",
       "Parse a small explicitly synthetic text, and conditionally load the authorized local PDF if present. This cell never downloads content.")
code('''print(inspect.getsource(parse_faq))
synthetic_text = "Q: Where is the example located?\\nA: Synthetic example only.\\n2. Q: What are example hours?\\nA: Synthetic hours only."
assert len(parse_faq(synthetic_text)) == 2
pdf_path = ROOT / "data/The-Daily-Dish-FAQ.pdf"
real_restaurant = DailyDishAgent(pdf_path)
print(real_restaurant.error or f"Loaded {len(real_restaurant.pairs)} FAQ pairs from the supplied PDF.")
pairs = json.loads((ROOT / "tests/synthetic_faq.json").read_text())
restaurant = DailyDishAgent(pairs=pairs)
print("Remaining deterministic demonstrations use the SYNTHETIC laboratory fixture.")''')
lesson("7. Natural language preprocessing",
       "Normalize case, punctuation, whitespace and selected topic synonyms.",
       "Substring expansion can match unrelated words, while indexing raw questions but normalized queries produces inconsistent vectors.",
       "A vocabulary maps surface forms to features. Canonicalization improves lexical overlap but can erase distinctions if too aggressive: vegan and vegetarian, or takeaway and delivery, must remain distinct.",
       "Use Unicode-aware word tokens and regular expressions with word boundaries. Apply the same processor to the indexed questions and incoming retrieval queries. Extract cities from the original input first.",
       "Replaces one-sided substring expansion with symmetric topic normalization. This is lexical processing, not language understanding.",
       "Show the implementation and compare normalization of a paraphrase and an unrelated substring.")
code('''print(inspect.getsource(QueryProcessor))
processor = QueryProcessor()
for query in ["How do I BOOK?", "Where is the restaurant located?", "somewhere", "vegan options", "vegetarian options"]:
    print(query, "→", processor.process(query))
assert processor.process("somewhere") == "somewhere"''')
lesson("8. Information retrieval with TF-IDF",
       "Convert normalized FAQ questions into weighted lexical vectors.",
       "A numeric representation makes document matching explicit and inspectable.",
       r"Term frequency counts word occurrences. Smoothed inverse document frequency is $idf(t)=\log((1+n)/(1+df(t)))+1$. scikit-learn multiplies TF by IDF and L2-normalizes each vector. Unigrams and bigrams preserve individual terms and short phrases.",
       "Fit one TfidfVectorizer on FAQ questions. Reuse that vocabulary for each query; answers are returned from the matching document pair, never generated.",
       "Retains the baseline vectorizer and ngram range, but indexes normalized questions consistently.",
       "Inspect vocabulary size and vector dimensions using the labeled fixture.")
code('''print("FAQ vector matrix:", restaurant.vectors.shape)
print("Some weighted features:", restaurant.vectorizer.get_feature_names_out()[:15])
assert restaurant.vectors.shape[0] == len(pairs)''')
lesson("9. Cosine similarity, thresholds and rejection",
       "Rank candidate questions and refuse weak or ambiguous matches.",
       "The baseline 0.08 threshold has no reported validation and may accept irrelevant overlap.",
       r"Cosine similarity is $\cos(x,y)=(x\cdot y)/(\|x\|\|y\|)$. TF-IDF nonnegative vectors yield values between 0 and 1, but these are not calibrated probabilities. A rejection threshold trades coverage for precision; a small best-versus-second gap indicates ambiguity.",
       "Use a conservative 0.30 instructional cutoff, 0.06 tie margin, and at least half of informative query tokens present in the fitted vocabulary. Coverage ignores stopwords and generic service verbs such as ‘offer’ to avoid accepting unknown specifics based on boilerplate. Independent restaurant topics request clarification. These heuristics must be reassessed on the real FAQ. No finite lexical guard can guarantee correct relevance.",
       "Retains cosine ranking; adds tie and vocabulary coverage checks. The original answers remain the only possible accepted response text.",
       "Inspect the shared implementation; test a reservation paraphrase, a relevant question, an irrelevant question and a two-topic query.")
code('''print(inspect.getsource(DailyDishAgent))
for query in ["How do I book?", "What are opening hours?", "Who won the world cup?", "location reservation"]:
    response = restaurant.answer(query)
    print(query, "→", response["text"], "score:", round(response["score"], 3))''')
lesson("10. Explainable query routing",
       "Distinguish weather, restaurant, greetings, help, ambiguity, unsupported time periods and unsupported tasks.",
       "Routing every non-weather message to FAQ retrieval can produce irrelevant answers.",
       "A rule-based classifier applies explicit token tests. Ordering matters when several intents overlap; this system requests clarification rather than executing speculative multi-intent queries.",
       "The router checks weather terms and restaurant topics with word boundaries, plus a small whitelist of context follow-ups. Future and historical weather language is refused.",
       "Replaces substring routing and the universal restaurant fallback with explicit outcomes.",
       "Print the implementation and inspect representative routing decisions.")
code('''print(inspect.getsource(QueryRouter))
router = QueryRouter()
for query in ["hello", "help", "weather in Jakarta", "opening hours", "weather and menu", "forecast tomorrow", "write an essay"]:
    print(query, "→", router.route(query, MemoryAgent()))''')
lesson("11. Multi-agent integration and interactive demonstration",
       "Use one orchestrator to connect routing, retrieval, API calls and memory.",
       "Separate components need one consistent entry point for the lab and deployed application.",
       "Orchestration is explicit control flow, not an external framework. Dependency injection lets an experiment replace only the network tool while preserving core behavior.",
       "Chatbot validates a query, routes it, invokes one agent, attaches diagnostics and remembers a bounded turn. clear resets the session. The callable below is interactive without a blocking input loop.",
       "The original terminal loop is replaced with a reusable call; UI code stays outside the notebook.",
       "Execute a conversation and call ask('your question') manually. All restaurant/weather data in this demonstration are synthetic.")
code('''print(inspect.getsource(Chatbot))
lab = Chatbot("laboratory-placeholder", restaurant=restaurant, get=mock_weather_get)
def ask(question):
    response = lab.answer(question)
    print(response["agent"], "→", response["text"])
    return response
for question in ["weather in Jakarta", "How humid is it there?", "How can I book?", "tell me more"]:
    ask(question)
assert lab.memory.recall("last_city") == "Jakarta"
lab.clear()
assert lab.memory.recall("last_city") is None''')
lesson("12. Reliability and safe failure",
       "Keep configuration and tool failures local to the affected capability.",
       "A missing weather credential should not disable a working restaurant document, and an exception URL can disclose a key.",
       "Fault isolation separates independent capabilities. Tests should replace unreliable external systems with controlled failures.",
       "Return actionable messages for missing keys, HTTP errors, timeouts, invalid JSON and missing documents. Never display raw request exceptions or environment values.",
       "Adds validated boundaries and safe messages around the original agent mechanisms.",
       "Simulate a timeout, a missing key and a missing PDF. Verify the fixture still answers restaurant questions.")
code('''import requests
failing_get = Mock(side_effect=requests.Timeout("private request details"))
failed = WeatherAgent("laboratory-placeholder", MemoryAgent(), get=failing_get).answer("Jakarta")
assert "private request details" not in failed["text"]
print(failed["text"])
without_key = Chatbot(restaurant=restaurant)
assert "matched_question" in without_key.answer("opening hours")
print(without_key.answer("weather in Jakarta")["text"])
assert DailyDishAgent(ROOT / "data/not-present.pdf").error''')
lesson("13. Testing and evaluation",
       "Compare actual retrieval outcomes on a manually labeled synthetic fixture.",
       "An improvement claim requires measurements on the same questions. The inaccessible real FAQ prevents a representative restaurant benchmark.",
       "Exact questions check self-consistency; paraphrases assess generalization; irrelevant and ambiguous examples assess rejection. Holdout examples are distinct from the small development set. Threshold selection on a tiny set has high uncertainty.",
       "Reproduce the baseline vectorizer, original query expansion and 0.08 threshold without executing the original notebook. Compare with the enhanced retriever over exact, development and holdout sets. Sweep thresholds on development only. The holdout examples have been inspected while debugging and now serve as regression coverage, not an untouched benchmark. The 0.30 cutoff is a conservative policy choice, not a demonstrated optimum.",
       "The baseline notebook contains no evaluation. This lab records real outputs, including any failures, without claiming general accuracy.",
       "Run the evaluation and list disagreement/failure rows. Run the full pytest suite separately with python -m pytest -q.")
code('''from scripts.evaluate import evaluate, summarize
rows = evaluate()
print(json.dumps(summarize(rows), indent=2))
for row in rows:
    if row["enhanced"] != row["expected"]:
        print("Enhanced failure:", row)
for threshold in (.08, .20, .30, .40, .50):
    print("Development cutoff", threshold, summarize(evaluate(threshold))["development"])''')
markdown("""## 14. Comparison with the original

| Component | Original | Enhanced |
|---|---|---|
| Memory | Global dictionary | Session-owned dictionary, reset, bounded history |
| Weather | Fixed New York, HTTP, unchecked fields | Dynamic cities, HTTPS, timeouts, explicit safe failures |
| Comparison | Earlier temperature without timestamp | Previous retrieved session observation, optional UTC timestamp |
| Documents | Unchecked PDF parsing | Validated Q:/A: loader and clear missing-source state |
| NLP | Substring expansion for queries only | Symmetric token/phrase normalization |
| Retrieval | TF-IDF + cosine, cutoff 0.08 | Same method, 0.30 cutoff, tie and coverage rejection |
| Routing | Weather or restaurant fallback | Explicit greeting/help/ambiguity/unsupported/context rules |
| Validation | No automated suite | Mocks, parser tests, session tests, retrieval comparison |

## 15. Limitations and future improvements

Rules do not understand arbitrary natural language. Weather city parsing supports the demonstrated patterns, not all place-name constructions or automatic geolocation. A user may need a country code. Restaurant-city extraction conservatively supports an explicit city field or ‘located in’ clause in the location answer; other address formats need a reviewed extractor. The real PDF remains unavailable and no restaurant answers or city can be verified. OCR, multilingual retrieval, live reservations, forecasts and persistent memory are not implemented. Synonym normalization and lexical rejection can still produce errors. Expand evaluation using an authorized real corpus and independently labeled examples before selecting production thresholds.

## 16. Conclusion and references

This laboratory demonstrates how specialized Python agents combine external tools, document retrieval and session state through explainable control flow. A response is useful only when its source and limitations remain clear. The separate web application reuses these modules without executing notebook cells.

- Original educational lab: **Sowmyaa; Sathya Priya**, *Building AI Agents from Scratch with Python*. **© Copyright IBM Corporation. All rights reserved.** Attribution retained; redistribution rights unverified.
- [OpenWeather current weather documentation](https://openweathermap.org/current)
- [scikit-learn text feature extraction](https://scikit-learn.org/stable/modules/feature_extraction.html#text-feature-extraction)
- [scikit-learn cosine similarity](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html)
- [PyMuPDF documentation](https://pymupdf.readthedocs.io/)

Original SHA-256 baseline: `0a5596757d250516659a9d58c59b22975c04ffb86d398aecbf4e1936f1bf5899`. Verify it with the supplied integrity check; do not save or reformat the original notebook.
""")

notebook = nbf.v4.new_notebook(cells=cells)
notebook.metadata.kernelspec = {"display_name": "Python 3", "language": "python", "name": "python3"}
TARGET.parent.mkdir(exist_ok=True)
nbf.write(notebook, TARGET)
print("Created enhanced notebook:", TARGET.name, "cells:", len(cells))
