# Validation report — 29 November 2026

## Environment and scope

Windows, Python 3.13.3. Used the installed runtime versions pinned in `requirements.txt`. The original repository contained only the notebook. No real restaurant PDF, secure weather key, cloud account access, or confirmed IBM redistribution license was available. No original notebook cells were executed or saved.

## Results

| Check | Actual outcome |
|---|---|
| pytest core + Streamlit AppTest | 72 passed, zero failures or skips in the full development workspace, including missing-dotenv startup regression coverage. |
| Enhanced notebook format | Valid nbformat v4; 28 cells. |
| Enhanced notebook execution | All 13 code cells completed through a real nbclient Jupyter kernel; zero cell errors. |
| Original integrity | SHA-256 identical before and after development. |
| Runtime startup | `python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501` started successfully and reported its local URL. |
| Real PDF download | Failed: local outbound network access denied (WinError 10013); connected web reader also could not access the course URL. No replacement restaurant data invented. |
| Fresh dependency installation | Not verified: restricted network prevented the attempted PDF-package installation. Installed dependencies were used instead. |
| Desktop/mobile rendered browser QA | Blocked: browser connector host unavailable; cached Playwright CLI could not write its daemon state outside the workspace (EPERM). No screenshots or visual-compliance claims. |
| Live OpenWeather / public deployment | Not performed: no newly configured key or Streamlit account access; document permissions also unresolved. |

Notebook execution emitted Windows event-loop and IPython directory-permission warnings; the final kernel teardown also emitted a ZeroMQ connection-reset assertion. The validation process exited successfully and all 13 cells completed with zero cell errors. Executed outputs are saved only to ignored `tmp/enhanced.executed.ipynb`; the delivered source lab is output-free to avoid stale demonstrations.

## Automated coverage

- **Weather:** six city forms, HTTPS and timeout arguments, rejected redirects, missing key, 401/403/404/429/500 responses, connection failure, timeout, invalid JSON, incomplete required fields, invalid numeric fields, omitted optional fields, previous-session observations and city follow-ups.
- **Restaurant:** original-format exact questions on the labeled fixture, paraphrases, irrelevant/unsupported specifics, ambiguity, threshold rejection, empty vocabulary, real text-PDF extraction, missing/invalid/blank/unstructured documents.
- **Routing/NLP:** greetings, help, weather, restaurant topics, unsupported tasks, future/historical weather, multi-intent clarification, word boundaries, Unicode cities and distinctions between vegan/vegetarian and delivery/takeaway.
- **Memory:** store/recall, defensive copying, reset, bounded history, contextual city, previous restaurant answer and independent Chatbot/AppTest sessions.
- **UI:** all four sections, Home first, CTA, suggested questions, typed chat, history across reruns, successful mocked weather metrics, successful synthetic PDF answers, contextual weather follow-up, missing integrations, clearing history and memory, and two-session isolation.

AppTest exercises Streamlit's Python/UI state model. It does not verify rendered CSS, actual keyboard focus, mobile overflow, graphical contrast or real browser WebSocket behavior. Those checks remain explicit manual deployment prerequisites.

A read-only credential isolation scan extracted credential assignments from the original in memory and checked all newly created text files without printing their values. No original credential was found in new files. The 30-file app-only archive passed its ZIP integrity check and was inspected for excluded notebook/PDF/secret files. After extraction into a separate checkout, its tests completed with **70 passed, 1 skipped**; the integrity test skips because the original is intentionally absent.

## Actual retrieval experiment

The evaluation uses **seven synthetic FAQ pairs**, clearly labeled as not The Daily Dish's facts. It compares only retrieval, not the original entire chatbot or PDF parser. The baseline reproduces the original question vectorizer, query-side substring expansion and cutoff of 0.08 without executing the original notebook.

| Split | Cases | Reproduced baseline correct | Enhanced correct |
|---|---:|---:|---:|
| Exact fixture questions | 7 | 7 | 7 |
| Development paraphrases / rejection cases | 8 | 3 | 8 |
| Distinct holdout examples | 8 | 2 | 8 |

“Correct” means the expected FAQ index was selected, or an irrelevant/ambiguous question was rejected. The holdout examples have been inspected during debugging and now serve as regression coverage; they are not a pristine independent benchmark. These tiny, deliberately constructed examples demonstrate behavior and **cannot support claims about the original PDF, broad language understanding or production accuracy**.

Development threshold sweep at 0.08, 0.20 and 0.30 yields 8/8 correct; 0.40 and 0.50 yield 7/8. Coverage, topic and tie gates are held constant, so this does not isolate the threshold's effect or prove 0.30 optimal. The default is an explicitly conservative instructional choice. Per-query predictions and raw scores are recorded in `evaluation.json`.

## Failures found and resolved

A reported `ModuleNotFoundError: dotenv` exposed a startup dependency on the optional `.env` loader. The app now starts without that package using environment variables or Streamlit Secrets, and warns if a local `.env` cannot be loaded. A regression test simulates the missing module and verifies startup, environment configuration and chat. Install `python-dotenv` with the same interpreter used to launch Streamlit to restore `.env` loading.

The initial suite found two failures: unknown vegan specifics matched the vegetarian FAQ through boilerplate overlap, and a location/reservation query selected just one topic. Generic service words were removed from the coverage denominator and independent restaurant-topic combinations now request clarification. Vegan/vegetarian and delivery/takeaway were deliberately kept distinct. Both failures are retained as regression tests. The final test suite passes.

## Reproduce

```bash
python -m pytest -q
python -m scripts.evaluate
python scripts/validate_notebook.py
python scripts/verify_integrity.py
python scripts/package_public.py
```

For environments that prohibit local Jupyter kernel transport, `validate_notebook.py --in-process` is an explicitly labeled sequential Python fallback; it was not needed for the final notebook validation here. An app-only deployment checkout intentionally excludes the private original notebook and skips its integrity test. In the full development workspace that test passes.

## Outstanding validation and external prerequisites

Supply and validate the actual authorized FAQ, evaluate its answers and location extraction, configure a newly issued API key and test real current weather, install dependencies in a clean network-enabled environment, inspect desktop/mobile/keyboard behavior in a working browser, resolve licensing (including PyMuPDF AGPL/commercial terms), deploy through an owned Streamlit account, and verify the resulting live URL. No live URL is claimed.

Original SHA-256: `0a5596757d250516659a9d58c59b22975c04ffb86d398aecbf4e1936f1bf5899`.
