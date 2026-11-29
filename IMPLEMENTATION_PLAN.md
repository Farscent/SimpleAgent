# Implementation plan

## Baseline assessment — 29 November 2026

The complete repository initially contains one 37,453-byte notebook and no Git repository, license file, PDF, tests, configuration, or application. All 42 notebook cells have been inspected as JSON without executing or saving the notebook. Authors: **Sowmyaa** and **Sathya Priya**; notice: **© Copyright IBM Corporation. All rights reserved.** Redistribution permission is not established.

Original: `Building AI Agents from Scratch - Weather Agent Daily Dish.ipynb`

SHA-256: `0a5596757d250516659a9d58c59b22975c04ffb86d398aecbf4e1936f1bf5899`

### Existing behavior and reusable concepts

- MemoryAgent wraps a dictionary with store/recall. Reuse the mechanism, add reset and bounded session history.
- WeatherAgent calls OpenWeather current weather, stores the previous temperature per city, and compares observations. Reuse that behavior with timestamps and explicit session semantics.
- DailyDishAgent indexes FAQ questions using scikit-learn TF-IDF unigrams/bigrams and cosine similarity, accepting scores >=0.08. Preserve this retrieval method; similarity is lexical, not semantic understanding or probability.
- QueryProcessor lowercases, strips punctuation, and appends synonyms using substring matching. Apply token/phrase normalization consistently to questions and queries instead.
- PDF extraction uses PyPDF2 and a numbered Q:/A: regular expression. Support numbered and unnumbered Q:/A: blocks and validate malformed/empty documents.
- Router tests weather substrings and otherwise sends everything to the restaurant. The orchestrator ignores query locations and always sends New York to weather.
- The blocking input loop and global agents are suitable for a terminal exercise, not isolated web sessions.

### Problems, security, and missing inputs

1. A hardcoded API credential is present. It must be revoked/regenerated. Never copy it to new files. Keep the original untouched and excluded from public packaging. No local Git history exists to assess; if previously published elsewhere, deleting the current copy would not remove historical exposure.
2. Weather uses HTTP, no timeout, no connection exception handling, unchecked JSON fields, and a generic status fallback. No forecast/historical API exists.
3. Memory is global, unbounded, and lacks reset; contextual humidity/city follow-ups are not implemented.
4. PDF and provenance/license are missing. Notebook cell 14 supplies a public IBM course asset URL, but retrieval failed in this environment (network permission denied; the connected web reader also could not access it). Do not invent its answers or restaurant city.
5. PDF parse failures, empty vocabularies, irrelevant queries and close retrieval ties need explicit behavior. A 0.08 cutoff has no evaluation evidence.
6. NLTK punkt is downloaded but not used by the shown query preprocessing; remove this runtime download requirement.

## Proposed architecture

Streamlit session → Chatbot → QueryRouter / QueryProcessor → WeatherAgent or DailyDishAgent → structured response. Each Chatbot owns a MemoryAgent; weather uses HTTPS OpenWeather current conditions; restaurant uses a locally supplied, authorized PDF. The notebook imports and demonstrates these same small modules, with no UI/deployment dependencies in its cells.

Use `src/agents.py`, `src/query_processor.py`, `src/chatbot.py`, `app.py`, `notebooks/`, `tests/`, `data/`, `.streamlit/`, `scripts/` and `docs/`. Keep the original at its exact path. An allowlist packaging script will exclude all original/derived course materials, secrets, and PDFs by default.

## Essential improvements and roadmap

1. **Assessment:** record integrity, security, provenance and this plan before implementation.
2. **Educational lab:** create guided Markdown explanations and deterministic examples; build its demonstrations against the shared core. Retain the baseline objectives and attribution, clearly label synthetic test data, use no invented restaurant facts.
3. **Core:** bounded dictionary memory, input validation, explainable routing, city extraction, reliable HTTPS requests, timestamped observations, safe PDF loading, normalized TF-IDF retrieval and rejection thresholds. Multi-intent requests receive clarification rather than speculative combined answers.
4. **UI:** Home first, Assistant with suggestions/history/reset and optional diagnostics, application FAQ, About with architecture and accurate limitations. Use native accessible Streamlit controls and responsive columns.
5. **Validation:** deterministic mocked weather, parser/retrieval tests, router/context/isolation tests, Streamlit AppTest, top-to-bottom notebook execution and hash verification. Report actual evaluation over a labeled **synthetic fixture** separately from any future original-PDF evaluation; compare the original vectorizer/query normalization at 0.08 on the same examples.
6. **Delivery:** README, deployment guide, dependency pins, secret examples, safe packaging, actual test report. Verify live deployment only if access and redistribution rights exist. Otherwise document exact remaining steps.

## Evaluation and testing strategy

Use pytest and requests mocks, never live credentials in tests. Cover missing/invalid keys, city errors, network/timeout/malformed data, optional API fields, current versus previous observations, context reset and user isolation. Generate tiny text PDFs inside tests (no third-party restaurant data) for real parsing. Include exact/paraphrased/relevant/irrelevant/ambiguous examples and compare thresholds on a small development set; retain a separate holdout set. This is an instructional diagnostic, not a claim about production accuracy. Validate the notebook with nbclient without modifying the baseline, and use Streamlit's official AppTest for UI flows. Perform visual checks if a browser connection to the local server is available.

## Deployment strategy and gates

Use Python 3.13 and Streamlit Community Cloud with `app.py` as entry. Configure `OPENWEATHER_API_KEY` (a conventional variable name; the credential-like suffix in the user brief is intentionally not used), `DEFAULT_CITY`, and optional `RESTAURANT_PDF_PATH`. Default weather city: Jakarta; restaurant-relative weather requires a city supported by the supplied PDF. The app works in a clear degraded state without either integration.

Do not publicly upload the original notebook or derived educational notebook until IBM permissions are confirmed and the exposed key is revoked. No license is inferred from a public download URL. Provide the authorized restaurant PDF privately or obtain redistribution permission before adding it to a public deployment. Future optional work: larger real-FAQ evaluation, additional explicitly tested location patterns, and multilingual normalization. Forecasts, reservations, orders, payments, LLMs, persistent databases and orchestration frameworks are outside this implementation.
