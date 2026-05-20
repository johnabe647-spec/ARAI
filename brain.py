"""
brain.py – ARAI Africa's intelligent co‑pilot
No chromadb, no LangChain – uses OpenAI function calling directly.
Gracefully handles missing API key.
"""

import streamlit as st
import requests
import feedparser
import json
import uuid
import sqlite3
from datetime import datetime
from openai import OpenAI
import warnings
warnings.filterwarnings("ignore")

# ------------------------------------------------------------
# 1. Live data fetching
# ------------------------------------------------------------
def get_live_forex(from_curr="USD", to_curr="KES"):
    try:
        url = f"https://api.exchangerate-api.com/v4/latest/{from_curr}"
        resp = requests.get(url, timeout=5).json()
        return resp['rates'].get(to_curr)
    except Exception:
        return None

def get_stock_price(symbol):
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
    try:
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd"
        data = requests.get(url, timeout=5).json()
        return data.get(coin_id, {}).get("usd")
    except Exception:
        return None

def get_africa_news():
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
# 2. Tool definitions for OpenAI function calling
# ------------------------------------------------------------
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_live_forex",
            "description": "Get live exchange rate between two currencies. Default USD to KES.",
            "parameters": {
                "type": "object",
                "properties": {
                    "from_curr": {"type": "string", "description": "Source currency code, e.g. USD"},
                    "to_curr": {"type": "string", "description": "Target currency code, e.g. KES"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_stock_price",
            "description": "Get current stock price for a given symbol (e.g., AAPL, SAFCOM.NR).",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "Stock ticker symbol"}
                },
                "required": ["symbol"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_crypto_price",
            "description": "Get current crypto price in USD (e.g., bitcoin, ethereum).",
            "parameters": {
                "type": "object",
                "properties": {
                    "coin_id": {"type": "string", "description": "CoinGecko coin id, e.g. bitcoin, ethereum"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_africa_news",
            "description": "Get latest African financial news headlines.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Search the web for current information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"}
                },
                "required": ["query"]
            }
        }
    }
]

tool_map = {
    "get_live_forex": get_live_forex,
    "get_stock_price": get_stock_price,
    "get_crypto_price": get_crypto_price,
    "get_africa_news": get_africa_news,
    "search_web": search_web,
}

# ------------------------------------------------------------
# 3. OpenAI client (graceful fallback if key missing)
# ------------------------------------------------------------
openai_api_key = st.secrets.get("OPENAI_API_KEY", "")
if not openai_api_key:
    st.warning("⚠️ OpenAI API key is missing. The Brain assistant will be disabled. Please add OPENAI_API_KEY to your secrets.toml file.")
    client = None
else:
    client = OpenAI(api_key=openai_api_key)

# ------------------------------------------------------------
# 4. Suggestion storage (SQLite only)
# ------------------------------------------------------------
def store_suggestion(suggestion_text):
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
# 5. Action execution (calls internal ARAI functions)
# ------------------------------------------------------------
def _safe_import():
    try:
        from app import add_receipt, aml_monitoring, load_transactions, add_notification
        return add_receipt, aml_monitoring, load_transactions, add_notification
    except ImportError:
        try:
            from arai_africa import add_receipt, aml_monitoring, load_transactions, add_notification
            return add_receipt, aml_monitoring, load_transactions, add_notification
        except ImportError:
            return None, None, None, None

def execute_action(action_name, params=None):
    add_receipt, aml_monitoring, load_transactions, _ = _safe_import()
    if add_receipt is None:
        return "Action not available (main app functions not imported)."

    if action_name == "add_receipt":
        merchant = params.get("merchant", "Unknown")
        amount = float(params.get("amount", 0))
        tax = float(params.get("tax", 0))
        date = params.get("date", datetime.now().strftime('%Y-%m-%d'))
        currency = params.get("currency", "USD")
        try:
            receipt_id = add_receipt(merchant, amount, tax, date, "brain_entry", currency=currency)
            return f"Receipt added for {merchant} of {amount} {currency}. ID: {receipt_id}"
        except Exception as e:
            return f"Failed: {str(e)}"

    elif action_name == "run_aml":
        txs = load_transactions()
        alerts = aml_monitoring(txs)
        return f"AML scan complete. Found {len(alerts)} alerts: {alerts[:3]}" if alerts else "No AML alerts."

    elif action_name == "run_audit":
        return "Audit feature coming soon."

    else:
        return f"Action '{action_name}' not recognized."

# ------------------------------------------------------------
# 6. Core reasoning with OpenAI function calling
# ------------------------------------------------------------
def brain_query_with_actions(user_input, user_id="anonymous"):
    if client is None:
        return "⚠️ Brain is unavailable because the OpenAI API key is missing. Please contact your administrator."

    messages = [
        {"role": "system", "content": """
You are ARAI Brain, an assistant inside a financial platform.
You can answer questions, perform actions, or suggest missing features.

Available actions (call them using function calling):
- add_receipt: params merchant, amount, tax, date, currency (optional)
- run_aml: no params
- run_audit: no params

If the user asks for something not available, respond with: "UNAVAILABLE: explanation"
Then suggest that they can request the feature.
"""},
        {"role": "user", "content": user_input}
    ]

    try:
        # First, ask the model to decide if it needs to call a tool
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            tools=tools,
            tool_choice="auto",
            temperature=0
        )
        message = response.choices[0].message

        # Handle tool calls
        if message.tool_calls:
            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                args = json.loads(tool_call.function.arguments)
                if tool_name in tool_map:
                    result = tool_map[tool_name](**args)
                    messages.append(message)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": str(result)
                    })
            # Second call to get final answer
            final_response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages
            )
            return final_response.choices[0].message.content

        # If no tool call, check for internal actions (add_receipt, run_aml, etc.)
        content = message.content or ""
        if "UNAVAILABLE:" in content:
            suggestion = content.replace("UNAVAILABLE:", "").strip()
            store_suggestion(suggestion)
            return f"❌ That feature is not yet available. Your suggestion has been noted. Thank you!"

        # Check for action keywords (simple pattern matching)
        lower_input = user_input.lower()
        if "add receipt" in lower_input or "add a receipt" in lower_input:
            # Try to extract info using LLM
            extraction_prompt = f"Extract merchant, amount, tax, date (YYYY-MM-DD), currency from: {user_input}. Return as JSON."
            ext_response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": extraction_prompt}],
                response_format={"type": "json_object"}
            )
            try:
                params = json.loads(ext_response.choices[0].message.content)
                result = execute_action("add_receipt", params)
                return f"✅ {result}"
            except:
                return "⚠️ Could not parse receipt details. Please use the form."

        elif "run aml" in lower_input or "aml check" in lower_input:
            result = execute_action("run_aml")
            return f"✅ {result}"

        elif "run audit" in lower_input:
            result = execute_action("run_audit")
            return f"✅ {result}"

        # Otherwise return the LLM's answer
        return content

    except Exception as e:
        return f"⚠️ Brain error: {str(e)}"

# ------------------------------------------------------------
# 7. Proactive insights
# ------------------------------------------------------------
def proactive_insights():
    _, aml_monitoring, load_transactions, add_notification = _safe_import()
    if add_notification is None:
        return
    try:
        txs = load_transactions()
        alerts = aml_monitoring(txs)
        if alerts:
            add_notification("🧠 Brain Alert", f"Detected {len(alerts)} potential AML issues.", "warning")
        # Upcoming landlord payments
        conn = sqlite3.connect("arai_africa.db")
        c = conn.cursor()
        try:
            c.execute("SELECT name, next_due_date FROM landlords WHERE org_id=? AND next_due_date BETWEEN date('now') AND date('now','+3 days')",
                      (st.session_state.get("user", {}).get("org_id", ""),))
            due = c.fetchall()
            for name, date in due:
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
    if client is None:
        st.error("🧠 Brain is disabled: OpenAI API key not configured. Please add OPENAI_API_KEY to your secrets.toml file.")
        return

    st.markdown("### 🧠 ARAI Brain")
    st.caption("Ask me about finance, your data, or how to use ARAI.")

    if "brain_messages" not in st.session_state:
        st.session_state.brain_messages = []
        st.session_state.brain_proactive_shown = False

    if not st.session_state.brain_proactive_shown:
        proactive_insights()
        st.session_state.brain_proactive_shown = True

    for msg in st.session_state.brain_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Type your question or command..."):
        st.session_state.brain_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                answer = brain_query_with_actions(prompt)
            st.markdown(answer)

        st.session_state.brain_messages.append({"role": "assistant", "content": answer})

    if st.button("Clear conversation"):
        st.session_state.brain_messages = []
        st.rerun()
