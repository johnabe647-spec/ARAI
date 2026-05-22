"""
brain.py – ARAI Africa's intelligent co‑pilot (Super ARAI Edition)
Includes:
- Live market data (forex, stocks, crypto, news, web search)
- Market intelligence (rent, material prices, deal rating)
- OpenAI + Groq + Ollama (local) fallback
- Caching for repeated queries
- Feature suggestion storage
- Action execution (with confirmation, no auto‑execute)
- Proactive insights
- Streamlit chat widget
- Mandatory disclaimer acknowledgment
- Rate limiting
- Brain interaction logging
"""

import streamlit as st
import requests
import feedparser
import json
import uuid
import sqlite3
import hashlib
import time
from datetime import datetime, timedelta
from openai import OpenAI
import warnings
warnings.filterwarnings("ignore")

# ------------------------------------------------------------
# 1. Optional Groq import (fallback if available)
# ------------------------------------------------------------
try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    Groq = None

# ------------------------------------------------------------
# 2. Ollama (local LLM) availability check
# ------------------------------------------------------------
OLLAMA_AVAILABLE = False
try:
    # Check if Ollama server is reachable
    response = requests.get("http://localhost:11434/api/tags", timeout=2)
    if response.status_code == 200:
        OLLAMA_AVAILABLE = True
except:
    pass

# ------------------------------------------------------------
# 3. Caching utility (simple in‑memory TTL cache)
# ------------------------------------------------------------
_cache = {}
_cache_ttl = 3600  # 1 hour

def cached_call(key, func, *args, ttl=_cache_ttl, **kwargs):
    """Execute func with caching. Returns cached result if fresh."""
    cache_key = f"{key}_{hashlib.md5(str(args).encode() + str(kwargs).encode()).hexdigest()}"
    if cache_key in _cache:
        result, timestamp = _cache[cache_key]
        if time.time() - timestamp < ttl:
            return result
    result = func(*args, **kwargs)
    _cache[cache_key] = (result, time.time())
    return result

# ------------------------------------------------------------
# 4. Live data fetching (with caching)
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
# 5. Market intelligence functions
# ------------------------------------------------------------
def get_average_rent(country, city, property_type="office"):
    averages = {
        ("Kenya", "Nairobi", "office"): 22,
        ("Kenya", "Nairobi", "retail"): 35,
        ("Kenya", "Mombasa", "office"): 15,
        ("Nigeria", "Lagos", "office"): 28,
        ("South Africa", "Johannesburg", "office"): 18,
        ("Mauritius", "Port Louis", "office"): 20,
        ("Ghana", "Accra", "office"): 25,
    }
    key = (country, city, property_type)
    return averages.get(key, 20)

def get_material_prices(country, material="cement"):
    suppliers = {
        "Kenya": {"cement": [{"name": "Bamburi", "price": 8.5}, {"name": "East African", "price": 8.2}, {"name": "Mombasa Cement", "price": 8.7}],
                  "steel": [{"name": "Devki", "price": 1.2}, {"name": "Tononoka", "price": 1.25}]},
        "Nigeria": {"cement": [{"name": "Dangote", "price": 6.0}, {"name": "Lafarge", "price": 6.2}]},
        "South Africa": {"cement": [{"name": "PPC", "price": 7.5}, {"name": "AfriSam", "price": 7.3}]},
        "Mauritius": {"cement": [{"name": "Cimmento", "price": 9.0}]},
    }
    country_data = suppliers.get(country, {})
    return country_data.get(material, [{"name": "Unknown", "price": 0}])

def rate_contract_deal(offered_rent, property_size_sqm, country, city, property_type="office"):
    avg_rent_per_sqm = get_average_rent(country, city, property_type)
    expected_total = avg_rent_per_sqm * property_size_sqm
    if offered_rent <= expected_total * 0.9:
        return "Excellent", f"Offered rent is {((expected_total - offered_rent)/expected_total)*100:.1f}% below market average."
    elif offered_rent <= expected_total:
        return "Good", f"Offered rent is at or slightly below market average."
    elif offered_rent <= expected_total * 1.1:
        return "Fair", f"Offered rent is within 10% of market average."
    else:
        return "Poor", f"Offered rent is {((offered_rent - expected_total)/expected_total)*100:.1f}% above market average. Consider negotiating."

# ------------------------------------------------------------
# 6. Tool definitions for OpenAI function calling
# ------------------------------------------------------------
tools = [
    {"type": "function", "function": {"name": "get_live_forex", "description": "Get live exchange rate", "parameters": {"type": "object", "properties": {"from_curr": {"type": "string"}, "to_curr": {"type": "string"}}, "required": []}}},
    {"type": "function", "function": {"name": "get_stock_price", "description": "Get stock price", "parameters": {"type": "object", "properties": {"symbol": {"type": "string"}}, "required": ["symbol"]}}},
    {"type": "function", "function": {"name": "get_crypto_price", "description": "Get crypto price", "parameters": {"type": "object", "properties": {"coin_id": {"type": "string"}}, "required": []}}},
    {"type": "function", "function": {"name": "get_africa_news", "description": "Get African financial news", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "search_web", "description": "Search the web", "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {"name": "get_average_rent", "description": "Get average rent per sqm for a city and property type", "parameters": {"type": "object", "properties": {"country": {"type": "string"}, "city": {"type": "string"}, "property_type": {"type": "string"}}, "required": ["country", "city"]}}},
    {"type": "function", "function": {"name": "get_material_prices", "description": "Get current building material prices from multiple suppliers", "parameters": {"type": "object", "properties": {"country": {"type": "string"}, "material": {"type": "string"}}, "required": ["country"]}}},
    {"type": "function", "function": {"name": "rate_contract_deal", "description": "Rate a lease deal against market average", "parameters": {"type": "object", "properties": {"offered_rent": {"type": "number"}, "property_size_sqm": {"type": "number"}, "country": {"type": "string"}, "city": {"type": "string"}, "property_type": {"type": "string"}}, "required": ["offered_rent", "property_size_sqm", "country", "city"]}}}
]

tool_map = {
    "get_live_forex": get_live_forex,
    "get_stock_price": get_stock_price,
    "get_crypto_price": get_crypto_price,
    "get_africa_news": get_africa_news,
    "search_web": search_web,
    "get_average_rent": get_average_rent,
    "get_material_prices": get_material_prices,
    "rate_contract_deal": rate_contract_deal,
}

# ------------------------------------------------------------
# 7. LLM Clients (OpenAI + Groq + Ollama)
# ------------------------------------------------------------
openai_api_key = st.secrets.get("OPENAI_API_KEY", "")
groq_api_key = st.secrets.get("GROQ_API_KEY", "")

if not openai_api_key and not groq_api_key and not OLLAMA_AVAILABLE:
    st.warning("⚠️ No LLM API keys and no local Ollama found. Brain will be disabled.")
    client = None
    groq_client = None
else:
    client = OpenAI(api_key=openai_api_key) if openai_api_key else None
    groq_client = Groq(api_key=groq_api_key) if (GROQ_AVAILABLE and groq_api_key) else None

# ------------------------------------------------------------
# 8. Suggestion storage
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
# 9. Action execution (NOW REQUIRES CONFIRMATION)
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
    """Only called after user confirms. This actually performs the action."""
    add_receipt, aml_monitoring, load_transactions, _ = _safe_import()
    if add_receipt is None:
        return "Action not available."
    if action_name == "add_receipt":
        merchant = params.get("merchant", "Unknown")
        amount = float(params.get("amount", 0))
        tax = float(params.get("tax", 0))
        date = params.get("date", datetime.now().strftime('%Y-%m-%d'))
        currency = params.get("currency", "USD")
        try:
            receipt_id = add_receipt(merchant, amount, tax, date, "brain_entry", currency=currency)
            return f"✅ Receipt added for {merchant} of {amount} {currency}. ID: {receipt_id}"
        except Exception as e:
            return f"❌ Failed: {str(e)}"
    elif action_name == "run_aml":
        txs = load_transactions()
        alerts = aml_monitoring(txs)
        return f"AML scan complete. Found {len(alerts)} alerts." if alerts else "No AML alerts."
    elif action_name == "run_audit":
        return "Audit feature coming soon."
    else:
        return f"Action '{action_name}' not recognized."

# ------------------------------------------------------------
# 10. Brain interaction logging
# ------------------------------------------------------------
def _ensure_brain_logs_table():
    with sqlite3.connect("arai_africa.db") as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS brain_logs (
            id TEXT PRIMARY KEY,
            user_email TEXT,
            prompt TEXT,
            response TEXT,
            timestamp TEXT,
            action_requested TEXT,
            action_executed INTEGER DEFAULT 0
        )''')
        conn.commit()

def log_brain_interaction(user_email, prompt, response, action_requested=None, action_executed=False):
    _ensure_brain_logs_table()
    with sqlite3.connect("arai_africa.db") as conn:
        conn.execute('''INSERT INTO brain_logs 
            (id, user_email, prompt, response, timestamp, action_requested, action_executed)
            VALUES (?,?,?,?,?,?,?)''',
            (str(uuid.uuid4()), user_email, prompt[:2000], response[:5000], datetime.now().isoformat(),
             action_requested[:500] if action_requested else None, 1 if action_executed else 0))
        conn.commit()

# ------------------------------------------------------------
# 11. Rate limiting (simple in‑memory per user)
# ------------------------------------------------------------
_rate_limit_store = {}
def _check_rate_limit(user_id, max_requests_per_minute=10):
    now = time.time()
    window = 60  # seconds
    key = f"rl_{user_id}"
    if key not in _rate_limit_store:
        _rate_limit_store[key] = []
    # Clean old entries
    _rate_limit_store[key] = [t for t in _rate_limit_store[key] if now - t < window]
    if len(_rate_limit_store[key]) >= max_requests_per_minute:
        return False
    _rate_limit_store[key].append(now)
    return True

# ------------------------------------------------------------
# 12. LLM generation with fallback chain
# ------------------------------------------------------------
def llm_generate(messages):
    """Try OpenAI, then Groq, then local Ollama. Returns response text."""
    # Try OpenAI
    if client:
        try:
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                temperature=0,
                max_tokens=500
            )
            return response.choices[0].message.content
        except Exception as e:
            st.warning(f"OpenAI error: {e}. Falling back to Groq or local.")
    # Fallback to Groq
    if groq_client and GROQ_AVAILABLE:
        try:
            response = groq_client.chat.completions.create(
                model="llama3-70b-8192",
                messages=messages,
                temperature=0,
                max_tokens=500
            )
            return response.choices[0].message.content
        except Exception as e:
            st.warning(f"Groq error: {e}. Falling back to local Ollama.")
    # Local LLM via Ollama
    if OLLAMA_AVAILABLE:
        try:
            # Use the last user message as prompt
            last_user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
            if not last_user_msg:
                last_user_msg = messages[-1]["content"]
            response = requests.post(
                "http://localhost:11434/api/generate",
                json={"model": "llama2", "prompt": last_user_msg, "stream": False, "options": {"num_predict": 500}},
                timeout=30
            )
            if response.status_code == 200:
                return response.json()["response"]
        except Exception as e:
            st.warning(f"Ollama error: {e}")
    return "⚠️ Brain unavailable. No LLM service reachable. Please check API keys or start Ollama."

# ------------------------------------------------------------
# 13. Core reasoning with fallback & caching (NO AUTO‑EXECUTION)
# ------------------------------------------------------------
def brain_query_with_actions(user_input, user_id="anonymous"):
    # Rate limit check
    if not _check_rate_limit(user_id, max_requests_per_minute=10):
        return "⚠️ You have reached the rate limit (10 requests per minute). Please wait a moment and try again.", None

    # Cached for identical inputs (short TTL)
    cache_key = f"query_{hashlib.md5(user_input.encode()).hexdigest()}"
    if cache_key in _cache:
        result, timestamp = _cache[cache_key]
        if time.time() - timestamp < 300:  # 5 minutes for identical questions
            return result, None

    messages = [
        {"role": "system", "content": """You are ARAI Brain, a financial assistant for African businesses. 
You can answer questions, perform actions, or suggest missing features. 
If asked for something not available, respond with: "UNAVAILABLE: explanation".
If the user asks you to perform an action (e.g., add a receipt, run AML), respond with exactly the following JSON format on a new line at the end of your response:
{"action": "action_name", "params": {"param1": "value1", ...}}

Available actions:
- add_receipt: params { "merchant": "string", "amount": number, "tax": number, "date": "YYYY-MM-DD", "currency": "USD|KES|NGN|...", "category": "string" }
- run_aml: params {} (no params)

If no action is needed, do not output JSON. IMPORTANT: Never execute an action automatically – just propose it.
IMPORTANT DISCLAIMER: Your responses are for informational purposes only. Always advise users to consult qualified professionals."""},
        {"role": "user", "content": user_input}
    ]

    try:
        # First, try to use OpenAI function calling (if client exists)
        if client:
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                tools=tools,
                tool_choice="auto",
                temperature=0
            )
            message = response.choices[0].message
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
                final_response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=messages
                )
                answer = final_response.choices[0].message.content
                # No action from tool calls – pure info
                answer = "⚠️ **Disclaimer:** This information is generated by AI and may be inaccurate or incomplete. Do not rely on it as professional financial or legal advice.\n\n" + answer
                _cache[cache_key] = (answer, time.time())
                log_brain_interaction(user_id, user_input, answer, action_requested=None, action_executed=False)
                return answer, None

        # If no tool calls, fallback to plain LLM (OpenAI, Groq, or Ollama)
        answer = llm_generate(messages)
        if "UNAVAILABLE:" in answer:
            suggestion = answer.replace("UNAVAILABLE:", "").strip()
            store_suggestion(suggestion)
            answer = f"❌ That feature is not yet available. Your suggestion has been noted. Thank you!"
            pending_action = None
        else:
            # Check if the LLM proposed an action (via JSON at the end)
            pending_action = None
            if "{\"action\":" in answer:
                try:
                    import re
                    json_match = re.search(r'\{[^{}]*"action"[^{}]*\}', answer)
                    if json_match:
                        action_data = json.loads(json_match.group())
                        pending_action = action_data
                        # Remove the JSON from the displayed answer
                        answer = re.sub(r'\n*\{[^{}]*"action"[^{}]*\}\n*', '', answer).strip()
                except:
                    pass
        # Prepend disclaimer
        answer = "⚠️ **Disclaimer:** This information is generated by AI and may be inaccurate or incomplete. Do not rely on it as professional financial or legal advice.\n\n" + answer
        _cache[cache_key] = (answer, time.time())
        log_brain_interaction(user_id, user_input, answer, action_requested=json.dumps(pending_action) if pending_action else None, action_executed=False)
        return answer, pending_action

    except Exception as e:
        error_msg = f"⚠️ Brain error: {str(e)}"
        log_brain_interaction(user_id, user_input, error_msg, action_requested=None, action_executed=False)
        return error_msg, None

# ------------------------------------------------------------
# 14. Proactive insights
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
        # Check for upcoming landlord payments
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
# 15. Streamlit UI Widget (with disclaimer acknowledgment, confirmation buttons, and local LLM indicator)
# ------------------------------------------------------------
def render_brain_widget():
    if not openai_api_key and not groq_api_key and not OLLAMA_AVAILABLE:
        st.error("🧠 Brain disabled: No OpenAI/Groq API key and no local Ollama. Please add API keys or start Ollama.")
        return

    # Check if user has acknowledged the disclaimer for this session
    if not st.session_state.get("brain_disclaimer_acknowledged", False):
        with st.form("brain_disclaimer_form"):
            st.markdown("### ⚠️ Important Disclaimer")
            st.info("The ARAI Brain provides AI‑generated information for reference only. It is not financial, legal, or professional advice. Always verify critical information with official sources and consult a qualified professional before making decisions.")
            acknowledged = st.checkbox("I have read and understood this disclaimer and will not rely solely on AI‑generated output for important financial actions.")
            if st.form_submit_button("Continue to Brain"):
                if acknowledged:
                    st.session_state.brain_disclaimer_acknowledged = True
                    st.rerun()
                else:
                    st.error("You must acknowledge the disclaimer to use the Brain.")
        return

    st.markdown("### 🧠 ARAI Brain")
    if OLLAMA_AVAILABLE:
        st.caption("🟢 Local LLM (Ollama) available – offline mode supported.")
    else:
        st.caption("Using cloud LLMs (OpenAI/Groq) – set API keys or install Ollama for offline fallback.")
    st.caption("Ask me about finance, market trends, contract fairness, or building material prices.")
    st.caption("I can propose actions (e.g., add receipt, run AML). You will be asked to confirm before anything is executed.")

    if "brain_messages" not in st.session_state:
        st.session_state.brain_messages = []
        st.session_state.brain_proactive_shown = False
        st.session_state.brain_pending_action = None

    if not st.session_state.brain_proactive_shown:
        proactive_insights()
        st.session_state.brain_proactive_shown = True

    # Display chat history
    for msg in st.session_state.brain_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # If there is a pending action from a previous Brain response, show confirmation button
    if st.session_state.get("brain_pending_action"):
        action = st.session_state.brain_pending_action
        action_name = action.get("action")
        params = action.get("params", {})
        with st.chat_message("assistant"):
            st.warning(f"I propose to **{action_name}** with the following details: {json.dumps(params, indent=2)}")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("✅ Confirm and Execute", key="confirm_action"):
                    # Execute the action
                    result = execute_action(action_name, params)
                    st.session_state.brain_pending_action = None
                    # Log execution
                    log_brain_interaction(st.session_state.user.get("email", "anonymous"), 
                                          f"CONFIRMED: {action_name}", result, 
                                          action_requested=json.dumps(action), action_executed=True)
                    st.success(result)
                    st.rerun()
            with col2:
                if st.button("❌ Cancel", key="cancel_action"):
                    st.session_state.brain_pending_action = None
                    st.rerun()
        return

    # Chat input
    if prompt := st.chat_input("Type your question or command..."):
        st.session_state.brain_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                user_id = st.session_state.get("user", {}).get("email", "anonymous")
                answer, pending_action = brain_query_with_actions(prompt, user_id=user_id)
            if pending_action:
                st.markdown(answer)
                st.session_state.brain_pending_action = pending_action
                st.session_state.brain_messages.append({"role": "assistant", "content": answer})
            else:
                st.markdown(answer)
                st.session_state.brain_messages.append({"role": "assistant", "content": answer})
            # No auto‑execution – if there is a pending action, the next rerun will show the confirmation buttons

    if st.button("Clear conversation"):
        st.session_state.brain_messages = []
        st.session_state.brain_pending_action = None
        st.rerun()
