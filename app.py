"""Streamlit UI. Run with: streamlit run app.py."""
import os
from pathlib import Path
import streamlit as st

try:
    from dotenv import load_dotenv
except ModuleNotFoundError as error:
    if error.name != "dotenv":
        raise
    load_dotenv = None

from src.chatbot import Chatbot

ROOT = Path(__file__).resolve().parent
if load_dotenv is not None:
    load_dotenv(ROOT / ".env")
st.set_page_config(page_title="The Daily Dish | AI Assistant", page_icon=":material/restaurant:", layout="wide")
if load_dotenv is None and (ROOT / ".env").is_file():
    st.warning(
        "The .env file could not be loaded because python-dotenv is missing. "
        "Install it with `python -m pip install python-dotenv`, then restart with "
        "`python -m streamlit run app.py`. Environment variables and Streamlit Secrets still work."
    )


def setting(name, default=None):
    value = os.getenv(name)
    if value:
        return value
    try:
        return st.secrets.get(name, default)
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        return default


if "bot" not in st.session_state:
    pdf = Path(setting("RESTAURANT_PDF_PATH", "data/The-Daily-Dish-FAQ.pdf"))
    if not pdf.is_absolute():
        pdf = ROOT / pdf
    st.session_state.bot = Chatbot(setting("OPENWEATHER_API_KEY"), pdf, setting("DEFAULT_CITY", "Jakarta"))
    st.session_state.messages = []
    st.session_state.page = "Home"

st.markdown("""<style>
.block-container {max-width: 1160px; padding-top: 2.8rem; padding-bottom: 3rem;}
h1,h2,h3 {font-family: Georgia, 'Times New Roman', serif; font-weight: 500; letter-spacing: -.025em;}
h1 {max-width: 20ch; line-height: 1.08;}
p,li {line-height: 1.65;}
button:focus-visible, input:focus-visible, textarea:focus-visible {outline: 3px solid #245540; outline-offset: 3px;}
::selection {background: #D5E4CC; color: #202B25;}
@media(max-width: 600px) {.block-container {padding: 1.5rem 1rem;} h1 {font-size: 2.5rem;}}
</style>""", unsafe_allow_html=True)

with st.sidebar:
    st.title("The Daily Dish")
    st.caption("A little context. A better answer.")
    st.radio("Explore", ["Home", "AI Assistant", "FAQ", "About the Project"], key="page")
    st.divider()
    st.caption("Built from scratch with Python.\n\nCurrent weather · Restaurant knowledge · Session memory")

bot = st.session_state.bot


def open_chat():
    st.session_state.page = "AI Assistant"


def clear_chat():
    bot.clear()
    st.session_state.messages = []


def show_response(response):
    st.write(response["text"])
    st.caption(response["agent"])
    if "weather" in response:
        weather = response["weather"]
        columns = st.columns(3)
        columns[0].metric("Temperature", f"{weather['temperature']:g} °C")
        if "humidity" in weather:
            columns[1].metric("Humidity", f"{weather['humidity']:g}%")
        if "wind_speed" in weather:
            columns[2].metric("Wind speed", f"{weather['wind_speed']:g} m/s")
    with st.expander("How this answer was found"):
        st.write("**Intent:**", response.get("intent", "unknown"))
        st.write("**Agent:**", response["agent"])
        st.write("**Processed query:**", response.get("processed_query", ""))
        st.write("**Source:**", response.get("source", "Application routing rules"))
        if "score" in response:
            st.write(f"**Cosine similarity:** {response['score']:.3f}")
            st.caption("A lexical similarity score, not a probability. The retrieval cutoff is 0.30; close matches may request clarification.")
        if "matched_question" in response:
            st.write("**Matched FAQ:**", response["matched_question"])


if st.session_state.page == "Home":
    st.title("Good questions deserve thoughtful answers.")
    st.write("Meet The Daily Dish — an intelligent multi-agent assistant for current weather and restaurant information, built from scratch with Python.")
    st.button("Start Chatting", type="primary", icon=":material/arrow_forward:", on_click=open_chat)
    st.divider()
    st.header("One conversation, three helpful agents")
    for column, title, text in zip(st.columns(3), ["Weather Assistant", "Restaurant Assistant", "Contextual Memory"], [
        "Check current conditions, temperature and humidity in a city you choose. Powered by OpenWeather.",
        "Find answers in The Daily Dish's FAQ document. Every restaurant answer comes from that source.",
        "Keep the thread with supported follow-ups such as ‘How humid is it there?’ Clear your context whenever you like.",
    ]):
        with column:
            with st.container(border=True):
                st.subheader(title)
                st.write(text)
    st.header("Get started in four steps")
    st.markdown("""1. **Choose a question.** Ask about current weather or The Daily Dish.
2. **Submit your query.** Write naturally in the assistant's chat input.
3. **Receive a response.** The router selects an agent and its information source.
4. **Continue the conversation.** Ask a supported follow-up using session context.""")
    st.subheader("A few questions to begin with")
    st.write("“What is the weather in New York?” · “What are the restaurant's opening hours?” · “How can I make a reservation?”")
    st.info("This educational assistant retrieves information. It cannot make reservations, place orders, process payments, provide forecasts or check live table availability.", icon=":material/info:")

elif st.session_state.page == "AI Assistant":
    title, action = st.columns([4, 1])
    title.title("Let's talk.")
    action.button("Clear conversation", on_click=clear_chat, icon=":material/delete:")
    st.write("Ask about a city or The Daily Dish. Your conversation stays within this session.")
    if bot.restaurant.error:
        st.warning("Restaurant FAQ is not loaded. The app owner can provide an authorized PDF using RESTAURANT_PDF_PATH.")
    if not bot.weather.api_key:
        st.info("Live weather needs an OpenWeather API key. The app owner can configure it in environment variables or Streamlit Secrets.")
    suggestions = ["What is the weather in New York?", "What is the temperature in Yogyakarta?", "How humid is Jakarta?", "Where is The Daily Dish located?", "How can I make a reservation?", "What are the restaurant's opening hours?", "What is on the menu?"]
    pending = None
    with st.expander("Try a suggested question", expanded=not st.session_state.messages):
        columns = st.columns(2)
        for index, question in enumerate(suggestions):
            if columns[index % 2].button(question, key=f"suggestion_{index}", use_container_width=True):
                pending = question
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            if message["role"] == "assistant":
                show_response(message["response"])
            else:
                st.write(message["text"])
    query = st.chat_input("Ask about weather or The Daily Dish", max_chars=500) or pending
    if query:
        with st.chat_message("user"):
            st.write(query)
        with st.chat_message("assistant"):
            with st.spinner("Finding your answer…"):
                response = bot.answer(query)
            show_response(response)
        st.session_state.messages.extend([{"role": "user", "text": query}, {"role": "assistant", "response": response}])
        st.session_state.messages = st.session_state.messages[-40:]

elif st.session_state.page == "FAQ":
    st.title("A few helpful answers.")
    st.write("These questions explain the application. Restaurant answers come separately from its authorized FAQ PDF.")
    faqs = {
        "What is The Daily Dish AI Assistant?": "An educational multi-agent application that retrieves current weather and searches a restaurant FAQ.",
        "How do I use the application?": "Open AI Assistant, type a question or choose a suggestion, then continue with a supported follow-up. Clear conversation resets history and context.",
        "What types of questions can I ask?": "Current weather and documented restaurant topics such as location, hours, reservations, menu and services. Availability of restaurant answers depends on the loaded PDF.",
        "Can I ask about weather in different cities?": "Yes. Use ‘weather in New York’, ‘temperature in Yogyakarta’, or ‘how humid is Singapore today?’. Without a city, the last successful city or configured default is used. ‘There’ needs previous city context.",
        "Where does the weather information come from?": "OpenWeather's HTTPS current weather API. Available observations include temperature, conditions, humidity, wind and timestamp. A key is required.",
        "Where does restaurant information come from?": "An authorized text-based FAQ PDF provided by the app owner. The app does not invent missing answers. Restaurant-relative weather requires an explicit city in its location answer.",
        "Does this use ChatGPT or other large language models?": "No. Python rules, TF-IDF vectors and cosine similarity implement the underlying mechanisms without LLMs or agent orchestration frameworks.",
        "How does the system understand my questions?": "It normalizes case and punctuation and maps selected words to shared topic terms. TF-IDF measures lexical overlap; it does not fully understand language.",
        "How does it select an agent?": "A rule-based router recognizes weather words, restaurant topics, greetings and help. Ambiguous or multi-topic queries receive a clarification.",
        "Does it remember previous conversations?": "Only supported context in this active session, such as the last weather city, previous observations and last restaurant answer. It does not remember across independent sessions.",
        "Can it make restaurant reservations?": "No. It can only retrieve reservation information present in the FAQ, and cannot book, pay, order or check live availability.",
        "Can it provide weather forecasts?": "No. Only current weather is implemented. A previous retrieved reading is a session observation, not historical weather data.",
        "Why might it be unable to answer?": "A missing PDF or API key, a service failure, unsupported wording, low lexical overlap or absent knowledge can prevent an answer. Try a specific question or explicit city.",
        "Is conversation history permanently stored?": "The application writes no conversation database or chat log. In-memory history is bounded and cleared with Clear conversation; hosting infrastructure may keep its own operational logs.",
    }
    for question, answer in faqs.items():
        with st.expander(question):
            st.write(answer)

else:
    st.title("Understand the agent, not just the answer.")
    st.write("A practical exploration of AI agents from first principles: Python, natural language processing, information retrieval, API integration and lightweight contextual memory.")
    st.header("Background & objectives")
    st.write("The original IBM lab introduces specialized agents through weather and restaurant questions. This extension asks how a system can route natural language to the right source, retrieve supported information and maintain useful context reliably in a web session. It keeps the mechanisms visible for learners and portfolio reviewers.")
    st.header("How the system works")
    st.graphviz_chart('''digraph { rankdir=LR; node [shape=box, style=rounded, fontname="sans-serif"];
    "Streamlit UI" -> "Chatbot"; "Chatbot" -> "QueryProcessor"; "Chatbot" -> "QueryRouter";
    "QueryRouter" -> "WeatherAgent"; "QueryRouter" -> "DailyDishAgent";
    "Chatbot" -> "MemoryAgent" [dir=both]; "WeatherAgent" -> "MemoryAgent" [dir=both];
    "WeatherAgent" -> "OpenWeather HTTPS API"; "DailyDishAgent" -> "Restaurant FAQ PDF";
    }''')
    concepts = {
        "Agents & multi-agent systems": "Each agent has a focused responsibility: weather tool use, restaurant retrieval or context storage. A small orchestrator coordinates them; there is no autonomous planner.",
        "Routing & preprocessing": "Token-based rules select a domain. Case, punctuation and selected synonyms are normalized consistently without stripping city names before location extraction.",
        "TF-IDF & cosine similarity": "TF-IDF weights informative terms in FAQ questions. Cosine similarity compares vector directions to rank lexical matches. A threshold and tie margin reject weak or ambiguous retrievals.",
        "API integration & memory": "Weather requests use HTTPS, timeouts and safe error handling. Dictionary memory tracks a bounded set of observations and conversation turns within each user's session.",
    }
    for heading, text in concepts.items():
        st.subheader(heading)
        st.write(text)
    st.header("From laboratory to application")
    st.write("The original notebook remains an untouched reference. A separate enhanced notebook explains and demonstrates the shared Python modules used by this interface. Enhancements include city selection, supported follow-ups, source diagnostics, safe failures, tests and deployment configuration.")
    st.subheader("Technologies")
    st.write("Python · Streamlit · scikit-learn · PyMuPDF · requests · python-dotenv · pytest · Jupyter")
    st.subheader("Limitations & next steps")
    st.write("English lexical rules miss some paraphrases. Retrieval only covers the supplied PDF and its format; scanned PDFs need OCR. Weather depends on an API key and service availability. Memory is temporary. The original restaurant PDF was unavailable during development, so retrieval evaluation uses labeled synthetic fixtures. Future work should validate the authorized original FAQ, broaden language coverage and measure retrieval on a larger held-out dataset.")
    st.subheader("Acknowledgments & references")
    st.write("Original lab: ‘Building AI Agents from Scratch with Python’, by Sowmyaa and Sathya Priya. © Copyright IBM Corporation. All rights reserved. This independent engineering extension adds reusable modules, an educational lab, web UX, testing and deployment preparation. IBM redistribution permission remains unverified; no affiliation or endorsement is implied.")
    st.markdown("[OpenWeather current weather API](https://openweathermap.org/current) · [scikit-learn TF-IDF](https://scikit-learn.org/stable/modules/feature_extraction.html#text-feature-extraction) · [Streamlit](https://docs.streamlit.io/)")

st.divider()
st.caption("The Daily Dish · Built from scratch. Answers grounded in their sources.")
