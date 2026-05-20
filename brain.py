"""
brain.py – ARAI Africa's intelligent co‑pilot
Phases 1-3: Live data, action execution, memory, proactive insights.
"""

import streamlit as st
import requests
import feedparser
import json
import uuid
import sqlite3
from datetime import datetime
from langchain.chat_models import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
from langchain.tools import Tool
from langchain.agents import initialize_agent, AgentType
import chromadb
from chromadb.utils import embedding_functions
import warnings
warnings.filterwarnings("ignore")

# ------------------------------------------------------------
# 1. Live data fetching (stocks, forex, crypto, news, search)
# ------------------------------------------------------------
def get_live_forex(from_curr="USD", to_curr="KES"):
    """Get live exchange rate (free API, no key required)"""
    try:
        url = f"https://api.exchangerate-api.com/v4/latest/{from_curr}"
        resp = requests.get(url, timeout=5).json()
        rate = resp['rates'].get(to_curr)
        return rate
    except Exception:
        return None

def get_stock_price(symbol):
    """Get stock price from Alpha Vantage (free tier, requires API key)"""
    try:
        key = st.secrets.get("ALPHA_VANTAGE_API_KEY")
        if not key:
            return "Alpha Vantage API key missing."
        url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={key}"
        data = requests.get(url, timeout=5).json()
        price = data.get("Global Quote", {}).get("05. price")
        return price if price else "Symbol not found"
    except Exception as e:
        return f"Error: {str(e)}"

def get_crypto_price(coin_id="bitcoin"):
    """CoinGecko free API (no key)"""
    try:
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd"
        data = requests.get(url, timeout=5).json()
        return data.get(coin_id, {}).get("usd")
    except Exception:
        return None

def get_africa_news():
    """RSS feeds from African financial sources"""
    feeds = [
        "https://www.cnbcafrica.com/feed/",
        "https://www.businessdailyafrica.com/rss",
        "https://www.theeastafrican.co.ke/rss"
    ]
    articles = []
    for feed_url in feeds:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:2]:
                articles.append({"title": entry.title, "link": entry.link})
        except Exception:
            continue
    return articles[:5]

def search_web(query):
    """Live web search using Serper.dev (requires API key)"""
    key = st.secrets.get("SERPER_API_KEY")
    if not key:
        return [{"title": "API key missing", "snippet": "Set SERPER_API_KEY in secrets.", "link": ""}]
    headers = {"X-API-KEY": key, "Content-Type": "application/json"}
    payload = json.dumps({"q": query})
    try:
        resp = requests.post("https://google.serper.dev/search", headers=headers, data=payload, timeout=5)
        results = resp.json().get("organic", [])
        return [{"title": r["title"], "snippet": r.get("snippet", ""), "link": r["link"]} for r in results[:3]]
    except Exception as e:
        return [{"title": "Search failed", "snippet": str(e), "link": ""}]

# ------------------------------------------------------------
# 2. LLM & Agent Setup
# ------------------------------------------------------------
llm = ChatOpenAI(
    model="gpt-3.5-turbo",
    temperature=0,
    openai_api_key=st.secrets.get("OPENAI_API_KEY", ""),
    request_timeout=10
)

tools = [
    Tool(name="Forex", func=lambda q: get_live_forex(), description="Get live exchange rate between two currencies."),
    Tool(name="StockPrice", func=lambda s: get_stock_price(s), description="Get current stock price for a given symbol (e.g., AAPL, SAFCOM.NR)."),
    Tool(name="CryptoPrice", func=lambda c: get_crypto_price(c), description="Get crypto price in USD (e.g., bitcoin, ethereum)."),
    Tool(name="News", func=lambda _: get_africa_news(), description="Get latest African financial news."),
    Tool(name="WebSearch", func=search_web, description="Search the web for current information."),
]

agent = initialize_agent(
    tools, llm,
    agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    verbose=False,
    handle_parsing_errors=True
)

# ------------------------------------------------------------
# 3. Suggestion storage (database)
# ------------------------------------------------------------
def store_suggestion(suggestion_text):
    """Save user feature request to SQLite"""
    conn = sqlite3.connect("arai_africa.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS feature_suggestions
                 (id TEXT, user_email TEXT, suggestion TEXT, timestamp TEXT, status TEXT)''')
    user_email = st.session_state.get("user", {}).get("email", "anonymous")
    c.execute("INSERT INTO feature_suggestions VALUES (?,?,?,?,?)",
              (str(uuid.uuid4()), user_email, suggestion_text[:500], datetime.now().isoformat(), "pending"))
    conn.commit()
    conn.close()

# ------------------------------------------------------------
# 4. Action execution (call internal ARAI functions)
# ------------------------------------------------------------
# Import main app functions safely (avoid circular import)
def _safe_import():
    try:
        from arai_africa import add_receipt, aml_monitoring, load_transactions, add_notification
        return add_receipt, aml_monitoring, load_transactions, add_notification
    except ImportError:
        return None, None, None, None

def execute_action(action_name, params=None):
    """Execute a known internal action"""
    add_receipt, aml_monitoring, load_transactions, add_notification = _safe_import()
    if add_receipt is None:
        return "Action not available (main app functions not imported)."

    if action_name == "add_receipt":
        # Expect params: merchant, amount, tax, date, currency (optional)
        merchant = params.get("merchant", "Unknown")
        amount = float(params.get("amount", 0))
        tax = float(params.get("tax", 0))
        date = params.get("date", datetime.now().strftime('%Y-%m-%d'))
        currency = params.get("currency", "USD")
        try:
            receipt_id = add_receipt(merchant, amount, tax, date, "brain_entry", currency=currency)
            return f"Receipt added for {merchant} of {amount} {currency}. ID: {receipt_id}"
        except Exception as e:
            return f"Failed to add receipt: {str(e)}"

    elif action_name == "run_aml":
        txs = load_transactions()
        alerts = aml_monitoring(txs)
        return f"AML scan complete. Found {len(alerts)} alerts: {alerts[:3]}" if alerts else "No AML alerts found."

    elif action_name == "run_audit":
        # placeholder – you can implement
        return "Audit feature coming soon."

    elif action_name == "generate_report":
        return "Report generation not yet implemented."

    else:
        return None, f"Action '{action_name}' not recognized."

# ------------------------------------------------------------
# 5. Memory (Chroma vector DB)
# ------------------------------------------------------------
# Initialise persistent Chroma client (stores in ./brain_memory)
_chroma_client = None
_memory_collection = None

def get_memory_collection():
    global _chroma_client, _memory_collection
    if _chroma_client is None:
        try:
            _chroma_client = chromadb.PersistentClient(path="./brain_memory")
            embedding_fn = embedding_functions.OpenAIEmbeddingFunction(
                api_key=st.secrets.get("OPENAI_API_KEY", ""),
                model_name="text-embedding-ada-002"
            )
            _memory_collection = _chroma_client.get_or_create_collection(
                name="user_memory",
                embedding_function=embedding_fn
            )
        except Exception as e:
            st.warning(f"Memory disabled: {str(e)}")
            _memory_collection = None
    return _memory_collection

def remember(user_id, text):
    """Store interaction in memory"""
    collection = get_memory_collection()
    if collection:
        try:
            collection.add(
                documents=[text],
                ids=[f"{user_id}_{datetime.now().timestamp()}"],
                metadatas=[{"user": user_id}]
            )
        except Exception:
            pass

def recall(user_id, query):
    """Retrieve relevant past interactions"""
    collection = get_memory_collection()
    if collection:
        try:
            results = collection.query(query_texts=[query], n_results=3)
            if results and results['documents']:
                return results['documents'][0]
        except Exception:
            pass
    return []

# ------------------------------------------------------------
# 6. Core reasoning (intent classification + action or Q&A)
# ------------------------------------------------------------
def brain_query_with_actions(user_input, user_id="anonymous"):
    # Retrieve past context
    past = recall(user_id, user_input)
    context_prompt = ""
    if past:
        context_prompt = f"Previous relevant conversation: {past}\n"

    # First, ask LLM to classify intent
    system_msg = SystemMessage(content="""
    You are ARAI Brain, an assistant inside a financial platform. Your task:
    - If the user wants to perform an action that is available (add receipt, run AML, run audit, generate report), respond with a JSON object: {"action": "action_name", "params": {...}}
    - If the user asks a general question (finance, help, etc.), respond with "question: <your concise answer>".
    - If the user asks for something clearly impossible or not in the platform, respond with "unavailable: <explanation>".
    Available actions: add_receipt, run_aml, run_audit, generate_report.
    For add_receipt, params should include merchant, amount, tax, date, currency (optional).
    Do not add any extra text outside the JSON or the "question:" prefix.
    """)
    human_msg = HumanMessage(content=context_prompt + user_input)
    try:
        response = llm([system_msg, human_msg]).content.strip()
    except Exception as e:
        return f"⚠️ Brain error: {str(e)}"

    # Handle unavailable
    if response.startswith("unavailable:"):
        missing = response.replace("unavailable:", "").strip()
        store_suggestion(missing)
        return f"❌ That feature is not yet available. Your suggestion has been noted. Thank you!"

    # Handle action
    if response.startswith("{\"action\""):
        try:
            action_json = json.loads(response)
            action_name = action_json.get("action")
            params = action_json.get("params", {})
            result = execute_action(action_name, params)
            return f"✅ {result}"
        except Exception as e:
            return f"⚠️ Could not execute action: {str(e)}"

    # Otherwise, treat as question and use the agent (live data)
    if response.startswith("question:"):
        # Remove the prefix and answer directly if the LLM already answered
        answer = response.replace("question:", "").strip()
        # But to get live data, we still call the agent with the original question
        # Actually, the agent will fetch fresh data. So we ignore the LLM's canned answer.
        pass

    # Use the agent for full Q&A (with live tools)
    try:
        agent_response = agent.run(user_input)
        return agent_response
    except Exception as e:
        return f"⚠️ Brain search failed: {str(e)}"

# ------------------------------------------------------------
# 7. Proactive insights (notifications)
# ------------------------------------------------------------
def proactive_insights():
    """Check for important events and push notifications"""
    add_receipt, aml_monitoring, load_transactions, add_notification = _safe_import()
    if add_notification is None:
        return
    try:
        txs = load_transactions()
        alerts = aml_monitoring(txs)
        if alerts:
            add_notification("🧠 Brain Alert", f"Detected {len(alerts)} potential AML issues.", "warning")
        # Check for upcoming landlord payments (if table exists)
        conn = sqlite3.connect("arai_africa.db")
        c = conn.cursor()
        try:
            c.execute("SELECT name, next_due_date FROM landlords WHERE org_id=? AND next_due_date BETWEEN date('now') AND date('now','+3 days')",
                      (st.session_state.get("user", {}).get("org_id", ""),))
            due_landlords = c.fetchall()
            for name, date in due_landlords:
                add_notification("🧠 Rent Reminder", f"Rent for {name} due on {date}.", "info")
        except:
            pass
        conn.close()
    except:
        pass

# ------------------------------------------------------------
# 8. Streamlit UI Widget
# ------------------------------------------------------------
def render_brain_widget():
    """Render the chat interface in the Streamlit app"""
    st.markdown("### 🧠 ARAI Brain")
    st.caption("Ask me anything about finance, your data, or how to use ARAI.")

    if "brain_messages" not in st.session_state:
        st.session_state.brain_messages = []
        st.session_state.brain_proactive_shown = False

    # Show proactive insights once per session
    if not st.session_state.brain_proactive_shown:
        proactive_insights()
        st.session_state.brain_proactive_shown = True

    # Chat history
    for msg in st.session_state.brain_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Input
    if prompt := st.chat_input("Type your question or command..."):
        # Store user message
        st.session_state.brain_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Get user identifier for memory
        user_id = st.session_state.get("user", {}).get("email", "anonymous")

        # Remember interaction (store for future)
        remember(user_id, f"User asked: {prompt}")

        # Get brain response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                answer = brain_query_with_actions(prompt, user_id)
            st.markdown(answer)

        # Store assistant response
        st.session_state.brain_messages.append({"role": "assistant", "content": answer})
        remember(user_id, f"Brain answered: {answer[:200]}")

    # Optional: clear history button
    if st.button("Clear conversation"):
        st.session_state.brain_messages = []
        st.rerun()
