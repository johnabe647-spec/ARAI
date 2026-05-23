# ai_compliance.py
import streamlit as st
import sqlite3
from datetime import datetime

def log_ai_decision(model_name, input_summary, output_summary, decision_type, user_id):
    with sqlite3.connect("arai_africa.db") as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS ai_decisions (
            id TEXT PRIMARY KEY,
            timestamp TEXT,
            model_name TEXT,
            input_summary TEXT,
            output_summary TEXT,
            decision_type TEXT,
            user_id TEXT
        )''')
        conn.execute('INSERT INTO ai_decisions VALUES (?,?,?,?,?,?,?)',
                     (str(uuid.uuid4()), datetime.now().isoformat(), model_name, input_summary, output_summary, decision_type, user_id))
        conn.commit()
