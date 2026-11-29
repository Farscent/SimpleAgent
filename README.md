# The Daily Dish — Intelligent Multi-Agent Assistant

A weather and restaurant assistant built from scratch with Python, natural language preprocessing, TF-IDF retrieval and session memory. Learn the mechanisms behind agents, then use the same code through a four-section Streamlit application. **No LLMs or agent orchestration frameworks.**

**Status:** locally implemented and tested; not publicly deployed. The original restaurant PDF was not supplied and could not be retrieved in this environment. Restaurant answers require an authorized PDF; live weather requires your own new OpenWeather key. The app starts with helpful messages when either is missing. No restaurant information is fabricated.

## Background and objectives

This project extends the IBM lab *Building AI Agents from Scratch with Python* by **Sowmyaa** and **Sathya Priya**. The original introduces dictionary memory, a weather API agent, PDF-based restaurant retrieval and keyword routing. This extension preserves that educational approach while adding reliable boundaries, contextual follow-ups, isolated sessions, a professional web interface, tests and deployment preparation.

The problem is concrete: interpret a question, choose an information source, retrieve supported information and retain enough context for a follow-up. The goal is understandable software engineering rather than an opaque AI framework. The original notebook remains byte-for-byte unchanged, including its authorship and outputs.

## What you can do

- **Home / Getting Started:** introduction, capability cards, four-step guide and Start Chatting action.
- **AI Assistant:** conversation bubbles, interactive suggestions, bounded history, clear action, agent labels, structured weather metrics and optional source diagnostics.
- **FAQ:** application-specific explanations, separate from the restaurant's document.
- **About the Project:** architecture, technical concepts, evolution, limitations and acknowledgments.
- Ask current weather for named cities, then supported follow-ups such as “How humid is it there?”. Compare the latest reading with the previous retrieved observation in this session.
- Retrieve restaurant answers directly from a supplied FAQ PDF using normalized questions, TF-IDF and cosine similarity. Reject weak or ambiguous matches. Clear messages handle absent knowledge.
- Inspect source, processed query, selected agent, routing intent and retrieval score. Cosine similarity is **not a probability**.

## Architecture

```mermaid
flowchart LR
    UI[Streamlit UI] --> C[Chatbot]
    C --> P[QueryProcessor]
    C --> R[QueryRouter]
    R --> W[WeatherAgent]
    R --> D[DailyDishAgent]
    C <--> M[Session MemoryAgent]
    W <--> M
    W --> API[OpenWeather current weather HTTPS]
    D --> PDF[Authorized FAQ PDF]
```

`Chatbot` owns each user's memory and coordinates the agents. `QueryProcessor` normalizes lexical forms; `QueryRouter` applies transparent token rules. `DailyDishAgent` indexes FAQ **questions**, ranks them by cosine similarity and returns the associated **verbatim extracted answer**. Its conservative policy uses a 0.30 cutoff, topic/coverage checks and a 0.06 close-match margin. These heuristics need evaluation on the actual document. `WeatherAgent` calls one current-weather endpoint with timeouts and safe errors; the last successful city and up to 20 city readings remain in session memory. The web chat and memory retain at most 40 recent entries each, and reset together.

This is a coordinated set of specialized components, not an autonomous planner. Query routing and retrieval can be explained line by line.

## Technologies and structure

Python 3.13 · Streamlit · scikit-learn · requests · PyMuPDF · python-dotenv · pytest · Jupyter/nbclient. Runtime dependencies are pinned; no NLTK data downloads are needed.

```text
Building AI Agents from Scratch - Weather Agent Daily Dish.ipynb  # private, untouched
notebooks/
  Building AI Agents from Scratch - Enhanced Multi-Agent System.ipynb
src/
  agents.py                 # memory, weather, PDF parsing and retrieval
  query_processor.py        # normalization, rules and city extraction
  chatbot.py                # session orchestration
app.py                      # four-section Streamlit interface
data/README.md              # how to supply an authorized FAQ PDF
tests/                      # weather mocks, PDF, routing, memory and UI tests
scripts/                    # evaluation, notebook validation, integrity, packaging
.streamlit/config.toml      # theme and runtime defaults
docs/DEPLOYMENT.md          # local + Community Cloud instructions
docs/TEST_REPORT.md         # actual results, failures and outstanding checks
docs/evaluation.json        # reproducible per-query retrieval results
IMPLEMENTATION_PLAN.md
NOTICE.md                   # authorship, credential and licensing constraints
requirements.txt
requirements-dev.txt
.env.example
```

All original repository content was preserved. App code, enhanced notebook, tests, assets/configuration and documentation are new files. The deployed application never executes a notebook.

## Run locally

```bash
python -m venv .venv
# Activate .venv with your platform's standard command, then:
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501. Without configuration, routing/help work and unavailable integrations explain how to enable them.

Copy `.env.example` to `.env` and replace the placeholder using a **new** key:

```dotenv
OPENWEATHER_API_KEY=your_new_private_key
DEFAULT_CITY=Jakarta
RESTAURANT_PDF_PATH=data/The-Daily-Dish-FAQ.pdf
```

Alternatively configure these exact names in Streamlit Secrets. The environment takes precedence. Do not commit `.env` or `.streamlit/secrets.toml`. The credential-like suffix from the project brief is intentionally not used as an environment-variable name.

If `dotenv` is missing, the application still starts using environment variables or Streamlit Secrets. Loading `.env` files requires the **python-dotenv** package: install it with `python -m pip install python-dotenv`, then launch with `python -m streamlit run app.py` so installation and startup use the same Python environment.

Supply a legally usable, text-based PDF at the configured path; see [knowledge-base instructions](data/README.md). The app does not silently use the synthetic test data. Restart the app after changing its configuration or PDF. For restaurant-relative weather, the location answer must contain an explicit supported city clause; otherwise the assistant asks you to name the city. Jakarta is a configurable general-weather default, **not** a claim about the restaurant's location.

## Example conversations

```text
You: What is the weather in New York?
Assistant: Current conditions and available metrics from OpenWeather.
You: How humid is it there?
Assistant: Retrieves current conditions for the last successful weather city.
```

Restaurant examples, subject to the actual PDF: “Where is The Daily Dish located?”, “What are the opening hours?”, “How can I make a reservation?”, “What food do you serve?”, “Are vegetarian options available?”, “Do you provide delivery?”, “What payment methods are accepted?”. Answers absent from the FAQ are rejected; the system does not perform reservations, payments, orders or live availability checks.

## Educational notebooks

The **original** remains at its exact location as a read-only baseline. The **enhanced lab** contains 28 cells (13 executable code cells): objectives, theory, memory, weather, PDF parsing, normalization, TF-IDF, cosine similarity, routing, integration, failure handling, evaluation and comparison. Each meaningful improvement is preceded by Markdown covering overview, motivation, theory, implementation, comparison and demonstration.

The enhanced notebook imports the same modules as the app and displays their implementations with `inspect.getsource`, preventing duplicate agent logic from drifting. It runs top to bottom without network credentials using explicitly labeled synthetic fixtures and weather mocks. Install `requirements-dev.txt` before opening it in Jupyter. `ask('your question')` supports manual interaction without a blocking loop. The actual authorized PDF is loaded conditionally if available.

Both notebooks are excluded from the public deployment archive while course-material redistribution rights remain unresolved. Generated executed outputs stay in ignored `tmp/`.

## Testing and evaluation

```bash
pip install -r requirements-dev.txt
python -m pytest -q
python -m scripts.evaluate
python scripts/validate_notebook.py
python scripts/verify_integrity.py
```

See [actual testing results](docs/TEST_REPORT.md). The original vectorizer/query expansion and 0.08 cutoff are reproduced without executing the original notebook. On the small synthetic fixture, both retrievers match all 7 exact questions; enhanced retrieval correctly handles 8/8 development and 8/8 distinct holdout examples, compared with 3/8 and 2/8 for the reproduced baseline. The holdout set has been inspected during debugging and is now regression coverage, **not an untouched independent benchmark**. These counts do not establish production accuracy or improvement on the original FAQ. Detailed outcomes and threshold sweeps are in [evaluation.json](docs/evaluation.json).

## Deployment

Follow the [step-by-step Community Cloud guide](docs/DEPLOYMENT.md), including repository preparation, dependencies, API setup, secret settings, entry point, smoke tests and troubleshooting.

```bash
python scripts/package_public.py
```

The source allowlist produces `dist/daily-dish-app.zip`, excluding credentials, both notebooks, PDFs and local outputs. Review it, resolve the licensing prerequisites, supply only authorized documents, push the reviewed app files to your GitHub repository and select `app.py` in Streamlit Community Cloud. A live URL will only be reported after actual deployment and verification. No account access, external publication or cloud deployment was performed here.

## Limitations and future work

- English lexical rules support a limited set of intents and city patterns. They can reject valid paraphrases or miss unsupported specifics. Ask one topic at a time; some multi-intent questions receive clarification.
- TF-IDF measures lexical overlap, not full semantic understanding. Similarity thresholds, vocabulary coverage and topic rejection reduce errors but cannot eliminate them.
- Actual restaurant retrieval and its city extraction cannot be verified until the authorized original PDF is supplied. Layouts outside the Q:/A: format and scanned documents require additional work.
- Weather depends on OpenWeather credentials, quota, availability and response fields. No forecasts or historical weather are implemented. Previous session observations can repeat the same API timestamp and should not be interpreted as a measured trend.
- Session memory is transient and bounded. No user database, persistent conversation tracking or cross-session memory is implemented. Application history is not written to disk; hosting infrastructure may retain operational logs.
- Fresh dependency installation, live API behavior and deployed browser behavior require network/account access beyond the completed local checks.

Reasonable next steps are a larger independently labeled real-FAQ evaluation, document-specific parser validation, broader supported language patterns, accessibility checks in real browsers and a reviewed deployment. These are future work, not shipped capabilities.

## Attribution, licensing and security

Original authors: **Sowmyaa** and **Sathya Priya**. **© Copyright IBM Corporation. All rights reserved.** The independent extension contributes reusable modules, robust agent handling, educational demonstrations, web UX, tests and deployment utilities. Original attribution is retained in both the enhanced lab and About page. IBM redistribution permission has not been established; do not infer permission from the course asset's public URL.

**The original contains a hardcoded credential. Revoke/regenerate it before any publication.** It has not been copied into new files. If it was tracked in another Git repository, historical copies remain exposed even after deleting the current value; history remediation needs a separate authorized plan. This workspace initially had no Git repository.

No license for your new contributions has been selected on your behalf. **PyMuPDF has AGPL/commercial licensing**, which must be resolved for public hosting/distribution alongside document permissions. See [NOTICE.md](NOTICE.md) for details and third-party acknowledgments.

Original SHA-256 before and after development:

```text
0a5596757d250516659a9d58c59b22975c04ffb86d398aecbf4e1936f1bf5899
```
