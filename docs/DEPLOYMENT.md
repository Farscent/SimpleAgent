# Deploying The Daily Dish

## Current status

Local implementation and validation are complete as documented in `TEST_REPORT.md`. **No live application has been deployed or verified.** Streamlit Community Cloud account access is unavailable. Real restaurant PDF, redistribution permissions, a new configured weather key and dependency-license decisions remain external prerequisites. The website starts without these integrations and explains missing configuration; this is a degraded state, not a completed restaurant/weather service.

## 1. Prepare a safe repository

1. Revoke the key embedded in the original notebook; obtain a fresh one. Do not alter the preserved original as part of this task.
2. Confirm permissions for IBM educational material and the restaurant PDF. Keep both notebooks and the PDF out of public hosting until resolved. Review `NOTICE.md`, including PyMuPDF's AGPL/commercial terms, and choose a compatible license for your code before public release.
3. From the full development workspace, run `python scripts/package_public.py`. Inspect `dist/daily-dish-app.zip`. It uses a fixed allowlist rather than assuming `.gitignore` removes tracked files. The archive excludes all notebooks, PDFs, `.env`, secrets, caches and local outputs. There is no synthetic restaurant data fallback in the running app.
4. Extract the archive into a **new** directory for a clean deployment repository. Do not initialize or upload the original workspace blindly. Review files for confidential content. Initialize Git there, add the reviewed files, and push to your own GitHub repository. Do not commit `.streamlit/secrets.toml` or `.env`.
5. The archive includes app code, tests, configuration and project documentation. Integrity validation for the original notebook skips in this app-only checkout because the original is intentionally absent.

## 2. Check local dependencies

Use Python **3.13** (tested here on 3.13.3). Create and activate a virtual environment:

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell instead:
# .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Runtime packages are pinned in `requirements.txt`. No NLTK resources or downloads are required at startup. Installing into a fresh environment was not possible in the restricted development network; the installed package versions were checked and the app/tests ran against them. Use `requirements-dev.txt` for pytest and notebook tooling in the full development checkout.

## 3. Obtain and configure OpenWeather

1. Register/login at https://home.openweathermap.org/ and generate a **new** API key.
2. Confirm access to the Current Weather API. New keys may take time to activate; check your account plan and quotas.
3. Copy `.env.example` to `.env` locally and set:

```dotenv
OPENWEATHER_API_KEY=your_new_private_key
DEFAULT_CITY=Jakarta
RESTAURANT_PDF_PATH=data/The-Daily-Dish-FAQ.pdf
```

The variable is named `OPENWEATHER_API_KEY`, without a credential-like suffix. Do not include the key in screenshots, chat, notebook outputs or logs. Environment variables take precedence over Streamlit Secrets. No weather call happens until a weather question is submitted. The endpoint is HTTPS `/data/2.5/weather`, metric units, with 3.05-second connect and 8-second read timeouts and no redirects.

## 4. Supply the authorized restaurant PDF

See `data/README.md` for format and limits. The PDF is ignored by Git intentionally. If redistribution is permitted, add only the reviewed authorized PDF to your deployment repository (an explicit `git add -f data/The-Daily-Dish-FAQ.pdf` overrides the PDF ignore rule). If it cannot legally be bundled, use an appropriately private, permitted source/repository arrangement or leave the restaurant capability disabled. This version does not fetch private documents or offer visitor uploads. Restart the app after replacing the PDF or changing environment settings because each session initializes its agents once.

## 5. Run locally

```bash
streamlit run app.py
```

Open the displayed local URL, normally http://localhost:8501. Home is the initial page. Test the Assistant, FAQ and About navigation, suggestions, clear action and source expanders.

## 6. Create the Community Cloud application

1. Sign in at https://share.streamlit.io/ with the GitHub account owning the prepared repository.
2. Create an app and connect the reviewed deployment repository and branch.
3. Set the main file path to **`app.py`** at repository root.
4. Select Python **3.13** in advanced settings, if offered by the platform. If unavailable, validate the dependency set against an available version before changing it.
5. Confirm that `requirements.txt` and `.streamlit/config.toml` are in the repository. No local absolute paths or notebook execution are needed.
6. Configure secrets in the app's settings using TOML, for example:

```toml
OPENWEATHER_API_KEY = "your_new_private_key"
DEFAULT_CITY = "Jakarta"
RESTAURANT_PDF_PATH = "data/The-Daily-Dish-FAQ.pdf"
```

7. Deploy. Review build logs for missing packages or configuration errors without sharing keys. Streamlit loads requirements and starts `app.py`.
8. Record the resulting live URL only after the following smoke checks pass.

## 7. Verify the deployed app

- Open the live URL in a fresh session. Verify Home, CTA, all four sections, keyboard navigation, narrow mobile layout and source expanders.
- Ask current weather in Jakarta, New York and Yogyakarta. Verify displayed city, available units/fields and UTC observation timestamp against the API. Test an invalid city and a supported follow-up: ‘How humid is it there?’.
- Ask actual questions from the supplied FAQ and independently review the returned answers. Test unsupported details and ambiguity; ensure a weak match is rejected. Do not use synthetic evaluation counts as evidence for this document.
- Clear conversation and confirm ‘there’ no longer resolves. Use two independent browser sessions and confirm memory isolation.
- Temporarily test missing-key operation in a nonproduction copy; restaurant retrieval should still work. Do not deliberately exhaust a live API quota to test rate limits.
- Confirm there is no original/derived notebook or secret exposed in the hosting repository. Follow your selected dependency licenses and source-availability obligations.

## Troubleshooting

| Symptom | Action |
|---|---|
| Weather not configured | Set the exact `OPENWEATHER_API_KEY` variable; remove the example placeholder and restart. |
| `dotenv` missing / `.env` not loaded | Run `python -m pip install python-dotenv`, then `python -m streamlit run app.py` in the same activated environment. The app also supports environment variables and Streamlit Secrets without this package. |
| Authentication failed | Check activation, account permissions and a freshly issued key; never display it. |
| City not found | Spell out the city or use a country code, e.g. `Paris,FR`. |
| Timeout / rate limit / outage | Retry later and check the OpenWeather account; unrelated restaurant retrieval remains available. |
| Restaurant unavailable | Check the relative path and filename case on Linux, PDF permissions, Q:/A: format and extractable text. |
| Restaurant city unknown | Ask for weather in a named city; inspect the FAQ location answer before adjusting the conservative extractor. |
| Unexpected restaurant answer | Expand diagnostics, review the matched question and source; evaluate and revise normalization/thresholds against the authorized real corpus. |
| Changed settings ignored | Restart the app and create a fresh session; agents initialize once per session. |
| Dependency build failure | Confirm Python version and pinned package availability. Reproduce locally in a clean environment. |
| Missing Graphviz diagram | Streamlit renders the About diagram using its chart integration; update a validated Streamlit environment or use the README's architecture diagram. |

## Remaining manual steps

Resolve document and dependency licensing; revoke the exposed key; provide the authorized real PDF; configure a fresh API key; publish the reviewed source to an owned repository; connect Community Cloud; deploy; and validate the live URL. No external account changes or publication were performed during development.
