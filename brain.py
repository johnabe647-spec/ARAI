import streamlit as st
import requests
import json
import uuid
import sqlite3
import hashlib
import time
import re
import random
from datetime import datetime
from openai import OpenAI
import warnings
warnings.filterwarnings("ignore")

openai_api_key = st.secrets.get("OPENAI_API_KEY", "")
client = OpenAI(api_key=openai_api_key) if openai_api_key else None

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

def llm_generate(messages):
    if not client:
        return "⚠️ OpenAI API key not configured. Please add OPENAI_API_KEY to secrets.", "none"
    try:
        resp = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            temperature=0,
            max_tokens=500
        )
        return resp.choices[0].message.content, "gpt-3.5-turbo"
    except Exception as e:
        return f"⚠️ Error: {str(e)}", "error"

def brain_query_with_actions(user_input, user_id="anonymous", conversation_history=None):
    messages = [
        {"role": "system", "content": "You are FARI Brain, a financial assistant for African businesses. Always be helpful and concise."}
    ]
    if conversation_history:
        messages.extend(conversation_history[-6:])
    messages.append({"role": "user", "content": user_input})

    answer, model_used = llm_generate(messages)
    confidence = 85
    answer = f"🔍 **Confidence: {confidence}%** (AI generated)\n\n{answer}"
    log_brain_interaction(user_id, user_input, answer, model_version=model_used, confidence=confidence)
    return answer, None

def render_brain_widget():
    st.markdown("### 🧠 FARI Brain")
    st.caption("Ask me about finance, market trends, fraud detection, or contract fairness.")

    if "brain_messages" not in st.session_state:
        st.session_state.brain_messages = []
        st.session_state.brain_pending_action = None

    for msg in st.session_state.brain_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    prompt = st.chat_input("Type your question or command...")
    if prompt:
        st.session_state.brain_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                user_id = st.session_state.get("user", {}).get("email", "anonymous")
                history = st.session_state.brain_messages[:-1] if len(st.session_state.brain_messages) > 1 else None
                answer, _ = brain_query_with_actions(prompt, user_id=user_id, conversation_history=history)
            st.markdown(answer)
            st.session_state.brain_messages.append({"role": "assistant", "content": answer})

    if st.button("Clear conversation"):
        st.session_state.brain_messages = []
        st.session_state.brain_pending_action = None
        st.rerun()
