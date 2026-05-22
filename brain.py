"""
brain.py – ARAI Africa's intelligent co‑pilot
Includes:
- Live market data (forex, stocks, crypto, news, web search)
- Market intelligence (rent, material prices, deal rating)
- OpenAI + Groq fallback (optional – if groq installed)
- Caching for repeated queries
- Feature suggestion storage
- Action execution (add receipt, run AML, etc.)
- Proactive insights
- Streamlit chat widget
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
# 2. Caching utility (simple in‑memory TTL cache)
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
# 3. Live data fetching (with caching)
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
# 4. Market intelligence functions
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
# 5. Tool definitions for OpenAI function calling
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
# 6. LLM Clients (OpenAI + optional Groq fallback)
# ------------------------------------------------------------
openai_api_key = st.secrets.get("OPENAI_API_KEY", "")
groq_api_key = st.secrets.get("GROQ_API_KEY", "")

if not openai_api_key and not groq_api_key:
    st.warning("⚠️ No LLM API keys found. Brain will be disabled.")
    client = None
    groq_client = None
else:
    client = OpenAI(api_key=openai_api_key) if openai_api_key else None
    groq_client = Groq(api_key=groq_api_key) if (GROQ_AVAILABLE and groq_api_key) else None

# ------------------------------------------------------------
# 7. Suggestion storage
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
# 8. Action execution (calls internal ARAI functions)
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
        return "Action not available."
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
        return f"AML scan complete. Found {len(alerts)} alerts." if alerts else "No AML alerts."
    elif action_name == "run_audit":
        return "Audit feature coming soon."
    else:
        return f"Action '{action_name}' not recognized."

# ------------------------------------------------------------
# 9. Core reasoning with fallback & caching
# ------------------------------------------------------------
def llm_generate(messages):
    """Try OpenAI first, then Groq if available. Returns response text."""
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
            st.warning(f"OpenAI error: {e}. Falling back to Groq if available.")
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
            return f"⚠️ Brain error: {str(e)}"
    return "⚠️ Brain unavailable. Please set an API key."

# Rate limiting: simple in‑memory counter per user (per session)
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

def brain_query_with_actions(user_input, user_id="anonymous"):
    # Rate limit check
    if not _check_rate_limit(user_id, max_requests_per_minute=10):
        return "⚠️ You have reached the rate limit (10 requests per minute). Please wait a moment and try again."

    # Cached for identical inputs (short TTL)
    cache_key = f"query_{hashlib.md5(user_input.encode()).hexdigest()}"
    if cache_key in _cache:
        result, timestamp = _cache[cache_key]
        if time.time() - timestamp < 300:  # 5 minutes for identical questions
            return result

    messages = [
        {"role": "system", "content": """You are ARAI Brain, a financial assistant for African businesses. 
You can answer questions, perform actions, or suggest missing features. 
If asked for something not available, respond with: "UNAVAILABLE: explanation".
IMPORTANT DISCLAIMER: Your responses are for informational purposes only. 
Do not provide specific financial, legal, or investment advice. 
Always advise users to consult qualified professionals before making financial decisions."""},
        {"role": "user", "content": user_input}
    ]

    try:
        # First, try to use OpenAI function calling (only if OpenAI client exists)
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
                # Prepend disclaimer
                answer = "⚠️ **Disclaimer:** This information is generated by AI and may be inaccurate or incomplete. Do not rely on it as professional financial or legal advice.\n\n" + answer
                _cache[cache_key] = (answer, time.time())
                return answer

        # If no tool calls or no OpenAI, fallback to plain LLM (OpenAI or Groq)
        answer = llm_generate(messages)
        if "UNAVAILABLE:" in answer:
            suggestion = answer.replace("UNAVAILABLE:", "").strip()
            store_suggestion(suggestion)
            answer = f"❌ That feature is not yet available. Your suggestion has been noted. Thank you!"
        # Prepend disclaimer to every answer
        answer = "⚠️ **Disclaimer:** This information is generated by AI and may be inaccurate or incomplete. Do not rely on it as professional financial or legal advice.\n\n" + answer
        _cache[cache_key] = (answer, time.time())
        return answer

    except Exception as e:
        return f"⚠️ Brain error: {str(e)}"

# ------------------------------------------------------------
# 10. Proactive insights (unchanged)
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
# 11. Streamlit UI Widget
# ------------------------------------------------------------
def render_brain_widget():
    if not openai_api_key and not groq_api_key:
        st.error("🧠 Brain disabled: No OpenAI or Groq API key. Please add OPENAI_API_KEY or GROQ_API_KEY to secrets.toml.")
        return

    st.markdown("### 🧠 ARAI Brain")
    st.caption("Ask me about finance, market trends, contract fairness, or building material prices.")
    st.info("⚠️ **Important:** The Brain provides AI‑generated information for reference only. Always verify critical financial data with official sources and consult a qualified professional before making decisions.")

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
                user_id = st.session_state.get("user", {}).get("email", "anonymous")
                answer = brain_query_with_actions(prompt, user_id=user_id)
            st.markdown(answer)

        st.session_state.brain_messages.append({"role": "assistant", "content": answer})

    if st.button("Clear conversation"):
        st.session_state.brain_messages = []
        st.rerun()
