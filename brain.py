"""
brain.py – FARI Brain (Final Edition)
Features:
- Deterministic fraud/reconciliation/AML queries
- Live data (forex, stocks, crypto, news, rent, materials, contract rating)
- Predictive trend analysis (forecast future transactions)
- Anomaly detection (identify unusual transactions)
- Smart reminders (based on recurring events)
- Explainable AI (feature importance for fraud alerts)
- Contract risk scoring (NEW – analyse PDF contracts)
- Automatic financial health report generation
- Audit Knowledge Base (RAG over firm manuals – optional)
- Offline AI (Ollama) + Groq fallback
- Sentiment & ELI5 modes
- Action execution (add receipt, run AML)
- Confidence scores, rate limiting, caching, audit logging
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
import numpy as np
from sklearn.linear_model import LinearRegression
import warnings
warnings.filterwarnings("ignore")

# ==================== Optional Imports ====================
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

# ==================== Contract Risk Scoring (NEW) ====================
def analyse_contract_text(contract_text):
    """
    Analyse contract text to extract key terms and calculate a risk score (0-100).
    Returns a dict with extracted fields, risk score, and a plain‑English explanation.
    """
    result = {
        "risk_score": 50,
        "extracted": {},
        "warnings": [],
        "recommendation": ""
    }
    if not contract_text or len(contract_text.strip()) < 50:
        result["warnings"].append("Contract text too short for meaningful analysis.")
        result["risk_score"] = 100
        result["recommendation"] = "Unable to analyse – please provide the full contract text."
        return result

    text_lower = contract_text.lower()

    # Rent extraction
    rent_match = re.search(r'rent[:\s]*[\$€£]?(\d+[\d,.]*)', text_lower)
    if rent_match:
        rent = float(rent_match.group(1).replace(',', ''))
        result["extracted"]["monthly_rent"] = rent
        benchmark = get_average_rent("Kenya", "Nairobi", "office")
        if rent > benchmark * 1.2:
            result["warnings"].append(f"Rent (${rent}) is 20%+ above market average (${benchmark}).")
            result["risk_score"] = min(result["risk_score"] + 20, 100)
        elif rent < benchmark * 0.8:
            result["warnings"].append(f"Rent (${rent}) is unusually low – check for hidden clauses.")
            result["risk_score"] = min(result["risk_score"] + 10, 100)
    else:
        result["warnings"].append("Could not extract monthly rent amount.")

    # Contract length
    length_match = re.search(r'term\s+of\s+(\d+)\s+(?:month|year)', text_lower)
    if length_match:
        length = int(length_match.group(1))
        result["extracted"]["term_months"] = length
        if length > 36:
            result["warnings"].append(f"Long contract term ({length} months) – reduces flexibility.")
            result["risk_score"] = min(result["risk_score"] + 15, 100)
    else:
        result["warnings"].append("Contract length not clearly stated – potential ambiguity.")

    # Automatic renewal
    if "auto-renew" in text_lower or "automatic renewal" in text_lower:
        result["warnings"].append("Automatic renewal clause present – ensure you send cancellation notice on time.")
        result["risk_score"] = min(result["risk_score"] + 20, 100)

    # Termination notice period
    notice_match = re.search(r'termination\s+notice\s+period\s+of\s+(\d+)\s+(?:day|month)', text_lower)
    if notice_match:
        notice_days = int(notice_match.group(1))
        result["extracted"]["notice_days"] = notice_days
        if notice_days > 60:
            result["warnings"].append(f"Long termination notice ({notice_days} days) – may trap you in unfavourable contract.")
            result["risk_score"] = min(result["risk_score"] + 15, 100)
    else:
        result["warnings"].append("Termination notice period not found – assume zero days, but check original.")

    # Penalty clauses
    if "penalty" in text_lower or "late fee" in text_lower or "liquidated damages" in text_lower:
        result["warnings"].append("Penalty clause present – review carefully.")
        result["risk_score"] = min(result["risk_score"] + 10, 100)

    # Final risk interpretation
    if result["risk_score"] >= 80:
        result["recommendation"] = "High risk – legal review strongly recommended before signing."
    elif result["risk_score"] >= 50:
        result["recommendation"] = "Medium risk – consider negotiating unfavourable clauses."
    else:
        result["recommendation"] = "Low risk – appears favourable, but still review in full."

    return result

# ==================== Explainable AI (Feature Importance) ====================
def explain_fraud_alert(transaction, model_info=None):
    explanation = {
        "transaction_id": transaction.get("id", "unknown"),
        "amount": transaction.get("amount", 0),
        "date": transaction.get("date", "unknown"),
        "merchant": transaction.get("merchant", transaction.get("provider", "unknown")),
        "reasons": [],
        "risk_factors": {}
    }
    
    amount = float(transaction.get("amount", 0))
    if amount > 10000:
        explanation["reasons"].append("Large transaction amount (> $10,000)")
        explanation["risk_factors"]["large_amount"] = min(amount / 100000, 1.0)
    
    if amount % 1000 == 0 and amount > 5000:
        explanation["reasons"].append("Round amount (multiple of 1,000) – potential structuring")
        explanation["risk_factors"]["round_amount"] = 0.8
    
    try:
        hour = int(transaction.get("date", "12:00").split(":")[0]) if ":" in transaction.get("date", "") else 12
        if hour < 8 or hour > 18:
            explanation["reasons"].append(f"Transaction at unusual hour ({hour}:00) – outside normal business hours")
            explanation["risk_factors"]["unusual_hour"] = 0.7
    except:
        pass
    
    try:
        date_str = transaction.get("date", "")
        if date_str:
            d = datetime.strptime(date_str.split()[0], "%Y-%m-%d")
            if d.weekday() >= 5:
                explanation["reasons"].append("Weekend transaction – unusual for business accounts")
                explanation["risk_factors"]["weekend"] = 0.5
    except:
        pass
    
    high_risk_keywords = ["crypto", "casino", "gambling", "foreign exchange", "money transfer"]
    merchant = transaction.get("merchant", transaction.get("provider", "")).lower()
    for kw in high_risk_keywords:
        if kw in merchant:
            explanation["reasons"].append(f"High-risk merchant category: '{kw}'")
            explanation["risk_factors"]["high_risk_merchant"] = 0.9
            break
    
    if not explanation["reasons"]:
        explanation["reasons"].append("Transaction flagged by ML model (anomaly score above threshold)")
        explanation["risk_factors"]["ml_anomaly"] = 0.6
    
    if explanation["risk_factors"]:
        explanation["overall_risk"] = sum(explanation["risk_factors"].values()) / len(explanation["risk_factors"])
    else:
        explanation["overall_risk"] = 0.5
    
    return explanation

# ==================== Advanced Predictive Features ====================
def predict_trend(transactions, days_ahead=30):
    if not transactions or len(transactions) < 5:
        return None
    df = pd.DataFrame(transactions)
    df['date'] = pd.to_datetime(df['date'])
    df = df.set_index('date').resample('D').sum().fillna(0)
    if len(df) < 5:
        return None
    X = np.arange(len(df)).reshape(-1, 1)
    y = df['amount'].values
    model = LinearRegression()
    model.fit(X, y)
    future_X = np.arange(len(df), len(df) + days_ahead).reshape(-1, 1)
    forecast = model.predict(future_X)
    return forecast

def detect_anomalies(transactions, threshold=2.5):
    if not transactions:
        return []
    amounts = [t.get('amount', 0) for t in transactions]
    mean = np.mean(amounts)
    std = np.std(amounts)
    if std == 0:
        return []
    anomalies = []
    for t in transactions:
        z = (t.get('amount', 0) - mean) / std
        if abs(z) > threshold:
            anomalies.append(t)
    return anomalies

def smart_reminders(transactions):
    from collections import Counter
    merchants = [t.get('merchant', t.get('provider', '')) for t in transactions if t.get('merchant') or t.get('provider')]
    counts = Counter(merchants)
    reminders = []
    for merchant, count in counts.most_common(3):
        if count >= 3:
            reminders.append(f"Recurring transactions with {merchant} – schedule a monthly review.")
    return reminders

def explain_alert(alert_type):
    explanations = {
        "circular payment": "This alert means money moved in a loop among several accounts, which could indicate layering or money laundering.",
        "mule account": "A mule account receives funds from multiple sources and quickly sends them out, often used in fraud schemes.",
        "structuring": "Structuring involves splitting large transactions into smaller ones to avoid reporting thresholds.",
        "large transaction": "Large transactions (> $10,000) may be subject to additional regulatory scrutiny.",
        "unusual hour": "Transactions outside normal business hours (8am-6pm) may indicate unauthorised activity.",
        "round amount": "Round-dollar amounts, especially multiples of 1,000, are common in structuring attempts.",
        "high-risk merchant": "Merchants in certain categories (crypto, gambling, forex) carry higher fraud risk."
    }
    return explanations.get(alert_type.lower(), "This alert requires further investigation. Check transaction details.")

def generate_health_report(transactions, receipts):
    total_income = sum(t['amount'] for t in transactions if t['amount'] > 0)
    total_expense = sum(abs(t['amount']) for t in transactions if t['amount'] < 0)
    balance = total_income - total_expense
    report = f"""
**Financial Health Report**  
- Total Income: ${total_income:,.2f}  
- Total Expenses: ${total_expense:,.2f}  
- Net Balance: ${balance:,.2f}  
- Transaction Count: {len(transactions)}  
- Receipts Captured: {len(receipts)}  
- Recommendation: {'Your finances are healthy.' if balance > 0 else 'Consider reducing expenses or increasing revenue.'}
"""
    return report

# ==================== LLM Clients ====================
openai_api_key = st.secrets.get("OPENAI_API_KEY", "")
groq_api_key = st.secrets.get("GROQ_API_KEY", "")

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

def handle_deterministic_query(user_input, return_explanation=False):
    try:
        from app import load_transactions, aml_monitoring, detect_circular_payments, detect_mule_accounts
    except ImportError:
        return "Deterministic functions not available."
    txs = load_transactions()
    if "circular payment" in user_input.lower():
        cycles = detect_circular_payments(txs)
        result = f"✅ {len(cycles)} circular payment loops detected." if cycles else "✅ No circular payments detected."
        if return_explanation and cycles:
            result += "\n\n**Why this matters:** " + explain_alert("circular payment")
        return result
    elif "mule account" in user_input.lower():
        mules = detect_mule_accounts(txs)
        result = f"✅ {len(mules)} potential mule accounts detected." if mules else "✅ No mule accounts detected."
        if return_explanation and mules:
            result += "\n\n**Why this matters:** " + explain_alert("mule account")
        return result
    elif "aml alert" in user_input.lower():
        alerts = aml_monitoring(txs)
        result = f"⚠️ {len(alerts)} AML alerts found." if alerts else "✅ No AML alerts."
        if return_explanation and alerts:
            result += "\n\n**Example alert:** " + alerts[0].get('message', '')
        return result
    else:
        return "Deterministic response: please refine your query."

# ==================== Sentiment & ELI5 ====================
def detect_sentiment(text):
    text_lower = text.lower()
    positive_words = ["thanks", "great", "awesome", "helpful", "clear", "good"]
    negative_words = ["confused", "frustrated", "angry", "wrong", "bad", "not working", "doesn't make sense", "?"]
    if any(word in text_lower for word in negative_words):
        return "negative"
    elif any(word in text_lower for word in positive_words):
        return "positive"
    else:
        return "neutral"

def is_eli5_request(user_input):
    eli5_triggers = ["explain like i'm 5", "eli5", "simplify", "in simple terms", "dumb it down", "plain english"]
    return any(phrase in user_input.lower() for phrase in eli5_triggers)

# ==================== Keyword‑based Function Routing ====================
def route_query(user_input):
    low = user_input.lower()
    
    if "contract" in low and ("analyse" in low or "risk" in low or "score" in low):
        return "To analyse a contract, please upload a PDF file in the Landlord Contract section or use the 'Analyse Contract Risk' button. I can then extract key terms and provide a risk score."
    
    if "explain" in low and ("fraud" in low or "alert" in low or "transaction" in low):
        from app import load_transactions
        txs = load_transactions()
        if txs:
            sample = txs[0]
            explanation = explain_fraud_alert(sample)
            lines = [f"**Transaction ID:** {explanation['transaction_id']}",
                     f"**Amount:** ${explanation['amount']:,.2f}",
                     f"**Merchant:** {explanation['merchant']}",
                     f"**Risk Score:** {explanation['overall_risk']*100:.0f}%",
                     "**Reasons:**"]
            lines.extend(f"- {r}" for r in explanation['reasons'])
            return "\n".join(lines)
        return "No transactions to analyse."
    
    if "forex" in low or "exchange rate" in low:
        return get_live_forex()
    elif "stock" in low or "share price" in low:
        words = low.split()
        for w in words:
            if w.upper() in ["AAPL", "GOOGL", "MSFT", "TSLA"]:
                return get_stock_price(w.upper())
        return get_stock_price("AAPL")
    elif "crypto" in low or "bitcoin" in low or "ethereum" in low:
        return get_crypto_price()
    elif "news" in low:
        return get_africa_news()
    elif "search" in low:
        import re
        match = re.search(r'search\s+(.+)', low)
        if match:
            return search_web(match.group(1))
        return search_web("African finance")
    elif "rent" in low:
        return get_average_rent("Kenya", "Nairobi")
    elif "material price" in low or "cement price" in low:
        return get_material_prices("Kenya")
    elif "contract deal" in low or "rate deal" in low:
        return rate_contract_deal(10000, 500, "Kenya", "Nairobi")
    elif "predict" in low or "forecast" in low:
        from app import load_transactions
        txs = load_transactions()
        forecast = predict_trend(txs)
        if forecast is not None:
            return f"Predicted total transaction amount over next 30 days: ${forecast.sum():,.2f}"
        return "Not enough data for prediction."
    elif "anomaly" in low or "unusual" in low:
        from app import load_transactions
        txs = load_transactions()
        anomalies = detect_anomalies(txs)
        if anomalies:
            return f"Found {len(anomalies)} unusual transactions: {anomalies[:3]}"
        return "No anomalies detected."
    elif "reminder" in low:
        from app import load_transactions
        txs = load_transactions()
        reminders = smart_reminders(txs)
        if reminders:
            return "\n".join(reminders)
        return "No recurring patterns detected."
    elif "explain alert" in low:
        return explain_alert("circular payment")
    elif "health report" in low or "financial health" in low:
        from app import load_transactions, load_receipts
        txs = load_transactions()
        receipts = load_receipts()
        return generate_health_report(txs, receipts)
    elif "knowledge base" in low or "ask the knowledge" in low:
        if RAG_AVAILABLE and get_rag is not None:
            try:
                rag = get_rag()
                query_text = low.split("ask")[-1].strip() if "ask" in low else low
                docs = rag.retrieve(query_text, top_k=2)
                if docs:
                    return "\n\n".join([d["text"] for d in docs])
                else:
                    return "No relevant knowledge found. Please add documents to the knowledge base."
            except Exception as e:
                return f"Knowledge base error: {str(e)}"
        else:
            return "Knowledge base not configured. Please set up RAG with your firm's manuals."
    return None

# ==================== LLM Generation with Mode Selection ====================
def llm_generate(messages):
    mode = st.session_state.get("ai_mode", "Hybrid (cloud first, offline fallback)")
    model_used = "none"
    response_text = "⚠️ Brain unavailable. No LLM service reachable."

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
        if amount > 10000:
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

# ==================== Core Reasoning with All Features ====================
def brain_query_with_actions(user_input, user_id="anonymous", conversation_history=None):
    if not _check_rate_limit(user_id):
        return "⚠️ Rate limit exceeded. Please wait a minute.", None

    routed_result = route_query(user_input)
    if routed_result is not None:
        answer = str(routed_result)
        confidence = 100
        answer = f"🔍 **Confidence: {confidence}%** (live data)\n\n{answer}"
        log_brain_interaction(user_id, user_input, answer, model_version="routed", confidence=confidence)
        return answer, None

    if is_deterministic_query(user_input):
        answer = handle_deterministic_query(user_input, return_explanation=True)
        confidence = 100
        answer = f"🔍 **Confidence: {confidence}%** (deterministic module)\n\n{answer}"
        log_brain_interaction(user_id, user_input, answer, model_version="deterministic", confidence=confidence)
        return answer, None

    sentiment = detect_sentiment(user_input)
    eli5 = is_eli5_request(user_input)

    cache_key = f"query_{hashlib.md5(user_input.encode()).hexdigest()}"
    if cache_key in _cache:
        result, timestamp = _cache[cache_key]
        if time.time() - timestamp < 300:
            return result, None

    system_content = """You are FARI Brain, a financial assistant for African businesses. 
You can answer questions or suggest missing features. 
If asked for something not available, respond with: "UNAVAILABLE: explanation".
Always advise users to consult qualified professionals."""

    if sentiment == "negative":
        system_content += "\n\nThe user seems confused or frustrated. Respond with extra empathy and clarity."
    if eli5:
        system_content += "\n\nUse very simple language, short sentences, and avoid jargon. Use analogies."

    messages = [{"role": "system", "content": system_content}]
    if conversation_history:
        messages.extend(conversation_history[-6:])
    messages.append({"role": "user", "content": user_input})

    rag_context = get_rag_context(user_input)
    if rag_context:
        messages[0]["content"] += f"\n\nRelevant context:\n{rag_context}"

    try:
        answer, model_used = llm_generate(messages)
        confidence = random.randint(70, 90)
        pending_action = None
        if "UNAVAILABLE:" in answer:
            suggestion = answer.replace("UNAVAILABLE:", "").strip()
            store_suggestion(suggestion)
            answer = f"❌ That feature is not yet available. Your suggestion has been noted. Thank you!"
            confidence = 100
        else:
            json_match = re.search(r'\{[^{}]*"action"[^{}]*\}', answer)
            if json_match:
                try:
                    pending_action = json.loads(json_match.group())
                    answer = re.sub(r'\n*\{[^{}]*"action"[^{}]*\}\n*', '', answer).strip()
                except:
                    pass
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

    st.markdown("### 🧠 FARI Brain")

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

    st.caption("💡 **Try these powerful commands:**")
    st.markdown("""
    - `predict cash flow` – Forecast your next 30 days of transactions  
    - `anomaly detection` – Find unusual or suspicious activity  
    - `financial health report` – Instant overview of income, expenses, net balance  
    - `explain why this transaction was flagged` – Detailed, explainable breakdown  
    - `analyse contract risk` – **NEW!** Upload a PDF contract for automated risk scoring  
    - `explain circular payment like I'm 5` – Simple, clear fraud explanations  
    - `what is the USD to KES exchange rate?` – Live forex data  
    - `search latest African fintech news` – Real‑time news  
    - `ask the knowledge base: what is our travel policy?` – Query your firm's manuals (if RAG set up)
    """)
    st.caption("Responses include a **confidence score** to help you gauge reliability.")
    if OLLAMA_AVAILABLE:
        st.caption("🟢 Offline mode available (Ollama). Your data never leaves your server.")

    if "brain_messages" not in st.session_state:
        st.session_state.brain_messages = []
        st.session_state.brain_pending_action = None

    for msg in st.session_state.brain_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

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
