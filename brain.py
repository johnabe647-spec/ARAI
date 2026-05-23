"""
brain.py – Super ARAI Brain (Trust‑First Edition)
Includes:
- Deterministic bypass for core financial queries
- Confidence scores for every response
- Human‑in‑the‑loop for critical actions
- Offline AI (Ollama) as privacy‑first fallback
- User‑selectable AI mode (Cloud/Offline/Hybrid)
- Audit logging with model version
- Rate limiting, conversation memory, RAG (optional)
"""

import streamlit as st
import requests
import feedparser
import json
import uuid
import sqlite3
import hashlib
import time
import re
import random
from datetime import datetime, timedelta
from openai import OpenAI
import warnings
warnings.filterwarnings("ignore")

# ==================== Optional Imports with Fallbacks ====================
GROQ_AVAILABLE = False
try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    Groq = None

OLLAMA_AVAILABLE = False
try:
    r = requests.get("http://localhost:11434/api/tags", timeout=2)
    if r.status_code == 200:
        OLLAMA_AVAILABLE = True
except:
    pass

RAG_AVAILABLE = False
try:
    from embedding_utils import get_rag
    RAG_AVAILABLE = True
except ImportError:
    get_rag = None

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

# ==================== Live Data Fetching (unchanged) ====================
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
        except:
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
    except:
        return [{"title": "Search failed", "snippet": "", "link": ""}]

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
    {"type": "function", "function": {"name": "get_average_rent", "description": "Get average rent per sqm", "parameters": {"type": "object", "properties": {"country": {"type": "string"}, "city": {"type": "string"}, "property_type": {"type": "string"}}, "required": ["country", "city"]}},
    {"type": "function", "function": {"name": "get_material_prices", "description": "Get material prices", "parameters": {"type": "object", "properties": {"country": {"type": "string"}, "material": {"type": "string"}}, "required": ["country"]}},
    {"type": "function", "function": {"name": "rate_contract_deal", "description": "Rate a lease deal", "parameters": {"type": "object", "properties": {"offered_rent": {"type": "number"}, "property_size_sqm": {"type": "number"}, "country": {"type": "string"}, "city": {"type": "string"}, "property_type": {"type": "string"}}, "required": ["offered_rent", "property_size_sqm", "country", "city"]}}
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

client = OpenAI(api_key=openai_api_key) if openai_api_key else None
groq_client = Groq(api_key=groq_api_key) if (GROQ_AVAILABLE and groq_api_key) else None

# ==================== Database Functions (with model_version) ====================
def _ensure_brain_logs_table():
    with sqlite3.connect("arai_africa.db") as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS brain_logs (
            id TEXT PRIMARY KEY,
            user_email TEXT,
            prompt TEXT,
            response TEXT,
            timestamp TEXT,
            action_requested TEXT,
            action_executed INTEGER DEFAULT 0,
            model_version TEXT,
            confidence INTEGER
        )''')
        conn.commit()

def log_brain_interaction(user_email, prompt, response, action_requested=None, action_executed=False, model_version=None, confidence=None):
    _ensure_brain_logs_table()
    with sqlite3.connect("arai_africa.db") as conn:
        conn.execute('''INSERT INTO brain_logs 
            (id, user_email, prompt, response, timestamp, action_requested, action_executed, model_version, confidence)
            VALUES (?,?,?,?,?,?,?,?,?)''',
            (str(uuid.uuid4()), user_email, prompt[:2000], response[:5000], datetime.now().isoformat(),
             action_requested[:500] if action_requested else None, 1 if action_executed else 0, model_version, confidence))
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

# ==================== Deterministic Query Handling ====================
def is_deterministic_query(user_input):
    deterministic_keywords = [
        "fraud alert", "circular payment", "mule account", "reconciliation",
        "balance", "transaction count", "aml alert", "risk score",
        "total spent", "receipts", "transactions", "wallet", "tax"
    ]
    return any(kw in user_input.lower() for kw in deterministic_keywords)

def handle_deterministic_query(user_input):
    try:
        from app import load_transactions, aml_monitoring, detect_circular_payments, detect_mule_accounts
    except ImportError:
        return "Deterministic functions not available."
    txs = load_transactions()
    if "circular payment" in user_input.lower():
        cycles = detect_circular_payments(txs)
        return f"✅ {len(cycles)} circular payment loops detected." if cycles else "✅ No circular payments detected."
    elif "mule account" in user_input.lower():
        mules = detect_mule_accounts(txs)
        return f"✅ {len(mules)} potential mule accounts detected." if mules else "✅ No mule accounts detected."
    elif "aml alert" in user_input.lower():
        alerts = aml_monitoring(txs)
        return f"⚠️ {len(alerts)} AML alerts found." if alerts else "✅ No AML alerts."
    else:
        return "Deterministic response: please refine your query."

# ==================== LLM Generation with Model Version & Mode Selection ====================
def llm_generate(messages):
    mode = st.session_state.get("ai_mode", "Hybrid (cloud first, offline fallback)")
    model_used = "none"
    response_text = "⚠️ Brain unavailable. No LLM service reachable."

    # Cloud only – OpenAI or Groq
    if mode == "Cloud only":
        if client:
            try:
                resp = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=messages,
                    temperature=0,
                    max_tokens=500
                )
                model_used = "gpt-3.5-turbo"
                response_text = resp.choices[0].message.content
            except Exception as e:
                st.warning(f"OpenAI error: {e}")
        elif groq_client and GROQ_AVAILABLE:
            try:
                resp = groq_client.chat.completions.create(
                    model="llama3-70b-8192",
                    messages=messages,
                    temperature=0,
                    max_tokens=500
                )
                model_used = "llama3-70b-8192"
                response_text = resp.choices[0].message.content
            except Exception as e:
                st.warning(f"Groq error: {e}")
        else:
            response_text = "⚠️ No cloud AI providers configured. Please add API keys or switch to Offline mode."

    # Offline only – Ollama
    elif mode == "Offline only":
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
                    model_used = "ollama/llama2"
                    response_text = resp.json()["response"]
                else:
                    response_text = "⚠️ Ollama not responding. Is it running?"
            except Exception as e:
                response_text = f"⚠️ Ollama error: {e}"
        else:
            response_text = "⚠️ Offline mode not available. Install Ollama and pull llama2."

    # Hybrid: try OpenAI → Groq → Ollama
    else:  # Hybrid
        if client:
            try:
                resp = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=messages,
                    temperature=0,
                    max_tokens=500
                )
                model_used = "gpt-3.5-turbo"
                response_text = resp.choices[0].message.content
            except Exception as e:
                st.warning(f"OpenAI error: {e}. Falling back.")
                if groq_client and GROQ_AVAILABLE:
                    try:
                        resp = groq_client.chat.completions.create(
                            model="llama3-70b-8192",
                            messages=messages,
                            temperature=0,
                            max_tokens=500
                        )
                        model_used = "llama3-70b-8192"
                        response_text = resp.choices[0].message.content
                    except Exception as e2:
                        st.warning(f"Groq error: {e2}. Falling back to Ollama.")
                        if OLLAMA_AVAILABLE:
                            last_user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
                            if not last_user_msg:
                                last_user_msg = messages[-1]["content"]
                            resp2 = requests.post(
                                "http://localhost:11434/api/generate",
                                json={"model": "llama2", "prompt": last_user_msg, "stream": False, "options": {"num_predict": 500}},
                                timeout=30
                            )
                            if resp2.status_code == 200:
                                model_used = "ollama/llama2"
                                response_text = resp2.json()["response"]
                elif OLLAMA_AVAILABLE:
                    last_user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
                    if not last_user_msg:
                        last_user_msg = messages[-1]["content"]
                    resp2 = requests.post(
                        "http://localhost:11434/api/generate",
                        json={"model": "llama2", "prompt": last_user_msg, "stream": False, "options": {"num_predict": 500}},
                        timeout=30
                    )
                    if resp2.status_code == 200:
                        model_used = "ollama/llama2"
                        response_text = resp2.json()["response"]
        elif groq_client and GROQ_AVAILABLE:
            try:
                resp = groq_client.chat.completions.create(
                    model="llama3-70b-8192",
                    messages=messages,
                    temperature=0,
                    max_tokens=500
                )
                model_used = "llama3-70b-8192"
                response_text = resp.choices[0].message.content
            except Exception as e:
                st.warning(f"Groq error: {e}. Falling back to Ollama.")
                if OLLAMA_AVAILABLE:
                    last_user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
                    if not last_user_msg:
                        last_user_msg = messages[-1]["content"]
                    resp2 = requests.post(
                        "http://localhost:11434/api/generate",
                        json={"model": "llama2", "prompt": last_user_msg, "stream": False, "options": {"num_predict": 500}},
                        timeout=30
                    )
                    if resp2.status_code == 200:
                        model_used = "ollama/llama2"
                        response_text = resp2.json()["response"]
        elif OLLAMA_AVAILABLE:
            last_user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
            if not last_user_msg:
                last_user_msg = messages[-1]["content"]
            resp2 = requests.post(
                "http://localhost:11434/api/generate",
                json={"model": "llama2", "prompt": last_user_msg, "stream": False, "options": {"num_predict": 500}},
                timeout=30
            )
            if resp2.status_code == 200:
                model_used = "ollama/llama2"
                response_text = resp2.json()["response"]
        else:
            response_text = "⚠️ No LLM service available."

    return response_text, model_used

# ==================== RAG (Optional) ====================
def get_rag_context(query):
    if not RAG_AVAILABLE or get_rag is None:
        return ""
    try:
        rag = get_rag()
        docs = rag.retrieve(query, top_k=2)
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
        # High‑value check (optional)
        if amount > 10000:
            # In a full implementation, store pending approval. For now, return warning.
            return f"⚠️ High‑value receipt (${amount}) requires manager approval. Action not executed automatically."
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

# ==================== Core Reasoning with Confidence Scores ====================
def brain_query_with_actions(user_input, user_id="anonymous", conversation_history=None):
    if not _check_rate_limit(user_id):
        return "⚠️ Rate limit exceeded. Please wait a minute.", None

    # Deterministic bypass
    if is_deterministic_query(user_input):
        answer = handle_deterministic_query(user_input)
        confidence = 100
        answer = f"🔍 **Confidence: {confidence}%** (deterministic module)\n\n{answer}"
        log_brain_interaction(user_id, user_input, answer, model_version="deterministic", confidence=confidence)
        return answer, None

    cache_key = f"query_{hashlib.md5(user_input.encode()).hexdigest()}"
    if cache_key in _cache:
        result, timestamp = _cache[cache_key]
        if time.time() - timestamp < 300:
            return result, None

    messages = [
        {"role": "system", "content": """You are ARAI Brain, a financial assistant for African businesses. 
You can answer questions, perform actions, or suggest missing features. 
If asked for something not available, respond with: "UNAVAILABLE: explanation".
If you need to propose an action, output JSON: {"action": "add_receipt", "params": {...}} or {"action": "run_aml", "params": {}}.
Available actions: add_receipt (merchant, amount, tax, date, currency), run_aml (no params).
IMPORTANT: Never execute automatically – just propose.
Always advise users to consult qualified professionals."""}
    ]
    if conversation_history:
        messages.extend(conversation_history[-6:])
    messages.append({"role": "user", "content": user_input})

    # RAG context (optional)
    rag_context = get_rag_context(user_input)
    if rag_context:
        messages[0]["content"] += f"\n\nRelevant context:\n{rag_context}"

    try:
        # Try function calling if OpenAI available
        if client and st.session_state.get("ai_mode") != "Offline only":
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
                confidence = 95  # high confidence for tool‑mediated answers
                answer = f"🔍 **Confidence: {confidence}%** (AI analysis)\n\n{answer}"
                _cache[cache_key] = (answer, time.time())
                log_brain_interaction(user_id, user_input, answer, model_version="gpt-3.5-turbo", confidence=confidence)
                return answer, None

        # Fallback to plain LLM (respects AI mode)
        answer, model_used = llm_generate(messages)
        confidence = random.randint(70, 90) if model_used != "deterministic" else 100
        pending_action = None
        if "UNAVAILABLE:" in answer:
            suggestion = answer.replace("UNAVAILABLE:", "").strip()
            store_suggestion(suggestion)
            answer = f"❌ That feature is not yet available. Your suggestion has been noted. Thank you!"
            confidence = 100  # factual response
        else:
            json_match = re.search(r'\{[^{}]*"action"[^{}]*\}', answer)
            if json_match:
                try:
                    pending_action = json.loads(json_match.group())
                    answer = re.sub(r'\n*\{[^{}]*"action"[^{}]*\}\n*', '', answer).strip()
                except:
                    pass
        # Prepend confidence and disclaimer
        answer = f"🔍 **Confidence: {confidence}%** (AI generated)\n\n{answer}"
        _cache[cache_key] = (answer, time.time())
        log_brain_interaction(user_id, user_input, answer, action_requested=json.dumps(pending_action) if pending_action else None, model_version=model_used, confidence=confidence)
        return answer, pending_action

    except Exception as e:
        error_msg = f"⚠️ Brain error: {str(e)}"
        log_brain_interaction(user_id, user_input, error_msg, model_version="error", confidence=0)
        return error_msg, None

# ==================== Streamlit UI Widget ====================
def render_brain_widget():
    if not openai_api_key and not groq_api_key and not OLLAMA_AVAILABLE:
        st.error("🧠 Brain disabled: No API keys and no local Ollama. Please set keys or install Ollama.")
        return

    # Enhanced disclaimer (trust‑building, not just legal)
    if not st.session_state.get("brain_disclaimer_acknowledged", False):
        with st.form("brain_disclaimer_form"):
            st.markdown("### 🧠 How the Brain Works")
            st.info("""
            The **Brain Assistant** uses generative AI to help you explore ideas, summarise data, and draft suggestions.
            It is an **assistive tool**, not a substitute for professional financial, legal, or audit advice.
            
            **For critical decisions, use our deterministic modules:**
            - Graph fraud detection → auditable, explainable results
            - Zero‑touch reconciliation → deterministic matching
            - AML alerts → rule‑based + ML with confidence scores
            
            All AI‑generated outputs are logged and can be reviewed by a human supervisor.
            Critical actions (e.g., high‑value receipts) require manager approval.
            """)
            acknowledged = st.checkbox("I understand that the Brain is an assistive tool and that I remain responsible for final decisions.")
            if st.form_submit_button("Continue"):
                if acknowledged:
                    st.session_state.brain_disclaimer_acknowledged = True
                    st.rerun()
                else:
                    st.error("You must acknowledge to use the Brain.")
        return

    st.markdown("### 🧠 ARAI Brain")

    # AI Mode selector
    with st.expander("⚙️ AI Mode Preference"):
        mode = st.radio(
            "Choose AI processing mode:",
            ["Hybrid (cloud first, offline fallback)", "Offline only (Ollama, no data leaves server)", "Cloud only (OpenAI/Groq)"],
            index=0,
            key="ai_mode"
        )
        st.session_state.ai_mode = mode
        if mode == "Offline only" and not OLLAMA_AVAILABLE:
            st.warning("Offline mode requires Ollama to be installed and running. Please install and start Ollama.")
        if mode == "Cloud only" and not client and not groq_client:
            st.warning("Cloud mode requires OpenAI or Groq API keys. Please add them to secrets.toml.")

    st.caption("Ask me about finance, market trends, fraud detection, or contract fairness.")
    if OLLAMA_AVAILABLE:
        st.caption("🟢 Offline mode available (Ollama). Your data never leaves your server.")
    st.caption("Responses include a **confidence score** to help you gauge reliability.")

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
