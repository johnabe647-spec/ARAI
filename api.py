# api.py
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import APIKeyHeader
import sqlite3
import os
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

app = FastAPI(title="ARAI Open Banking API", version="1.0")

API_KEY = os.getenv("API_KEY", "test_key_123")
api_key_header = APIKeyHeader(name="X-API-Key")

def verify_api_key(api_key: str = Depends(api_key_header)):
    if api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return api_key

def get_db():
    conn = sqlite3.connect("arai_africa.db")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

class Transaction(BaseModel):
    id: str
    date: str
    amount: float
    provider: str
    currency: str
    status: str

@app.get("/transactions", response_model=List[Transaction])
def get_transactions(limit: int = 100, org_id: Optional[str] = None, api_key: str = Depends(verify_api_key)):
    conn = next(get_db())
    if org_id:
        rows = conn.execute("SELECT id, date, amount, provider, currency, status FROM transactions WHERE org_id = ? LIMIT ?", (org_id, limit)).fetchall()
    else:
        rows = conn.execute("SELECT id, date, amount, provider, currency, status FROM transactions LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]

@app.get("/health")
def health():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}
