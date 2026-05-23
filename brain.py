"""
brain.py – Super ARAI Brain (Final)
Includes:
- Local RAG (sentence‑transformers) for context retrieval
- Conversation memory per session
- Offline LLM fallback (Ollama)
- Rate limiting, disclaimer acknowledgment, action confirmation
- Interaction logging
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

# ==================== Optional Imports ====================
try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    Groq = None

# Try to load local RAG
try:
    from embedding_utils import get_rag
    RAG_AVAILABLE = True
except ImportError:
    RAG_AVAILABLE = False

# Ollama (local LLM)
OLLAMA_AVAILABLE = False
try:
    response = requests.get("http://localhost:11434/api/tags", timeout=2)
    if response.status_code == 200:
        OLLAMA_AVAILABLE = True
except:
    pass

# ==================== Caching ====================
_cache = {}
_cache_ttl = 3600

def cached_call(key, func, *args, ttl=_cache_ttl, **kwargs):
    cache_key = f"{key}_{hashlib.md5(str(args).encode() + str(kwargs).encode()).hexdigest()}"
    if cache_key in _cache:
        result, timestamp = _cache[cache_key]
        if time.time() - timestamp < ttl:
            return result
    result = func(*args, **kwargs)
    _cache[cache_key] = (result, time.time())
    return result

# ==================== Live Data Fetching ====================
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

# ==================== Tool Definitions ====================
tools = [
    {"type": "function", "function": {"name": "get_live_forex", "description": "Get live exchange rate", "parameters": {"type": "object", "properties": {"from_curr": {"type": "string"}, "to_curr": {"type": "string"}}, "required": []}},
    {"type": "function", "function": {"name": "get_stock_price", "description": "Get stock price", "parameters": {"type": "object", "properties": {"symbol": {"type": "string"}}, "required": ["symbol"]}},
    {"type": "function", "function": {"name": "get_crypto_price", "description": "Get crypto price", "parameters": {"type": "object", "properties": {"coin_id": {"type": "string"}}, "required": []}},
    {"type": "function", "function": {"name": "get_africa_news", "description": "Get African financial news", "parameters": {"type": "object", "properties": {}, "required": []}},
    {"type": "function", "function": {"name": "search_web", "description": "Search the web", "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"type": "function", "function": {"name": "get_average_rent", "description": "Get average rent per sqm for a city and property type", "parameters": {"type": "object", "properties": {"country": {"type": "string"}, "city": {"type": "string"}, "property_type": {"type": "string"}}, "required": ["country", "city"]}},
    {"type": "function", "function": {"name": "get_material_prices", "description": "Get current building material prices from multiple suppliers", "parameters": {"type": "object", "properties": {"country": {"type": "string"}, "material": {"type": "string"}}, "required": ["country"]}},
    {"type": "function", "function": {"name": "rate_contract_deal", "description": "Rate a lease deal against market average", "parameters": {"type": "object", "properties": {"offered_rent": {"type": "number"}, "property_size_sqm": {"type": "number"}, "country": {"type": "string"}, "city": {"type": "string"}, "property_type": {"type": "string"}}, "required": ["offered_rent", "property_size_sqm", "country", "city"]}}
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

# ==================== LLM Clients ====================
openai_api_key = st.secrets.get("OPENAI_API_KEY", "")
groq_api_key = st.secrets.get("GROQ_API_KEY", "")

if not openai_api_key and not groq_api_key and not OLLAMA_AVAILABLE:
    st.warning("⚠️ No LLM API keys and no local Ollama found. Brain will be disabled.")
    client = None
    groq_client = None
else:
    client = OpenAI(api_key=openai_api_key) if openai_api_key else None
    groq_client = Groq(api_key=groq_api_key) if (GROQ_AVAILABLE and groq_api_key) else None

# ==================== Database Functions ====================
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

def store_suggestion(suggestion_text):
    with sqlite3.connect("arai_africa.db") as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS feature_suggestions
                 (id TEXT, user_email TEXT, suggestion TEXT, timestamp TEXT, status TEXT)''')
        user_email = st.session_state.get("user", {}).get("email", "anonymous")
        conn.execute("INSERT INTO feature_suggestions VALUES (?,?,?,?,?)",
                     (str(uuid.uuid4()), user_email, suggestion_text[:500], datetime.now().isoformat(), "pending"))
        conn.commit()

# ==================== Rate Limiting ====================
_rate_limit_store = {}
def _check_rate_limit(user_id, max_requests_per_minute=10):
    now = time.time()
    window = 60
    key = f"rl_{user_id}"
    if key not in _rate_limit_store:
        _rate_limit_store[key] = []
    _rate_limit_store[key] = [t for t in _rate_limit_store[key] if now - t < window]
    if len(_rate_limit_store[key]) >= max_requests_per_minute:
        return False
    _rate_limit_store[key].append(now)
    return True

# ==================== LLM Generation with Fallback ====================
def llm_generate(messages):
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
            st.warning(f"OpenAI error: {e}")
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
            st.warning(f"Groq error: {e}")
    if OLLAMA_AVAILABLE:
        try:
            last_user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
            if not last_user_msg:
                last_user_msg = messages[-1]["content"]
            resp = requests.post(
                "http://localhost:11434/api/generate",
                json={"model": "llama2", "prompt": last_user_msg, "stream": False, "options": {"num_predict": 500}},
                timeout=30
            )
            if resp.status_code == 200:
                return resp.json()["response"]
        except Exception as e:
            st.warning(f"Ollama error: {e}")
    return "⚠️ Brain unavailable. No LLM service reachable."

# ==================== RAG (Local) ====================
_rag_instance = None
def get_rag_context(query):
    global _rag_instance
    if not RAG_AVAILABLE:
        return ""
    if _rag_instance is None:
        _rag_instance = get_rag()
    try:
        docs = _rag_instance.retrieve(query, top_k=2)
        if docs:
            return "\n\n".join([d["text"] for d in docs])
    except:
        pass
    return ""

# ==================== Action Execution ====================
def _safe_import():
    try:
        from app import add_receipt, aml_monitoring, load_transactions, add_notification
        return add_receipt, aml_monitoring, load_transactions, add_notification
    except ImportError:
        try:
            from arai_africa import add_receipt, aml_monitoring, load_transactions, add_notification
            return add_receipt, aml_monitoring, load_transactions, add_notification
        except:
            return None, None, None, None

def execute_action(action_name, params=None):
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
    else:
        return f"Action '{action_name}' not recognized."

# ==================== Core Reasoning (with RAG & Memory) ====================
def brain_query_with_actions(user_input, user_id="anonymous", conversation_history=None):
    # Rate limit
    if not _check_rate_limit(user_id):
        return "⚠️ Rate limit exceeded. Please wait a minute.", None

    # Check cache for identical input (short TTL)
    cache_key = f"query_{hashlib.md5(user_input.encode()).hexdigest()}"
    if cache_key in _cache:
        result, timestamp = _cache[cache_key]
        if time.time() - timestamp < 300:
            return result, None

    # Build messages with conversation history (memory)
    messages = [
        {"role": "system", "content": """You are ARAI Brain, a financial assistant for African businesses. 
You can answer questions, perform actions, or suggest missing features. 
If asked for something not available, respond with: "UNAVAILABLE: explanation".
If the user asks you to perform an action, respond with JSON: {"action": "action_name", "params": {...}}
Available actions: add_receipt (merchant, amount, tax, date, currency), run_aml (no params).
IMPORTANT: Never execute an action automatically – just propose it.
Always advise users to consult qualified professionals."""}
    ]
    if conversation_history:
        messages.extend(conversation_history[-6:])  # keep last 3 exchanges
    messages.append({"role": "user", "content": user_input})

    # RAG retrieval
    rag_context = get_rag_context(user_input)
    if rag_context:
        messages[0]["content"] += f"\n\nRelevant context from past interactions:\n{rag_context}"

    try:
        # Try function calling with OpenAI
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
                final = client.chat.completions.create(model="gpt-3.5-turbo", messages=messages)
                answer = final.choices[0].message.content
                answer = "⚠️ **Disclaimer:** This information is generated by AI and may be inaccurate or incomplete. Do not rely on it as professional financial or legal advice.\n\n" + answer
                _cache[cache_key] = (answer, time.time())
                log_brain_interaction(user_id, user_input, answer)
                return answer, None

        # Fallback to plain LLM
        answer = llm_generate(messages)
        if "UNAVAILABLE:" in answer:
            suggestion = answer.replace("UNAVAILABLE:", "").strip()
            store_suggestion(suggestion)
            answer = f"❌ That feature is not yet available. Your suggestion has been noted. Thank you!"
            pending_action = None
        else:
            pending_action = None
            if "{\"action\":" in answer:
                try:
                    import re
                    json_match = re.search(r'\{[^{}]*"action"[^{}]*\}', answer)
                    if json_match:
                        pending_action = json.loads(json_match.group())
                        answer = re.sub(r'\n*\{[^{}]*"action"[^{}]*\}\n*', '', answer).strip()
                except:
                    pass
        answer = "⚠️ **Disclaimer:** This information is generated by AI and may be inaccurate or incomplete. Do not rely on it as professional financial or legal advice.\n\n" + answer
        _cache[cache_key] = (answer, time.time())
        log_brain_interaction(user_id, user_input, answer, action_requested=json.dumps(pending_action) if pending_action else None)
        return answer, pending_action
    except Exception as e:
        error_msg = f"⚠️ Brain error: {str(e)}"
        log_brain_interaction(user_id, user_input, error_msg)
        return error_msg, None

# ==================== Streamlit UI Widget ====================
def render_brain_widget():
    if not openai_api_key and not groq_api_key and not OLLAMA_AVAILABLE:
        st.error("🧠 Brain disabled: No API keys and no local Ollama. Please set keys or install Ollama.")
        return

    # Disclaimer acknowledgment
    if not st.session_state.get("brain_disclaimer_acknowledged", False):
        with st.form("brain_disclaimer_form"):
            st.markdown("### ⚠️ Important Disclaimer")
            st.info("The ARAI Brain provides AI‑generated information for reference only. It is not financial, legal, or professional advice. Always verify critical information.")
            acknowledged = st.checkbox("I have read and understood this disclaimer.")
            if st.form_submit_button("Continue"):
                if acknowledged:
                    st.session_state.brain_disclaimer_acknowledged = True
                    st.rerun()
                else:
                    st.error("You must acknowledge the disclaimer to use the Brain.")
        return

    st.markdown("### 🧠 ARAI Brain")
    if RAG_AVAILABLE:
        st.caption("✅ Local RAG active – I remember past context.")
    if OLLAMA_AVAILABLE:
        st.caption("🟢 Offline mode available (Ollama).")
    st.caption("Ask me about finance, market trends, fraud detection, or contract fairness.")

    if "brain_messages" not in st.session_state:
        st.session_state.brain_messages = []
        st.session_state.brain_pending_action = None

    # Display chat history
    for msg in st.session_state.brain_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Pending action confirmation
    if st.session_state.get("brain_pending_action"):
        action = st.session_state.brain_pending_action
        with st.chat_message("assistant"):
            st.warning(f"I propose to **{action.get('action')}** with: {json.dumps(action.get('params', {}), indent=2)}")
            col1, col2 = st.columns(2)
            if col1.button("✅ Confirm", key="confirm_action"):
                result = execute_action(action["action"], action.get("params"))
                st.session_state.brain_pending_action = None
                log_brain_interaction(st.session_state.user.get("email", "anonymous"), "CONFIRMED ACTION", result, action_requested=json.dumps(action), action_executed=True)
                st.success(result)
                st.rerun()
            if col2.button("❌ Cancel", key="cancel_action"):
                st.session_state.brain_pending_action = None
                st.rerun()
        return

    # Chat input
    prompt = st.chat_input("Type your question or command...")
    if prompt:
        st.session_state.brain_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                user_id = st.session_state.get("user", {}).get("email", "anonymous")
                # Pass recent conversation history (excluding the current user message)
                history = st.session_state.brain_messages[:-1] if len(st.session_state.brain_messages) > 1 else None
                answer, pending_action = brain_query_with_actions(prompt, user_id=user_id, conversation_history=history)
            if pending_action:
                st.markdown(answer)
                st.session_state.brain_pending_action = pending_action
            else:
                st.markdown(answer)
            st.session_state.brain_messages.append({"role": "assistant", "content": answer})

    if st.button("Clear conversation"):
        st.session_state.brain_messages = []
        st.session_state.brain_pending_action = None
        st.rerun()
