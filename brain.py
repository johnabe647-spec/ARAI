"""
brain.py – ARAI Africa's intelligent co‑pilot
Includes market intelligence: rent averages, material prices, deal rating.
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

# ==================== MARKET INTELLIGENCE FUNCTIONS ====================
def get_average_rent(country, city, property_type="office"):
    """
    Simulate fetching average rent per sqm for a given area.
    In production, integrate with Numbeo, Zillow API, or local real estate portals.
    """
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
    """
    Simulate fetching current material prices from multiple suppliers.
    In production, scrape local hardware store websites or use APIs.
    """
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
    """
    Compare offered rent with market average and return a rating.
    """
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

# ==================== EXISTING LIVE DATA FUNCTIONS ====================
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

# ==================== TOOL DEFINITIONS FOR OPENAI ====================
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

# ==================== OPENAI CLIENT ====================
openai_api_key = st.secrets.get("OPENAI_API_KEY", "")
if not openai_api_key:
    st.warning("⚠️ OpenAI API key missing. Brain disabled.")
    client = None
else:
    client = OpenAI(api_key=openai_api_key)

# ==================== SUGGESTION STORAGE ====================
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

# ==================== ACTION EXECUTION ====================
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

# ==================== CORE REASONING ====================
def brain_query_with_actions(user_input, user_id="anonymous"):
    if client is None:
        return "⚠️ Brain disabled: OpenAI API key missing."
    messages = [
        {"role": "system", "content": "You are ARAI Brain, an assistant inside a financial platform. You can answer questions, perform actions, or suggest missing features. Use the provided tools to fetch market data (rent averages, material prices) and rate deals. Respond helpfully."},
        {"role": "user", "content": user_input}
    ]
    try:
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
            return final_response.choices[0].message.content
        content = message.content or ""
        if "UNAVAILABLE:" in content:
            suggestion = content.replace("UNAVAILABLE:", "").strip()
            store_suggestion(suggestion)
            return f"❌ Feature not available. Suggestion noted."
        lower = user_input.lower()
        if "add receipt" in lower:
            ext = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": f"Extract merchant, amount, tax, date, currency from: {user_input}. Return JSON."}],
                response_format={"type": "json_object"}
            )
            try:
                params = json.loads(ext.choices[0].message.content)
                return f"✅ {execute_action('add_receipt', params)}"
            except:
                return "⚠️ Could not parse receipt details."
        elif "run aml" in lower:
            return f"✅ {execute_action('run_aml')}"
        elif "run audit" in lower:
            return f"✅ {execute_action('run_audit')}"
        return content
    except Exception as e:
        return f"⚠️ Brain error: {str(e)}"

# ==================== PROACTIVE INSIGHTS ====================
def proactive_insights():
    _, aml_monitoring, load_transactions, add_notification = _safe_import()
    if add_notification is None: return
    try:
        txs = load_transactions()
        alerts = aml_monitoring(txs)
        if alerts:
            add_notification("🧠 Brain Alert", f"Detected {len(alerts)} potential AML issues.", "warning")
    except: pass

# ==================== STREAMLIT UI WIDGET ====================
def render_brain_widget():
    if client is None:
        st.error("🧠 Brain disabled: OpenAI API key missing. Please add OPENAI_API_KEY to secrets.toml.")
        return
    st.markdown("### 🧠 ARAI Brain")
    st.caption("Ask me about finance, market trends, contract fairness, or building material prices.")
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
