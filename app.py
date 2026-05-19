import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import json
import io
import base64
import random
import uuid
from pathlib import Path
import zipfile
from PIL import Image
import hashlib
import re
from collections import defaultdict
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
import qrcode
import difflib
import hmac
import requests
import sqlite3
from contextlib import contextmanager
import networkx as nx
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import pyotp
import xml.etree.ElementTree as ET
from xml.dom import minidom
import warnings
import threading
import queue
import hashlib
import re
import feedparser
from bs4 import BeautifulSoup
import speech_recognition as sr
import pyttsx3
import streamlit.components.v1 as components
import html
warnings.filterwarnings('ignore')

# ==================== PAGE CONFIG ====================
st.set_page_config(page_title="ARAI Africa - Intelligence Beyond Numbers", page_icon="🤖", layout="wide", initial_sidebar_state="expanded")

# ==================== BRANDING & CUSTOM CSS ====================
def apply_luxury_theme():
    if not st.session_state.get('dark_mode', False):
        st.markdown("""
        <style>
        .stApp { background: linear-gradient(135deg, #f5f7fa 0%, #eef2f7 100%); }
        [data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #e0e6ed; }
        [data-testid="stSidebar"] * { color: #1e2a3e !important; }
        h1, h2, h3, h4, h5, h6 { color: #1e2a3e !important; font-weight: 600; }
        .css-1r6slb0, .stMarkdown, .stAlert, .stForm { background: #ffffff; border-radius: 12px; padding: 1rem; border: 1px solid #e9edf2; color: #1e2a3e !important; }
        .stButton > button { background: #2c5f82; color: white !important; border-radius: 30px; }
        .stButton > button:hover { background: #1e4a6e; }
        [data-testid="stMetric"] { background: #ffffff; border-left: 4px solid #2c5f82; }
        [data-testid="stMetric"] label { color: #4a627a !important; }
        [data-testid="stMetric"] value { color: #1e2a3e !important; }
        .stTabs [data-baseweb="tab-list"] { border-bottom: 1px solid #e0e6ed; }
        .stTabs [aria-selected="true"] { color: #2c5f82 !important; border-bottom: 2px solid #2c5f82; }
        .streamlit-expanderHeader { background: #f8fafc; color: #1e2a3e !important; }
        .dataframe { background: #ffffff; color: #1e2a3e !important; }
        .stProgress > div > div { background-color: #2c5f82 !important; }
        .stMarkdown, p, div, span, label { color: #1e2a3e !important; }
        .stAlert { background-color: #f0f4f8 !important; color: #1e2a3e !important; }
        </style>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <style>
        .stApp { background: #0a0f1a; }
        [data-testid="stSidebar"] { background: #111827; border-right: 1px solid #2c5f82; }
        [data-testid="stSidebar"] * { color: #e2e8f0 !important; }
        h1, h2, h3, h4, h5, h6 { color: #D4AF37 !important; font-weight: 600; }
        .css-1r6slb0, .stMarkdown, .stAlert, .stForm { background: #1a2332; border: 1px solid #2d3a48; color: #e2e8f0 !important; }
        .stButton > button { background: #2c5f82; color: white !important; }
        .stButton > button:hover { background: #3a7ca5; }
        [data-testid="stMetric"] { background: #111827; border-left: 4px solid #D4AF37; }
        [data-testid="stMetric"] label { color: #9ca3af !important; }
        [data-testid="stMetric"] value { color: #ffffff !important; }
        .stTabs [data-baseweb="tab-list"] { border-bottom: 1px solid #2d3a48; }
        .stTabs [data-baseweb="tab"] { color: #9ca3af !important; }
        .stTabs [aria-selected="true"] { color: #D4AF37 !important; border-bottom: 2px solid #D4AF37; }
        .streamlit-expanderHeader { background: #1e2a3a; color: #e2e8f0 !important; }
        .dataframe { background: #1a2332; color: #e2e8f0 !important; }
        .stProgress > div > div { background-color: #D4AF37 !important; }
        .stMarkdown, p, div, span, label { color: #e2e8f0 !important; }
        .stAlert { background-color: #1e2a3a !important; color: #e2e8f0 !important; }
        .stSelectbox div[data-baseweb="select"] > div { background-color: #1a2332; color: white; }
        .stSelectbox ul { background-color: #1a2332; color: white; }
        .stSelectbox li:hover { background-color: #2c5f82; }
        </style>
        """, unsafe_allow_html=True)

# ==================== DATABASE SETUP ====================
DB_PATH = "arai_africa.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS organizations (id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL, org_id TEXT NOT NULL, created_at TEXT NOT NULL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, merchant TEXT NOT NULL, original_merchant TEXT, total_amount REAL, total_amount_usd REAL, tax_amount REAL, tax_amount_usd REAL, receipt_date TEXT, filename TEXT, category TEXT, created_at TEXT, created_by TEXT, confidence TEXT, has_image INTEGER, currency TEXT, tags TEXT, notes TEXT, tax_deductible INTEGER, share_token TEXT, share_count INTEGER, imported INTEGER, workflow_status TEXT, risk_score REAL, FOREIGN KEY (org_id) REFERENCES organizations(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS receipt_images (receipt_id TEXT PRIMARY KEY, image_base64 TEXT, FOREIGN KEY (receipt_id) REFERENCES receipts(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, date TEXT, time TEXT, transaction_type TEXT, amount REAL, sender TEXT, receiver TEXT, reference TEXT, status TEXT, provider TEXT, currency TEXT, risk_score REAL, workflow_status TEXT, wallet TEXT, fee REAL, FOREIGN KEY (org_id) REFERENCES organizations(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS wallets (org_id TEXT NOT NULL, name TEXT NOT NULL, currency TEXT NOT NULL, balance REAL, created_at TEXT, PRIMARY KEY (org_id, name))''')
    c.execute('''CREATE TABLE IF NOT EXISTS workflow_tasks (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, transaction_id TEXT, task_type TEXT, status TEXT, assigned_to TEXT, created_at TEXT, completed_at TEXT, priority TEXT, comments TEXT, FOREIGN KEY (org_id) REFERENCES organizations(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS audit_log (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, timestamp TEXT, user TEXT, action TEXT, details TEXT, FOREIGN KEY (org_id) REFERENCES organizations(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS compliance_rules (id TEXT PRIMARY KEY, org_id TEXT, country TEXT NOT NULL, rule_type TEXT NOT NULL, threshold REAL, description TEXT, is_active INTEGER, version INTEGER, effective_date TEXT, created_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS training_matches (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, tx_a_id TEXT NOT NULL, tx_b_id TEXT NOT NULL, similarity_score REAL, confidence REAL, created_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS documents (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, receipt_id TEXT, filename TEXT, file_data BLOB, content_type TEXT, uploaded_at TEXT, FOREIGN KEY (org_id) REFERENCES organizations(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS categorization_rules (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, keyword TEXT NOT NULL, category TEXT NOT NULL, priority INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS corridor_risks (from_country TEXT, to_country TEXT, risk_score REAL, last_updated TEXT, PRIMARY KEY (from_country, to_country))''')
    c.execute('''CREATE TABLE IF NOT EXISTS threshold_feedback (rule_id TEXT, old_threshold REAL, new_threshold REAL, feedback_type TEXT, timestamp TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS filed_reports (id TEXT PRIMARY KEY, report_type TEXT, country TEXT, submission_date TEXT, ack_id TEXT, status TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS rule_versions (id TEXT PRIMARY KEY, rule_json TEXT, effective_date TEXT, applied_by TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS audit_programs (id TEXT PRIMARY KEY, org_id TEXT, client_name TEXT, program_json TEXT, created_at TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS staff_activity (user_email TEXT, date TEXT, hours_logged REAL, tasks_completed INTEGER, PRIMARY KEY (user_email, date))''')
    c.execute('''CREATE TABLE IF NOT EXISTS client_engagement (client_id TEXT, org_id TEXT, last_audit_date TEXT, engagement_frequency TEXT, churn_risk REAL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS sales_people (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, name TEXT NOT NULL, email TEXT, region TEXT, target_amount REAL, current_sales REAL DEFAULT 0, last_updated TEXT, FOREIGN KEY (org_id) REFERENCES organizations(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS sales_activities (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, sales_person_id TEXT NOT NULL, date TEXT, amount REAL, client_name TEXT, product TEXT, notes TEXT, FOREIGN KEY (org_id) REFERENCES organizations(id), FOREIGN KEY (sales_person_id) REFERENCES sales_people(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS business_dev (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, quarter TEXT, kpi_name TEXT, target REAL, achieved REAL, status TEXT, last_updated TEXT, FOREIGN KEY (org_id) REFERENCES organizations(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS landlords (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, name TEXT, property TEXT, monthly_rent REAL, due_day INTEGER, last_paid_date TEXT, next_due_date TEXT, active INTEGER DEFAULT 1, FOREIGN KEY (org_id) REFERENCES organizations(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS landlord_payments (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, landlord_id TEXT NOT NULL, payment_date TEXT, amount REAL, reference TEXT, FOREIGN KEY (org_id) REFERENCES organizations(id), FOREIGN KEY (landlord_id) REFERENCES landlords(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS campaign_projects (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, project_name TEXT, client TEXT, billboard_size TEXT, site TEXT, due_date TEXT, status TEXT, created_by TEXT, created_at TEXT, notes TEXT, FOREIGN KEY (org_id) REFERENCES organizations(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS capex_projects (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, project_name TEXT, budget REAL, spent_to_date REAL, start_date TEXT, expected_end_date TEXT, actual_end_date TEXT, status TEXT, progress_percent INTEGER DEFAULT 0, notes TEXT, FOREIGN KEY (org_id) REFERENCES organizations(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS capex_expenses (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, project_id TEXT NOT NULL, expense_date TEXT, amount REAL, category TEXT, vendor TEXT, receipt_id TEXT, FOREIGN KEY (org_id) REFERENCES organizations(id), FOREIGN KEY (project_id) REFERENCES capex_projects(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS petty_cash_funds (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, fund_name TEXT, initial_balance REAL, current_balance REAL, custodian TEXT, last_reconciled TEXT, FOREIGN KEY (org_id) REFERENCES organizations(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS petty_cash_transactions (id TEXT PRIMARY KEY, org_id TEXT NOT NULL, fund_id TEXT NOT NULL, transaction_date TEXT, amount REAL, type TEXT, category TEXT, description TEXT, receipt_id TEXT, approved_by TEXT, FOREIGN KEY (org_id) REFERENCES organizations(id), FOREIGN KEY (fund_id) REFERENCES petty_cash_funds(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS pending_users (email TEXT PRIMARY KEY, org_name TEXT NOT NULL, name TEXT NOT NULL, password_hash TEXT NOT NULL, verification_code TEXT NOT NULL, code_expiry TEXT NOT NULL, created_at TEXT NOT NULL)''')
    c.execute('CREATE INDEX IF NOT EXISTS idx_trans_org_date ON transactions(org_id, date)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_receipts_org_date ON receipts(org_id, receipt_date)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_audit_org_time ON audit_log(org_id, timestamp)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_sales_activities_date ON sales_activities(org_id, date)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_landlords_next_due ON landlords(org_id, next_due_date)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_capex_projects_status ON capex_projects(org_id, status)')
    c.execute('CREATE INDEX IF NOT EXISTS idx_campaign_due_date ON campaign_projects(org_id, due_date)')
    conn.commit()
    conn.close()
    migrate_db()

def migrate_db():
    with get_db() as conn:
        cursor = conn.execute("PRAGMA table_info(users)")
        existing_cols = [row[1] for row in cursor.fetchall()]
        if 'totp_secret' not in existing_cols:
            conn.execute("ALTER TABLE users ADD COLUMN totp_secret TEXT")
        if 'language' not in existing_cols:
            conn.execute("ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'en'")
        if 'consent_given' not in existing_cols:
            conn.execute("ALTER TABLE users ADD COLUMN consent_given INTEGER DEFAULT 0")
        cursor2 = conn.execute("PRAGMA table_info(organizations)")
        org_cols = [row[1] for row in cursor2.fetchall()]
        if 'teams_webhook' not in org_cols:
            conn.execute("ALTER TABLE organizations ADD COLUMN teams_webhook TEXT")
        # Add pending_users table if not exists (for older DBs)
        cursor3 = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='pending_users'")
        if not cursor3.fetchone():
            conn.execute('''CREATE TABLE pending_users (
                email TEXT PRIMARY KEY,
                org_name TEXT NOT NULL,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                verification_code TEXT NOT NULL,
                code_expiry TEXT NOT NULL,
                created_at TEXT NOT NULL
            )''')
        conn.commit()

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def current_org_id():
    return st.session_state.user.get('org_id') if st.session_state.user else None

# ==================== SECURITY HELPERS ====================
def sanitise(text):
    if text is None:
        return ""
    return html.escape(str(text))

def validate_password(pw):
    if len(pw) < 8:
        return False, "Password must be at least 8 characters."
    if not re.search(r'[A-Z]', pw):
        return False, "Password must contain an uppercase letter."
    if not re.search(r'[a-z]', pw):
        return False, "Password must contain a lowercase letter."
    if not re.search(r'[0-9]', pw):
        return False, "Password must contain a number."
    return True, "OK"

def validate_file_upload(uploaded_file, max_size_mb=5, allowed_types=None):
    if allowed_types is None:
        allowed_types = ['image/jpeg', 'image/png', 'application/pdf', 'text/csv', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet']
    if uploaded_file.size > max_size_mb * 1024 * 1024:
        return False, f"File too large (max {max_size_mb}MB)"
    if uploaded_file.type not in allowed_types:
        return False, f"Unsupported file type. Allowed: {', '.join(allowed_types)}"
    return True, "OK"

# ==================== MULTI-LANGUAGE SUPPORT ====================
TRANSLATIONS = {
    'en': {
        'dashboard': 'Dashboard', 'receipts': 'Receipts', 'transactions': 'Transactions', 'wallets': 'Wallets',
        'total_value': 'Total Value', 'pending_tasks': 'Pending Tasks', 'sign_in': 'Sign In', 'email': 'Email',
        'password': 'Password', 'totp_code': 'Authenticator Code', 'submit': 'Submit', 'welcome': 'Welcome to ARAI Africa',
        'save': 'Save', 'cancel': 'Cancel', 'delete': 'Delete', 'search': 'Search', 'export': 'Export', 'filter': 'Filter',
        'clear': 'Clear', 'confirm_delete': 'Are you sure you want to delete?', 'required': 'This field is required',
        'invalid_date': 'Invalid date format', 'invalid_amount': 'Amount must be a positive number', 'auto_saved': 'Draft auto-saved',
        'tour_next': 'Next', 'tour_prev': 'Previous', 'tour_finish': 'Finish Tour',
        'tour_step1': 'Welcome to ARAI Africa! This is your dashboard.', 'tour_step2': 'Use the sidebar to navigate between modules.',
        'tour_step3': 'Hover over ? icons for help.', 'tour_step4': 'Press Ctrl+S to save forms, Ctrl+F to search tables.',
        'receipt_ocr': 'Receipt OCR', 'batch_import': 'Batch Import', 'similarity': 'Similarity Scoring',
        'predictive': 'Predictive Matching', 'workflows': 'Workflows', 'integrations': 'Integrations',
        'mobile_money': 'Mobile Money', 'gateways': 'Payment Gateways', 'multi_wallet': 'Multi-Wallet',
        'tax_intel': 'Tax Intelligence', 'continuous_audit': 'Continuous Audit', 'aml_cft': 'AML/CFT',
        'regulatory': 'Regulatory', 'compliance_kb': 'Compliance KB', 'crypto': 'Crypto', 'graph_fraud': 'Graph Fraud',
        'compliance_search': 'Compliance Search', 'xml_export': 'XML Export', 'documents': 'Documents',
        'user_activity': 'User Activity', 'settings': 'Settings', 'help': 'Help', 'fraud_prob': 'Fraud Probability',
        'time_pred': 'Audit Duration', 'problem_area': 'Problem Areas', 'resource': 'Resource Allocation',
        'churn': 'Client Churn', 'controls': 'Controls Monitor', 'audit_program': 'Audit Program',
        'cross_client': 'Cross-Client', 'tax_dispute': 'Tax Dispute', 'staff_retention': 'Staff Retention',
        'capacity': 'Capacity Plan', 'industry_trend': 'Industry Trend', 'multi_bank': 'Multi-Bank Parser',
        'am_testing': '🧪 AM Testing', 'sales_monitor': 'Sales Monitoring', 'business_dev': 'Business Dev',
        'landlords': 'Landlord Payments', 'flighting': 'Campaign Flighting', 'capex': 'CAPEX Projects',
        'petty_cash': 'Petty Cash', 'run_audit': 'Run Audit', 'scan_receipt': 'Scan Receipt',
        'quick_actions': 'Quick Actions', 'recent_receipts': 'Recent Receipts', 'aml_alerts': 'AML Alerts',
        'no_active_alerts': 'No active alerts', 'total_spent': 'Total Spent', 'role': 'Role',
        'dark_mode': 'Dark Mode', 'language': 'Language', 'record_sale': 'Record Sale', 'add_sales_activity': 'Add Sales Activity',
        'sales_person': 'Sales Person', 'amount': 'Amount', 'client_name': 'Client Name', 'product_service': 'Product/Service',
        'date': 'Date', 'notes': 'Notes', 'performance_by_sales_person': 'Performance by Sales Person',
        'kpi_name': 'KPI Name', 'target': 'Target', 'achieved': 'Achieved', 'quarter': 'Quarter',
        'save_kpi': 'Save KPI', 'add_landlord': 'Add Landlord', 'landlord_name': 'Landlord Name',
        'property_name': 'Property Name', 'monthly_rent': 'Monthly Rent', 'due_day': 'Due Day of Month',
        'record_payment': 'Record Payment', 'amount_paid': 'Amount Paid', 'reference': 'Reference',
        'project_name': 'Project Name', 'client': 'Client', 'billboard_size': 'Billboard Size', 'site': 'Site',
        'due_date': 'Due Date', 'status': 'Status', 'created_by': 'Created By', 'add_project': 'Add Campaign Project',
        'upcoming_projects': 'Upcoming Projects', 'project_calendar': 'Project Calendar',
        'teams_integration': 'Microsoft Teams Integration', 'teams_webhook_url': 'Teams Webhook URL',
        'send_to_teams': 'Send to Teams', 'campaign_flighting': 'Campaign Flighting',
        'legal_disclaimer': '⚠️ **Legal Disclaimer:** ARAI Africa provides analytical tools only. It does not constitute legal, financial, or audit advice. Users are solely responsible for compliance with all applicable laws. See our Terms of Service and Privacy Policy.',
        'terms_of_service': 'Terms of Service',
        'privacy_policy': 'Privacy Policy',
        'delete_my_data': 'Delete My Data',
        'confirm_deletion': 'Type \'DELETE\' to confirm permanent deletion of all your data.',
        'delete_button': 'Delete My Account & Data',
        'data_deleted': 'Data deleted. You will be logged out.',
        'consent_required': 'You must agree to the Terms of Service and Privacy Policy to use ARAI Africa.',
        'i_agree': 'I have read and agree to the Terms of Service and Privacy Policy.',
        'continue': 'Continue',
        'view_terms': 'View Terms of Service',
        'view_privacy': 'View Privacy Policy',
        'current_language': 'Current language'
    },
    'fr': {
        'dashboard': 'Tableau de bord', 'receipts': 'Reçus', 'transactions': 'Transactions', 'wallets': 'Portefeuilles',
        'total_value': 'Valeur totale', 'pending_tasks': 'Tâches en attente', 'sign_in': 'Connexion', 'email': 'Courriel',
        'password': 'Mot de passe', 'totp_code': 'Code authentificateur', 'submit': 'Envoyer', 'welcome': 'Bienvenue sur ARAI Africa',
        'save': 'Enregistrer', 'cancel': 'Annuler', 'delete': 'Supprimer', 'search': 'Rechercher', 'export': 'Exporter',
        'filter': 'Filtrer', 'clear': 'Effacer', 'confirm_delete': 'Êtes-vous sûr de vouloir supprimer ?', 'required': 'Ce champ est obligatoire',
        'invalid_date': 'Format de date invalide', 'invalid_amount': 'Le montant doit être un nombre positif', 'auto_saved': 'Brouillon auto-enregistré',
        'tour_next': 'Suivant', 'tour_prev': 'Précédent', 'tour_finish': 'Terminer',
        'tour_step1': 'Bienvenue sur ARAI Africa ! Ceci est votre tableau de bord.', 'tour_step2': 'Utilisez la barre latérale pour naviguer entre les modules.',
        'tour_step3': 'Passez la souris sur les icônes ? pour obtenir de l\'aide.', 'tour_step4': 'Appuyez sur Ctrl+S pour enregistrer les formulaires, Ctrl+F pour rechercher dans les tableaux.',
        'receipt_ocr': 'OCR Reçus', 'batch_import': 'Importation par lots', 'similarity': 'Score de similarité',
        'predictive': 'Correspondance prédictive', 'workflows': 'Flux de travail', 'integrations': 'Intégrations',
        'mobile_money': 'Mobile Money', 'gateways': 'Passerelles', 'multi_wallet': 'Multi-portefeuille',
        'tax_intel': 'Fiscalité', 'continuous_audit': 'Audit continu', 'aml_cft': 'LBC/FT',
        'regulatory': 'Réglementaire', 'compliance_kb': 'Base de conformité', 'crypto': 'Crypto',
        'graph_fraud': 'Fraude graphique', 'compliance_search': 'Recherche conformité', 'xml_export': 'Export XML',
        'documents': 'Documents', 'user_activity': 'Activité utilisateur', 'settings': 'Paramètres', 'help': 'Aide',
        'fraud_prob': 'Probabilité de fraude', 'time_pred': 'Durée d\'audit', 'problem_area': 'Zones à problème',
        'resource': 'Allocation des ressources', 'churn': 'Fidélisation client', 'controls': 'Surveillance des contrôles',
        'audit_program': 'Programme d\'audit', 'cross_client': 'Inter-client', 'tax_dispute': 'Litige fiscal',
        'staff_retention': 'Rétention du personnel', 'capacity': 'Planification de capacité', 'industry_trend': 'Tendance sectorielle',
        'multi_bank': 'Parseur multi-banques', 'am_testing': '🧪 Test AM', 'sales_monitor': 'Suivi des ventes',
        'business_dev': 'Développement commercial', 'landlords': 'Paiements aux propriétaires', 'flighting': 'Planification de campagnes',
        'capex': 'Projets CAPEX', 'petty_cash': 'Petite caisse', 'run_audit': 'Lancer l\'audit', 'scan_receipt': 'Scanner un reçu',
        'quick_actions': 'Actions rapides', 'recent_receipts': 'Reçus récents', 'aml_alerts': 'Alertes LBC', 'no_active_alerts': 'Aucune alerte active',
        'total_spent': 'Dépenses totales', 'role': 'Rôle', 'dark_mode': 'Mode sombre', 'language': 'Langue',
        'record_sale': 'Enregistrer une vente', 'add_sales_activity': 'Ajouter une activité de vente', 'sales_person': 'Vendeur',
        'amount': 'Montant', 'client_name': 'Nom du client', 'product_service': 'Produit/Service', 'date': 'Date',
        'notes': 'Notes', 'performance_by_sales_person': 'Performance par vendeur', 'kpi_name': 'Nom du KPI',
        'target': 'Objectif', 'achieved': 'Atteint', 'quarter': 'Trimestre', 'save_kpi': 'Enregistrer KPI',
        'add_landlord': 'Ajouter propriétaire', 'landlord_name': 'Nom du propriétaire', 'property_name': 'Nom de la propriété',
        'monthly_rent': 'Loyer mensuel', 'due_day': 'Jour d\'échéance', 'record_payment': 'Enregistrer le paiement',
        'amount_paid': 'Montant payé', 'reference': 'Référence', 'project_name': 'Nom du projet', 'client': 'Client',
        'billboard_size': 'Taille du panneau', 'site': 'Emplacement', 'due_date': 'Date d\'échéance', 'status': 'Statut',
        'created_by': 'Créé par', 'add_project': 'Ajouter un projet de campagne', 'upcoming_projects': 'Projets à venir',
        'project_calendar': 'Calendrier des projets', 'teams_integration': 'Intégration Microsoft Teams',
        'teams_webhook_url': 'URL du webhook Teams', 'send_to_teams': 'Envoyer à Teams', 'campaign_flighting': 'Planification de campagnes',
        'legal_disclaimer': '⚠️ **Avertissement légal :** ARAI Africa fournit uniquement des outils d\'analyse. Il ne constitue pas un conseil juridique, financier ou d\'audit. Les utilisateurs sont seuls responsables de la conformité à toutes les lois applicables. Consultez nos conditions d\'utilisation et notre politique de confidentialité.',
        'terms_of_service': 'Conditions d\'utilisation', 'privacy_policy': 'Politique de confidentialité',
        'delete_my_data': 'Supprimer mes données', 'confirm_deletion': 'Tapez \'DELETE\' pour confirmer la suppression définitive de toutes vos données.',
        'delete_button': 'Supprimer mon compte et mes données', 'data_deleted': 'Données supprimées. Vous serez déconnecté.',
        'consent_required': 'Vous devez accepter les conditions d\'utilisation et la politique de confidentialité pour utiliser ARAI Africa.',
        'i_agree': 'J\'ai lu et j\'accepte les conditions d\'utilisation et la politique de confidentialité.',
        'continue': 'Continuer', 'view_terms': 'Voir les conditions d\'utilisation', 'view_privacy': 'Voir la politique de confidentialité',
        'current_language': 'Langue actuelle'
    },
    'pt': {
        'dashboard': 'Painel', 'receipts': 'Recibos', 'transactions': 'Transações', 'wallets': 'Carteiras',
        'total_value': 'Valor total', 'pending_tasks': 'Tarefas pendentes', 'sign_in': 'Entrar', 'email': 'E-mail',
        'password': 'Senha', 'totp_code': 'Código autenticador', 'submit': 'Enviar', 'welcome': 'Bem-vindo ao ARAI Africa',
        'save': 'Salvar', 'cancel': 'Cancelar', 'delete': 'Excluir', 'search': 'Pesquisar', 'export': 'Exportar',
        'filter': 'Filtrar', 'clear': 'Limpar', 'confirm_delete': 'Tem certeza que deseja excluir?', 'required': 'Este campo é obrigatório',
        'invalid_date': 'Formato de data inválido', 'invalid_amount': 'O valor deve ser um número positivo', 'auto_saved': 'Rascunho salvo automaticamente',
        'tour_next': 'Próximo', 'tour_prev': 'Anterior', 'tour_finish': 'Concluir',
        'tour_step1': 'Bem-vindo ao ARAI Africa! Este é o seu painel.', 'tour_step2': 'Use a barra lateral para navegar entre os módulos.',
        'tour_step3': 'Passe o mouse sobre os ícones ? para obter ajuda.', 'tour_step4': 'Pressione Ctrl+S para salvar formulários, Ctrl+F para pesquisar em tabelas.',
        'receipt_ocr': 'OCR de recibos', 'batch_import': 'Importação em lote', 'similarity': 'Pontuação de similaridade',
        'predictive': 'Correspondência preditiva', 'workflows': 'Fluxos de trabalho', 'integrations': 'Integrações',
        'mobile_money': 'Mobile Money', 'gateways': 'Gateways', 'multi_wallet': 'Multi-carteira', 'tax_intel': 'Inteligência fiscal',
        'continuous_audit': 'Auditoria contínua', 'aml_cft': 'BCA/FT', 'regulatory': 'Regulatório', 'compliance_kb': 'Base de conformidade',
        'crypto': 'Cripto', 'graph_fraud': 'Fraude em grafo', 'compliance_search': 'Pesquisa de conformidade', 'xml_export': 'Exportação XML',
        'documents': 'Documentos', 'user_activity': 'Atividade do usuário', 'settings': 'Configurações', 'help': 'Ajuda',
        'fraud_prob': 'Probabilidade de fraude', 'time_pred': 'Duração da auditoria', 'problem_area': 'Áreas problemáticas',
        'resource': 'Alocação de recursos', 'churn': 'Rotatividade de clientes', 'controls': 'Monitoramento de controles',
        'audit_program': 'Programa de auditoria', 'cross_client': 'Entre clientes', 'tax_dispute': 'Disputa fiscal',
        'staff_retention': 'Retenção de funcionários', 'capacity': 'Planejamento de capacidade', 'industry_trend': 'Tendência do setor',
        'multi_bank': 'Parser multi-bancos', 'am_testing': '🧪 Teste AM', 'sales_monitor': 'Monitoramento de vendas',
        'business_dev': 'Desenvolvimento de negócios', 'landlords': 'Pagamentos a senhorios', 'flighting': 'Planejamento de campanhas',
        'capex': 'Projetos CAPEX', 'petty_cash': 'Caixa pequena', 'run_audit': 'Executar auditoria', 'scan_receipt': 'Digitalizar recibo',
        'quick_actions': 'Ações rápidas', 'recent_receipts': 'Recibos recentes', 'aml_alerts': 'Alertas BCA', 'no_active_alerts': 'Sem alertas ativos',
        'total_spent': 'Total gasto', 'role': 'Função', 'dark_mode': 'Modo escuro', 'language': 'Idioma',
        'record_sale': 'Registrar venda', 'add_sales_activity': 'Adicionar atividade de venda', 'sales_person': 'Vendedor',
        'amount': 'Valor', 'client_name': 'Nome do cliente', 'product_service': 'Produto/Serviço', 'date': 'Data',
        'notes': 'Observações', 'performance_by_sales_person': 'Desempenho por vendedor', 'kpi_name': 'Nome do KPI',
        'target': 'Meta', 'achieved': 'Alcançado', 'quarter': 'Trimestre', 'save_kpi': 'Salvar KPI',
        'add_landlord': 'Adicionar senhorio', 'landlord_name': 'Nome do senhorio', 'property_name': 'Nome da propriedade',
        'monthly_rent': 'Aluguel mensal', 'due_day': 'Dia de vencimento', 'record_payment': 'Registrar pagamento',
        'amount_paid': 'Valor pago', 'reference': 'Referência', 'project_name': 'Nome do projeto', 'client': 'Cliente',
        'billboard_size': 'Tamanho do outdoor', 'site': 'Local', 'due_date': 'Data de vencimento', 'status': 'Status',
        'created_by': 'Criado por', 'add_project': 'Adicionar projeto de campanha', 'upcoming_projects': 'Próximos projetos',
        'project_calendar': 'Calendário de projetos', 'teams_integration': 'Integração Microsoft Teams',
        'teams_webhook_url': 'URL do webhook Teams', 'send_to_teams': 'Enviar para Teams', 'campaign_flighting': 'Planejamento de campanhas',
        'legal_disclaimer': '⚠️ **Aviso legal:** ARAI Africa fornece apenas ferramentas analíticas. Não constitui aconselhamento jurídico, financeiro ou de auditoria. Os usuários são os únicos responsáveis pela conformidade com todas as leis aplicáveis. Consulte nossos Termos de Serviço e Política de Privacidade.',
        'terms_of_service': 'Termos de Serviço', 'privacy_policy': 'Política de Privacidade',
        'delete_my_data': 'Excluir meus dados', 'confirm_deletion': 'Digite \'DELETE\' para confirmar a exclusão permanente de todos os seus dados.',
        'delete_button': 'Excluir minha conta e dados', 'data_deleted': 'Dados excluídos. Você será desconectado.',
        'consent_required': 'Você deve concordar com os Termos de Serviço e a Política de Privacidade para usar o ARAI Africa.',
        'i_agree': 'Eu li e concordo com os Termos de Serviço e a Política de Privacidade.',
        'continue': 'Continuar', 'view_terms': 'Ver Termos de Serviço', 'view_privacy': 'Ver Política de Privacidade',
        'current_language': 'Idioma atual'
    },
    'sw': {
        'dashboard': 'Dashibodi', 'receipts': 'Stakiki', 'transactions': 'Miamala', 'wallets': 'Pochi',
        'total_value': 'Jumla ya thamani', 'pending_tasks': 'Kazi zinazosubiri', 'sign_in': 'Ingia', 'email': 'Barua pepe',
        'password': 'Nywila', 'totp_code': 'Msimbo wa uthibitishaji', 'submit': 'Wasilisha', 'welcome': 'Karibu ARAI Africa',
        'save': 'Hifadhi', 'cancel': 'Ghairi', 'delete': 'Futa', 'search': 'Tafuta', 'export': 'Hamisha', 'filter': 'Chuja',
        'clear': 'Futa', 'confirm_delete': 'Una hakika unataka kufuta?', 'required': 'Sehemu hii inahitajika',
        'invalid_date': 'Tarehe si sahihi', 'invalid_amount': 'Kiasi lazima kiwe nambari chanya', 'auto_saved': 'Rasimu imehifadhiwa kiotomatiki',
        'tour_next': 'Inayofuata', 'tour_prev': 'Iliyopita', 'tour_finish': 'Maliza',
        'tour_step1': 'Karibu ARAI Africa! Hii ni dashibodi yako.', 'tour_step2': 'Tumia upau wa pembeni kuvinjari moduli.',
        'tour_step3': 'Weka kielekezi kwenye alama ? kwa usaidizi.', 'tour_step4': 'Bonyeza Ctrl+S kuhifadhi fomu, Ctrl+F kutafuta kwenye majedwali.',
        'receipt_ocr': 'Kusoma stakiki', 'batch_import': 'Uagizaji wa kundi', 'similarity': 'Alama ya kufanana',
        'predictive': 'Ulinganifu wa utabiri', 'workflows': 'Mtiririko wa kazi', 'integrations': 'Ushirikiano',
        'mobile_money': 'Pesa za simu', 'gateways': 'Lango', 'multi_wallet': 'Pochi nyingi', 'tax_intel': 'Upelelezi wa kodi',
        'continuous_audit': 'Ukaguzi unaoendelea', 'aml_cft': 'UKTK/UFP', 'regulatory': 'Udhibiti', 'compliance_kb': 'Msingi wa utiifu',
        'crypto': 'Sarafu za kidijitali', 'graph_fraud': 'Ulaghai wa grafu', 'compliance_search': 'Utafutaji wa utiifu', 'xml_export': 'Uhamisho wa XML',
        'documents': 'Nyaraka', 'user_activity': 'Shughuli za mtumiaji', 'settings': 'Mipangilio', 'help': 'Msaada',
        'fraud_prob': 'Uwezekano wa ulaghai', 'time_pred': 'Muda wa ukaguzi', 'problem_area': 'Maeneo yenye matatizo',
        'resource': 'Ugawaji wa rasilimali', 'churn': 'Kukata kwa mteja', 'controls': 'Ufuatiliaji wa udhibiti', 'audit_program': 'Mpango wa ukaguzi',
        'cross_client': 'Miongoni mwa wateja', 'tax_dispute': 'Mabishano ya kodi', 'staff_retention': 'Kuhifadhi wafanyakazi', 'capacity': 'Mpango wa uwezo',
        'industry_trend': 'Mwelekeo wa sekta', 'multi_bank': 'Kichanganuzi cha benki nyingi', 'am_testing': '🧪 Majaribio ya AM', 'sales_monitor': 'Ufuatiliaji wa mauzo',
        'business_dev': 'Maendeleo ya biashara', 'landlords': 'Malipo ya wamiliki wa nyumba', 'flighting': 'Mipango ya kampeni',
        'capex': 'Miradi ya CAPEX', 'petty_cash': 'Fedha ndogo', 'run_audit': 'Fanya ukaguzi', 'scan_receipt': 'Changanua stakiki',
        'quick_actions': 'Vitendo vya haraka', 'recent_receipts': 'Stakiki za hivi karibuni', 'aml_alerts': 'Arifa za UKTK', 'no_active_alerts': 'Hakuna arifa hai',
        'total_spent': 'Jumla iliyotumika', 'role': 'Nafasi', 'dark_mode': 'Hali ya giza', 'language': 'Lugha',
        'record_sale': 'Rekodi mauzo', 'add_sales_activity': 'Ongeza shughuli ya mauzo', 'sales_person': 'Mfanyabiashara', 'amount': 'Kiasi',
        'client_name': 'Jina la mteja', 'product_service': 'Bidhaa/Huduma', 'date': 'Tarehe', 'notes': 'Maelezo',
        'performance_by_sales_person': 'Utendaji kwa mfanyabiashara', 'kpi_name': 'Jina la KPI', 'target': 'Lengo', 'achieved': 'Kufikiwa',
        'quarter': 'Robo', 'save_kpi': 'Hifadhi KPI', 'add_landlord': 'Ongeza mmiliki wa nyumba', 'landlord_name': 'Jina la mmiliki',
        'property_name': 'Jina la mali', 'monthly_rent': 'Kodi ya mwezi', 'due_day': 'Siku ya malipo', 'record_payment': 'Rekodi malipo',
        'amount_paid': 'Kiasi kilicholipwa', 'reference': 'Rejea', 'project_name': 'Jina la mradi', 'client': 'Mteja',
        'billboard_size': 'Ukubwa wa bango', 'site': 'Eneo', 'due_date': 'Tarehe ya mwisho', 'status': 'Hali',
        'created_by': 'Imeundwa na', 'add_project': 'Ongeza mradi wa kampeni', 'upcoming_projects': 'Miradi ijayo',
        'project_calendar': 'Kalenda ya mradi', 'teams_integration': 'Ushirikiano wa Microsoft Teams',
        'teams_webhook_url': 'URL ya webhook ya Teams', 'send_to_teams': 'Tuma kwa Teams', 'campaign_flighting': 'Mipango ya kampeni',
        'legal_disclaimer': '⚠️ **Kanusho la kisheria:** ARAI Africa hutoa zana za uchambuzi tu. Haijumuishi ushauri wa kisheria, kifedha, au ukaguzi. Watumiaji ndio pekee wanaohusika na kufuata sheria zote zinazotumika. Tazama Masharti yetu ya Huduma na Sera ya Faragha.',
        'terms_of_service': 'Masharti ya Huduma', 'privacy_policy': 'Sera ya Faragha',
        'delete_my_data': 'Futa Data Yangu', 'confirm_deletion': 'Andika \'DELETE\' kuthibitisha ufutaji wa kudumu wa data yako yote.',
        'delete_button': 'Futa Akaunti Yangu na Data', 'data_deleted': 'Data imefutwa. Utatoka kwenye mfumo.',
        'consent_required': 'Lazima ukubaliane na Masharti ya Huduma na Sera ya Faragha ili kutumia ARAI Africa.',
        'i_agree': 'Nimesoma na nakubaliana na Masharti ya Huduma na Sera ya Faragha.',
        'continue': 'Endelea', 'view_terms': 'Tazama Masharti ya Huduma', 'view_privacy': 'Tazama Sera ya Faragha',
        'current_language': 'Lugha ya sasa'
    },
    'ar': {
        'dashboard': 'لوحة القيادة', 'receipts': 'الإيصالات', 'transactions': 'المعاملات', 'wallets': 'المحافظ',
        'total_value': 'القيمة الإجمالية', 'pending_tasks': 'المهام المعلقة', 'sign_in': 'تسجيل الدخول', 'email': 'البريد الإلكتروني',
        'password': 'كلمة المرور', 'totp_code': 'رمز التحقق', 'submit': 'إرسال', 'welcome': 'مرحبًا بك في ARAI Africa',
        'save': 'حفظ', 'cancel': 'إلغاء', 'delete': 'حذف', 'search': 'بحث', 'export': 'تصدير', 'filter': 'تصفية',
        'clear': 'مسح', 'confirm_delete': 'هل أنت متأكد أنك تريد الحذف؟', 'required': 'هذا الحقل مطلوب',
        'invalid_date': 'تنسيق تاريخ غير صالح', 'invalid_amount': 'يجب أن يكون المبلغ رقمًا موجبًا', 'auto_saved': 'تم حفظ المسودة تلقائيًا',
        'tour_next': 'التالي', 'tour_prev': 'السابق', 'tour_finish': 'إنهاء',
        'tour_step1': 'مرحبًا بك في ARAI Africa! هذه هي لوحة القيادة الخاصة بك.', 'tour_step2': 'استخدم الشريط الجانبي للتنقل بين الوحدات.',
        'tour_step3': 'مرر فوق أيقونات ؟ للحصول على المساعدة.', 'tour_step4': 'اضغط Ctrl+S لحفظ النماذج، Ctrl+F للبحث في الجداول.',
        'receipt_ocr': 'OCR الإيصالات', 'batch_import': 'استيراد دفعة', 'similarity': 'درجة التشابه',
        'predictive': 'المطابقة التنبؤية', 'workflows': 'سير العمل', 'integrations': 'التكاملات',
        'mobile_money': 'Mobile Money', 'gateways': 'البوابات', 'multi_wallet': 'متعدد المحافظ', 'tax_intel': 'ذكاء الضرائب',
        'continuous_audit': 'التدقيق المستمر', 'aml_cft': 'مكافحة غسل الأموال/تمويل الإرهاب', 'regulatory': 'تنظيمي', 'compliance_kb': 'قاعدة الامتثال',
        'crypto': 'العملات المشفرة', 'graph_fraud': 'احتيال الرسم البياني', 'compliance_search': 'بحث الامتثال', 'xml_export': 'تصدير XML',
        'documents': 'المستندات', 'user_activity': 'نشاط المستخدم', 'settings': 'الإعدادات', 'help': 'مساعدة',
        'fraud_prob': 'احتمالية الاحتيال', 'time_pred': 'مدة التدقيق', 'problem_area': 'المناطق الإشكالية', 'resource': 'تخصيص الموارد',
        'churn': 'تنبؤ فقدان العملاء', 'controls': 'مراقبة الضوابط', 'audit_program': 'برنامج التدقيق', 'cross_client': 'عبر العملاء',
        'tax_dispute': 'نزاع ضريبي', 'staff_retention': 'الاحتفاظ بالموظفين', 'capacity': 'تخطيط القدرات', 'industry_trend': 'اتجاه الصناعة',
        'multi_bank': 'محلل البنوك المتعددة', 'am_testing': '🧪 اختبارات AM', 'sales_monitor': 'مراقبة المبيعات',
        'business_dev': 'تطوير الأعمال', 'landlords': 'مدفوعات الملاك', 'flighting': 'تخطيط الحملات',
        'capex': 'مشاريع CAPEX', 'petty_cash': 'الصندوق النقدي الصغير', 'run_audit': 'تشغيل التدقيق', 'scan_receipt': 'مسح الإيصال',
        'quick_actions': 'إجراءات سريعة', 'recent_receipts': 'الإيصالات الأخيرة', 'aml_alerts': 'تنبيهات مكافحة غسل الأموال', 'no_active_alerts': 'لا توجد تنبيهات نشطة',
        'total_spent': 'إجمالي الإنفاق', 'role': 'الدور', 'dark_mode': 'الوضع المظلم', 'language': 'اللغة',
        'record_sale': 'تسجيل عملية بيع', 'add_sales_activity': 'إضافة نشاط مبيعات', 'sales_person': 'مندوب المبيعات', 'amount': 'المبلغ',
        'client_name': 'اسم العميل', 'product_service': 'المنتج/الخدمة', 'date': 'التاريخ', 'notes': 'ملاحظات',
        'performance_by_sales_person': 'الأداء حسب مندوب المبيعات', 'kpi_name': 'اسم مؤشر الأداء الرئيسي', 'target': 'الهدف', 'achieved': 'المنجز',
        'quarter': 'الربع', 'save_kpi': 'حفظ مؤشر الأداء', 'add_landlord': 'إضافة مالك', 'landlord_name': 'اسم المالك',
        'property_name': 'اسم العقار', 'monthly_rent': 'الإيجار الشهري', 'due_day': 'يوم الاستحقاق', 'record_payment': 'تسجيل الدفع',
        'amount_paid': 'المبلغ المدفوع', 'reference': 'المرجع', 'project_name': 'اسم المشروع', 'client': 'العميل',
        'billboard_size': 'حجم اللوحة الإعلانية', 'site': 'الموقع', 'due_date': 'تاريخ الاستحقاق', 'status': 'الحالة',
        'created_by': 'تم الإنشاء بواسطة', 'add_project': 'إضافة مشروع حملة', 'upcoming_projects': 'المشاريع القادمة',
        'project_calendar': 'تقويم المشاريع', 'teams_integration': 'تكامل Microsoft Teams',
        'teams_webhook_url': 'رابط webhook Teams', 'send_to_teams': 'إرسال إلى Teams', 'campaign_flighting': 'تخطيط الحملات',
        'legal_disclaimer': '⚠️ **إخلاء مسؤولية قانوني:** تقدم ARAI Africa أدوات تحليلية فقط. لا تشكل نصيحة قانونية أو مالية أو تدقيق. المستخدمون مسؤولون وحدهم عن الامتثال لجميع القوانين المعمول بها. انظر الشروط والأحكام وسياسة الخصوصية الخاصة بنا.',
        'terms_of_service': 'الشروط والأحكام', 'privacy_policy': 'سياسة الخصوصية',
        'delete_my_data': 'حذف بياناتي', 'confirm_deletion': 'اكتب \'DELETE\' لتأكيد الحذف الدائم لجميع بياناتك.',
        'delete_button': 'حذف حسابي وبياناتي', 'data_deleted': 'تم حذف البيانات. سيتم تسجيل خروجك.',
        'consent_required': 'يجب الموافقة على الشروط والأحكام وسياسة الخصوصية لاستخدام ARAI Africa.',
        'i_agree': 'لقد قرأت وأوافق على الشروط والأحكام وسياسة الخصوصية.',
        'continue': 'متابعة', 'view_terms': 'عرض الشروط والأحكام', 'view_privacy': 'عرض سياسة الخصوصية',
        'current_language': 'اللغة الحالية'
    }
}
def t(key):
    lang = st.session_state.get('language', 'en')
    if lang in TRANSLATIONS and key in TRANSLATIONS[lang]:
        return TRANSLATIONS[lang][key]
    elif key in TRANSLATIONS['en']:
        return TRANSLATIONS['en'][key]
    else:
        return key

# ==================== HELPER FUNCTIONS ====================
def format_currency(amount, currency='USD'):
    rates = {'USD':1, 'KES':0.0076, 'NGN':0.00066, 'ZAR':0.053, 'GHS':0.083, 'UGX':0.00027, 'TZS':0.00039, 'EUR':1.09, 'GBP':1.27}
    sym = {'USD':'$', 'KES':'KSh', 'NGN':'₦', 'ZAR':'R', 'GHS':'₵', 'UGX':'USh', 'TZS':'TSh', 'EUR':'€', 'GBP':'£'}
    return f"{sym.get(currency, '$')}{amount:,.2f}"

def convert_currency(amount, frm, to):
    rates = {'USD':1, 'KES':0.0076, 'NGN':0.00066, 'ZAR':0.053, 'GHS':0.083, 'UGX':0.00027, 'TZS':0.00039, 'EUR':1.09, 'GBP':1.27}
    return round(amount * rates.get(frm,1) / rates.get(to,1), 2)

def add_notification(title, msg, typ="info"):
    st.session_state.notifications.insert(0, {'id':str(uuid.uuid4()), 'title':title, 'message':msg, 'type':typ, 'timestamp':datetime.now().isoformat(), 'read':False})
    st.session_state.unread_notification_count += 1
    st.session_state.notification_queue.append({'type':typ, 'message':msg})

def log_audit(action, details):
    with get_db() as conn:
        conn.execute('INSERT INTO audit_log (id, org_id, timestamp, user, action, details) VALUES (?,?,?,?,?,?)',
                     (str(uuid.uuid4()), current_org_id(), datetime.now().isoformat(), st.session_state.user.get('email'), action, details))
        conn.commit()

def has_permission(p): return p in {'admin':['view','create','edit','delete','export','audit','approve'], 'viewer':['view']}.get(st.session_state.user_role, [])

def normalize_merchant(m): return m.title()

# ==================== STATIC DATA ====================
AFRICAN_CURRENCIES = {'KES':{'symbol':'KSh','rate':0.0076}, 'NGN':{'symbol':'₦','rate':0.00066}, 'ZAR':{'symbol':'R','rate':0.053}, 'GHS':{'symbol':'₵','rate':0.083}, 'UGX':{'symbol':'USh','rate':0.00027}, 'TZS':{'symbol':'TSh','rate':0.00039}, 'RWF':{'symbol':'FRw','rate':0.00093}, 'XOF':{'symbol':'CFA','rate':0.0016}, 'XAF':{'symbol':'FCFA','rate':0.0016}, 'EGP':{'symbol':'E£','rate':0.020}, 'MAD':{'symbol':'DH','rate':0.099}}
ALL_CURRENCIES = {**AFRICAN_CURRENCIES, 'USD':{'symbol':'$','rate':1}, 'EUR':{'symbol':'€','rate':1.09}, 'GBP':{'symbol':'£','rate':1.27}}
MOBILE_MONEY_PROVIDERS = {'mpesa':{'name':'M-Pesa','currency':'KES','icon':'📱'}, 'mtn_momo':{'name':'MTN MoMo','currency':'UGX','icon':'📱'}, 'airtel_money':{'name':'Airtel Money','currency':'UGX','icon':'📱'}, 'orange_money':{'name':'Orange Money','currency':'XOF','icon':'📱'}, 'wave':{'name':'Wave','currency':'XOF','icon':'🌊'}}
PAYMENT_GATEWAYS = {'flutterwave':{'name':'Flutterwave','currencies':['NGN','KES','GHS','ZAR']}, 'paystack':{'name':'Paystack','currencies':['NGN','GHS']}, 'interswitch':{'name':'Interswitch','currencies':['NGN']}, 'paga':{'name':'Paga','currencies':['NGN']}, 'cellulant':{'name':'Cellulant','currencies':['KES','NGN','GHS','UGX','TZS']}}
COMPLIANCE_RULES_DB = {'Kenya':{'cbk_rules':[{'name':'CTR','threshold':1000000,'currency':'KES'}], 'reporting_forms':['STR-1']}, 'Nigeria':{'cbn_rules':[{'name':'CTR','threshold':5000000,'currency':'NGN'}], 'reporting_forms':['CBN-STR']}, 'Ghana':{'bog_rules':[{'name':'CTR','threshold':50000,'currency':'GHS'}], 'reporting_forms':['BOG-STR']}, 'South Africa':{'sarb_rules':[{'name':'CTR','threshold':25000,'currency':'ZAR'}], 'reporting_forms':['FIC-STR']}}
TAX_RATES = {'Kenya':{'vat':0.16,'corporate':0.25}, 'Nigeria':{'vat':0.075,'corporate':0.30}, 'Ghana':{'vat':0.125,'corporate':0.25}, 'South Africa':{'vat':0.15,'corporate':0.28}}
USER_ROLES = {'admin':{'permissions':['view','create','edit','delete','export','audit','approve']}, 'manager':{'permissions':['view','create','edit','export','approve']}, 'viewer':{'permissions':['view']}}

# ==================== UX HELPER FUNCTIONS ====================
def show_tooltip(text, help_text):
    st.markdown(f"<span title='{help_text}'>❓</span> {text}", unsafe_allow_html=True)

def search_dataframe(df, search_term):
    if not search_term: return df
    mask = df.astype(str).apply(lambda x: x.str.contains(search_term, case=False, na=False)).any(axis=1)
    return df[mask]

def export_with_one_click(df, filename, format='csv'):
    if format == 'csv':
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(f"📥 {t('export')} CSV", data=csv, file_name=f"{filename}.csv", mime="text/csv")
    elif format == 'excel':
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False)
        st.download_button(f"📥 {t('export')} Excel", data=output.getvalue(), file_name=f"{filename}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

def show_guided_tour():
    if st.session_state.get('first_time', True):
        with st.expander("🎓 Guided Tour", expanded=True):
            st.markdown(f"**{t('welcome')}**")
            cols = st.columns(4)
            with cols[0]: st.info(f"📊 {t('dashboard')} – {t('tour_step1')}")
            with cols[1]: st.info(f"🔍 {t('similarity')} – AI-powered matching")
            with cols[2]: st.info(f"📋 {t('workflows')} – Automated approvals")
            with cols[3]: st.info(f"⚙️ {t('settings')} – Tailor your experience")
            if st.button(t('tour_finish')):
                st.session_state.first_time = False
                st.rerun()

def validate_date(date_str):
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except:
        return False

def validate_amount(amount):
    try:
        return float(amount) > 0
    except:
        return False

def progress_indicator(func, *args, **kwargs):
    progress_bar = st.progress(0)
    result = None
    def wrapped():
        nonlocal result
        for i in range(101):
            progress_bar.progress(i)
            time.sleep(0.01)
        result = func(*args, **kwargs)
    thread = threading.Thread(target=wrapped)
    thread.start()
    thread.join()
    progress_bar.empty()
    return result

# ==================== AM TESTING MODULES ====================
def sales_monitoring_module():
    st.markdown(f"## 📊 {t('sales_monitor')}")
    with get_db() as conn:
        count = conn.execute('SELECT COUNT(*) FROM sales_people WHERE org_id=?', (current_org_id(),)).fetchone()[0]
        if count == 0:
            default_names = ["Alice Kimani", "Brian Otieno", "Catherine Mwangi", "David Ochieng", "Esther Wanjiku", "Francis Mbugua"]
            for name in default_names:
                pid = str(uuid.uuid4())
                conn.execute('INSERT INTO sales_people (id, org_id, name, target_amount, current_sales, last_updated) VALUES (?,?,?,?,?,?)',
                             (pid, current_org_id(), name, 100000, 0, datetime.now().isoformat()))
            conn.commit()
            st.success(t('default_team_created'))
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM sales_people WHERE org_id=?', (current_org_id(),)).fetchall()
        sales_data = [dict(row) for row in rows]
    if sales_data:
        df = pd.DataFrame(sales_data)
        df['progress'] = (df['current_sales'] / df['target_amount']) * 100
        st.dataframe(df[['name', 'target_amount', 'current_sales', 'progress']], use_container_width=True)
        with st.expander(f"➕ {t('add_sales_activity')}"):
            col1, col2 = st.columns(2)
            with col1:
                sales_person = st.selectbox(t('sales_person'), [s['name'] for s in sales_data])
                amount = st.number_input(t('amount'), min_value=0.0, step=1000.0)
                client = st.text_input(t('client_name'))
            with col2:
                product = st.text_input(t('product_service'))
                date = st.date_input(t('date'), datetime.now())
                notes = st.text_area(t('notes'))
            if st.button(t('record_sale')):
                sp = next(s for s in sales_data if s['name'] == sales_person)
                activity_id = str(uuid.uuid4())
                with get_db() as conn2:
                    conn2.execute('INSERT INTO sales_activities (id, org_id, sales_person_id, date, amount, client_name, product, notes) VALUES (?,?,?,?,?,?,?,?)',
                                  (activity_id, current_org_id(), sp['id'], date.strftime('%Y-%m-%d'), amount, sanitise(client), sanitise(product), sanitise(notes)))
                    conn2.execute('UPDATE sales_people SET current_sales = current_sales + ? WHERE id = ?', (amount, sp['id']))
                    conn2.commit()
                st.success(t('sale_recorded'))
                st.rerun()
        st.subheader(t('performance_by_sales_person'))
        fig = px.bar(df, x='name', y='current_sales', color='name', title=t('performance_by_sales_person'))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info(t('no_receipts'))

def business_dev_module():
    st.markdown(f"## 📈 {t('business_dev')}")
    with st.form("bd_form"):
        quarter = st.selectbox(t('quarter'), ["Q1", "Q2", "Q3", "Q4"])
        kpi_name = st.text_input(t('kpi_name'), "Revenue Growth")
        target = st.number_input(t('target'), min_value=0.0, step=1000.0)
        achieved = st.number_input(t('achieved'), min_value=0.0, step=1000.0)
        submitted = st.form_submit_button(t('save_kpi'))
        if submitted:
            with get_db() as conn:
                conn.execute('INSERT OR REPLACE INTO business_dev (id, org_id, quarter, kpi_name, target, achieved, status, last_updated) VALUES (?,?,?,?,?,?,?,?)',
                             (str(uuid.uuid4()), current_org_id(), quarter, sanitise(kpi_name), target, achieved, 
                              "On Track" if achieved >= target*0.8 else "Behind", datetime.now().isoformat()))
                conn.commit()
            st.success(t('kpi_saved'))
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM business_dev WHERE org_id=? ORDER BY quarter', (current_org_id(),)).fetchall()
        if rows:
            df = pd.DataFrame([dict(r) for r in rows])
            st.dataframe(df, use_container_width=True)
            for _, row in df.iterrows():
                progress = row['achieved'] / row['target'] if row['target'] > 0 else 0
                st.progress(min(progress, 1.0), text=f"{row['quarter']} - {row['kpi_name']}: {row['achieved']}/{row['target']} ({progress:.0%})")
        else:
            st.info(t('no_receipts'))

def landlord_payments_module():
    st.markdown(f"## 🏢 {t('landlords')}")
    with st.expander(f"➕ {t('add_landlord')}"):
        with st.form("add_landlord"):
            name = st.text_input(t('landlord_name'))
            property_name = st.text_input(t('property_name'))
            monthly_rent = st.number_input(t('monthly_rent'), min_value=0.0, step=500.0)
            due_day = st.number_input(t('due_day'), min_value=1, max_value=31, value=1)
            submitted = st.form_submit_button(t('add_landlord'))
            if submitted:
                next_due = datetime.now().replace(day=due_day)
                if next_due < datetime.now():
                    next_due = next_due.replace(month=next_due.month+1)
                with get_db() as conn:
                    conn.execute('INSERT INTO landlords (id, org_id, name, property, monthly_rent, due_day, next_due_date, active) VALUES (?,?,?,?,?,?,?,?)',
                                 (str(uuid.uuid4()), current_org_id(), sanitise(name), sanitise(property_name), monthly_rent, due_day, next_due.strftime('%Y-%m-%d'), 1))
                    conn.commit()
                st.success(t('landlord_added'))
                st.rerun()
    with get_db() as conn:
        landlords = conn.execute('SELECT * FROM landlords WHERE org_id=? AND active=1', (current_org_id(),)).fetchall()
        if landlords:
            today = datetime.now().date()
            upcoming = []
            for l in landlords:
                ldict = dict(l)
                next_due = datetime.strptime(ldict['next_due_date'], '%Y-%m-%d').date()
                days_left = (next_due - today).days
                if days_left <= 7 and days_left >= 0:
                    upcoming.append(ldict)
            if upcoming:
                st.warning(f"⚠️ {len(upcoming)} {t('landlords')} due within 7 days")
                for u in upcoming:
                    st.markdown(f"- **{u['name']}** – {u['property']}: {format_currency(u['monthly_rent'], 'USD')} due on {u['next_due_date']}")
            else:
                st.success(f"No immediate {t('landlords')} due")
            df_landlords = pd.DataFrame([dict(l) for l in landlords])
            st.dataframe(df_landlords[['name', 'property', 'monthly_rent', 'next_due_date']], use_container_width=True)
            with st.expander(f"💰 {t('record_payment')}"):
                selected = st.selectbox(t('landlord_name'), [l['name'] for l in landlords])
                payment_date = st.date_input(t('date'), datetime.now())
                amount = st.number_input(t('amount_paid'), min_value=0.0, step=100.0)
                reference = st.text_input(t('reference'))
                if st.button(t('record_payment')):
                    landlord = next(l for l in landlords if l['name'] == selected)
                    with get_db() as conn2:
                        conn2.execute('INSERT INTO landlord_payments (id, org_id, landlord_id, payment_date, amount, reference) VALUES (?,?,?,?,?,?)',
                                      (str(uuid.uuid4()), current_org_id(), landlord['id'], payment_date.strftime('%Y-%m-%d'), amount, sanitise(reference)))
                        new_due = payment_date.replace(day=landlord['due_day']) + timedelta(days=30)
                        if new_due.day != landlord['due_day']:
                            new_due = new_due.replace(day=1) + timedelta(days=landlord['due_day']-1)
                        conn2.execute('UPDATE landlords SET last_paid_date=?, next_due_date=? WHERE id=?',
                                      (payment_date.strftime('%Y-%m-%d'), new_due.strftime('%Y-%m-%d'), landlord['id']))
                        conn2.commit()
                    st.success(t('payment_recorded'))
                    st.rerun()
        else:
            st.info(t('no_receipts'))

def capex_projects_module():
    st.markdown(f"## 🏗️ {t('capex')}")
    with st.expander(f"➕ {t('new_capex_project')}"):
        with st.form("new_capex"):
            proj_name = st.text_input(t('project_name'))
            budget = st.number_input(t('total_budget'), min_value=0.0, step=10000.0)
            start_date = st.date_input(t('start_date'), datetime.now())
            end_date = st.date_input(t('expected_end_date'), datetime.now() + timedelta(days=90))
            notes = st.text_area(t('notes'))
            if st.form_submit_button(t('create_project')):
                pid = str(uuid.uuid4())
                with get_db() as conn:
                    conn.execute('INSERT INTO capex_projects (id, org_id, project_name, budget, spent_to_date, start_date, expected_end_date, status, progress_percent, notes) VALUES (?,?,?,?,?,?,?,?,?,?)',
                                 (pid, current_org_id(), sanitise(proj_name), budget, 0, start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'), "Planning", 0, sanitise(notes)))
                    conn.commit()
                st.success(t('project_created'))
                st.rerun()
    with get_db() as conn:
        projects = conn.execute('SELECT * FROM capex_projects WHERE org_id=? ORDER BY start_date DESC', (current_org_id(),)).fetchall()
        if projects:
            for proj in projects:
                p = dict(proj)
                with st.expander(f"📐 {p['project_name']} – {p['status']} ({p['progress_percent']}%)"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric(t('total_budget'), format_currency(p['budget'], 'USD'))
                        st.metric(t('total_spent'), format_currency(p['spent_to_date'], 'USD'))
                    with col2:
                        st.progress(p['progress_percent']/100, text=f"{t('progress')}: {p['progress_percent']}%")
                    st.caption(f"{t('start_date')}: {p['start_date']} | {t('expected_end_date')}: {p['expected_end_date']}")
                    with st.form(key=f"expense_{p['id']}"):
                        expense_date = st.date_input(t('expense_date'), datetime.now())
                        expense_amount = st.number_input(t('amount'), min_value=0.0, step=100.0)
                        expense_category = st.selectbox(t('category'), ["Equipment", "Construction", "Consulting", "Software", "Other"])
                        vendor = st.text_input(t('vendor'))
                        if st.form_submit_button(t('record_expense')):
                            with get_db() as conn2:
                                conn2.execute('INSERT INTO capex_expenses (id, org_id, project_id, expense_date, amount, category, vendor) VALUES (?,?,?,?,?,?,?)',
                                              (str(uuid.uuid4()), current_org_id(), p['id'], expense_date.strftime('%Y-%m-%d'), expense_amount, expense_category, sanitise(vendor)))
                                new_spent = p['spent_to_date'] + expense_amount
                                new_progress = int((new_spent / p['budget']) * 100) if p['budget'] > 0 else 0
                                conn2.execute('UPDATE capex_projects SET spent_to_date=?, progress_percent=? WHERE id=?', (new_spent, new_progress, p['id']))
                                conn2.commit()
                            st.success(t('expense_recorded'))
                            st.rerun()
        else:
            st.info(t('no_receipts'))

def petty_cash_module():
    st.markdown(f"## 💵 {t('petty_cash')}")
    with st.expander(f"➕ {t('new_petty_cash_fund')}"):
        with st.form("new_fund"):
            fund_name = st.text_input(t('fund_name'), "Office Petty Cash")
            initial_balance = st.number_input(t('initial_balance'), min_value=0.0, step=500.0)
            custodian = st.text_input(t('custodian'))
            if st.form_submit_button(t('create_fund')):
                fid = str(uuid.uuid4())
                with get_db() as conn:
                    conn.execute('INSERT INTO petty_cash_funds (id, org_id, fund_name, initial_balance, current_balance, custodian, last_reconciled) VALUES (?,?,?,?,?,?,?)',
                                 (fid, current_org_id(), sanitise(fund_name), initial_balance, initial_balance, sanitise(custodian), datetime.now().isoformat()))
                    conn.commit()
                st.success(t('fund_created'))
                st.rerun()
    with get_db() as conn:
        funds = conn.execute('SELECT * FROM petty_cash_funds WHERE org_id=?', (current_org_id(),)).fetchall()
        if funds:
            for fund in funds:
                f = dict(fund)
                with st.expander(f"💰 {f['fund_name']} – {t('current_balance')}: {format_currency(f['current_balance'], 'USD')} ({t('custodian')}: {f['custodian']})"):
                    col1, col2 = st.columns(2)
                    with col1:
                        tx_type = st.selectbox(t('transaction_type'), ["Expense", "Top-up"], key=f"type_{f['id']}")
                        amount = st.number_input(t('amount'), min_value=0.0, step=10.0, key=f"amt_{f['id']}")
                        category = st.text_input(t('category'), key=f"cat_{f['id']}")
                    with col2:
                        description = st.text_area(t('description'), key=f"desc_{f['id']}")
                        receipt = st.file_uploader(t('receipt_optional'), type=['jpg','png','pdf'], key=f"rec_{f['id']}")
                    if st.button(t('record_transaction'), key=f"btn_{f['id']}"):
                        if receipt:
                            ok, msg = validate_file_upload(receipt, max_size_mb=5)
                            if not ok:
                                st.error(msg)
                                continue
                        receipt_id = None
                        if receipt:
                            receipt_data = receipt.read()
                            doc_id = str(uuid.uuid4())
                            with get_db() as conn2:
                                conn2.execute('INSERT INTO documents (id, org_id, filename, file_data, content_type, uploaded_at) VALUES (?,?,?,?,?,?)',
                                              (doc_id, current_org_id(), receipt.name, receipt_data, receipt.type, datetime.now().isoformat()))
                                receipt_id = doc_id
                        with get_db() as conn2:
                            tx_id = str(uuid.uuid4())
                            conn2.execute('INSERT INTO petty_cash_transactions (id, org_id, fund_id, transaction_date, amount, type, category, description, receipt_id, approved_by) VALUES (?,?,?,?,?,?,?,?,?,?)',
                                          (tx_id, current_org_id(), f['id'], datetime.now().strftime('%Y-%m-%d'), amount, tx_type, sanitise(category), sanitise(description), receipt_id, st.session_state.user['email']))
                            if tx_type == "Expense":
                                new_bal = f['current_balance'] - amount
                            else:
                                new_bal = f['current_balance'] + amount
                            conn2.execute('UPDATE petty_cash_funds SET current_balance=?, last_reconciled=? WHERE id=?', (new_bal, datetime.now().isoformat(), f['id']))
                            conn2.commit()
                        st.success(t('transaction_recorded'))
                        st.rerun()
                    with get_db() as conn2:
                        txs = conn2.execute('SELECT transaction_date, amount, type, category, description FROM petty_cash_transactions WHERE fund_id=? ORDER BY transaction_date DESC LIMIT 10', (f['id'],)).fetchall()
                        if txs:
                            st.markdown(f"**{t('recent_transactions')}**")
                            st.dataframe(pd.DataFrame([dict(t) for t in txs]), use_container_width=True)
        else:
            st.info(t('no_receipts'))

# ==================== NEW CAMPAIGN FLIGHTING MODULE ====================
def campaign_flighting_module():
    st.markdown(f"## 🎯 {t('campaign_flighting')}")
    st.markdown(f"*{t('campaign_flighting')}*")
    
    # Microsoft Teams integration – get webhook URL from organization settings
    with get_db() as conn:
        org = conn.execute('SELECT teams_webhook FROM organizations WHERE id = ?', (current_org_id(),)).fetchone()
        teams_webhook = org['teams_webhook'] if org else None
    
    # Add new campaign project
    with st.expander(f"➕ {t('add_project')}"):
        with st.form("add_campaign"):
            project_name = st.text_input(t('project_name'))
            client = st.text_input(t('client'))
            billboard_size = st.selectbox(t('billboard_size'), ["Small", "Medium", "Large", "Extra Large"])
            site = st.text_input(t('site'))
            due_date = st.date_input(t('due_date'), datetime.now() + timedelta(days=7))
            notes = st.text_area(t('notes'))
            send_to_teams = st.checkbox(t('send_to_teams'), value=bool(teams_webhook))
            submitted = st.form_submit_button(t('add_project'))
            if submitted:
                project_id = str(uuid.uuid4())
                with get_db() as conn2:
                    conn2.execute('''INSERT INTO campaign_projects 
                        (id, org_id, project_name, client, billboard_size, site, due_date, status, created_by, created_at, notes)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
                        (project_id, current_org_id(), sanitise(project_name), sanitise(client), billboard_size, sanitise(site),
                         due_date.strftime('%Y-%m-%d'), 'Planned', st.session_state.user['email'], datetime.now().isoformat(), sanitise(notes)))
                    conn2.commit()
                st.success(t('record_saved'))
                # Send to Teams if webhook configured and checkbox true
                if send_to_teams and teams_webhook:
                    try:
                        message = {
                            "summary": f"New Campaign Project: {project_name}",
                            "sections": [{
                                "activityTitle": f"Project: {project_name}",
                                "activitySubtitle": f"Due: {due_date.strftime('%Y-%m-%d')}",
                                "facts": [
                                    {"name": "Client", "value": client},
                                    {"name": "Billboard Size", "value": billboard_size},
                                    {"name": "Site", "value": site},
                                    {"name": "Created by", "value": st.session_state.user['email']}
                                ],
                                "text": notes if notes else ""
                            }]
                        }
                        requests.post(teams_webhook, json=message, timeout=5)
                        st.info("📢 Notification sent to Microsoft Teams")
                    except Exception as e:
                        st.warning(f"Could not send to Teams: {e}")
                st.rerun()
    
    # Display projects in calendar view (list sorted by due date)
    with get_db() as conn:
        projects = conn.execute('''SELECT * FROM campaign_projects WHERE org_id = ? ORDER BY due_date ASC''', (current_org_id(),)).fetchall()
        if projects:
            st.markdown(f"### {t('upcoming_projects')}")
            df = pd.DataFrame([dict(p) for p in projects])
            df['due_date_display'] = pd.to_datetime(df['due_date']).dt.strftime('%Y-%m-%d')
            st.dataframe(df[['project_name', 'client', 'billboard_size', 'site', 'due_date_display', 'status', 'created_by']], use_container_width=True)
            
            # Simple calendar table (week view)
            st.markdown(f"### {t('project_calendar')}")
            df['week'] = pd.to_datetime(df['due_date']).dt.isocalendar().week
            for week, group in df.groupby('week'):
                with st.expander(f"Week {week}"):
                    for _, row in group.iterrows():
                        st.markdown(f"**{row['due_date_display']}** – {row['project_name']} (Client: {row['client']}, Site: {row['site']})")
        else:
            st.info(t('no_receipts'))
    
    # Settings for Teams webhook
    with st.expander(f"🔧 {t('teams_integration')}"):
        new_webhook = st.text_input(t('teams_webhook_url'), value=teams_webhook or "", placeholder="https://yourdomain.webhook.office.com/...")
        if st.button(t('save')):
            with get_db() as conn:
                conn.execute('UPDATE organizations SET teams_webhook = ? WHERE id = ?', (new_webhook, current_org_id()))
                conn.commit()
            st.success("Webhook saved")
            st.rerun()

# ==================== LEGAL PAGES ====================
def terms_of_service():
    st.markdown(f"## {t('terms_of_service')}")
    st.markdown("""
    **1. Acceptance of Terms**  
    By using ARAI Africa, you agree to these terms. If you do not agree, do not use the platform.

    **2. Use of Platform**  
    You may not use ARAI Africa for any illegal purpose. You are responsible for all data you upload. Prohibited activities include:
    - Money laundering or terrorist financing (as defined by the Mauritian Financial Intelligence Unit).
    - Uploading malware or malicious code.
    - Attempting to reverse‑engineer or hack the platform.

    **3. Intellectual Property**  
    All software, algorithms, and content are owned by ARAI Africa (Mauritius). You retain ownership of your data.

    **4. Indemnification**  
    You agree to defend, indemnify, and hold harmless ARAI Africa and its officers from any claims arising from your use of the platform.

    **5. Warranty Disclaimer**  
    The platform is provided “AS IS” and “AS AVAILABLE” without warranties of merchantability, fitness for a particular purpose, or non‑infringement.

    **6. Limitation of Liability**  
    To the maximum extent permitted by law, ARAI Africa’s total liability shall not exceed the fees paid by you (or $100 if no fees). In no event shall ARAI Africa be liable for indirect, incidental, or consequential damages.

    **7. Force Majeure**  
    ARAI Africa is not liable for delays or failures caused by events beyond its reasonable control (e.g., natural disasters, government actions, internet outages).

    **8. Governing Law & Dispute Resolution**  
    These terms are governed by the laws of the Republic of Mauritius. Any dispute arising out of or relating to these terms shall be resolved by binding arbitration in Port Louis, Mauritius, in accordance with the Mauritian Arbitration Act 2008. The arbitration shall be conducted in English.

    **9. Data Processing**  
    You are the data controller; ARAI Africa is the data processor. A separate Data Processing Agreement (DPA) is available upon request.

    **10. Export Controls & Sanctions**  
    You warrant that you are not located in a country subject to international sanctions (e.g., UN, EU, US OFAC) and will not use the platform in violation of any export control laws.

    **11. Termination**  
    ARAI Africa may suspend or terminate your access for violation of these terms.

    **12. Changes to Terms**  
    We may update these terms; continued use constitutes acceptance.

    **13. Regional Expansion**  
    ARAI Africa is headquartered in Mauritius and operates across the Indian Ocean and pan‑African region. By using the platform, you consent to data being processed in accordance with the laws of Mauritius and any applicable local laws where you operate.
    """)

def privacy_policy():
    st.markdown(f"## {t('privacy_policy')}")
    st.markdown("""
    **Data Controller & Processor**  
    You (the customer) are the data controller. ARAI Africa (Mauritius) is the data processor.

    **Data Collected**  
    - Account information: email, name, role.
    - Transaction and receipt data (amounts, dates, merchant names).
    - User activity logs (audit trail).

    **Purpose of Processing**  
    - To provide reconciliation, AML monitoring, and reporting services.
    - To improve the platform (anonymised statistics).

    **Legal Basis**  
    Processing is based on your consent and the performance of our contract, as permitted under the Mauritian Data Protection Act 2017.

    **Data Storage & Security**  
    Data is stored locally on your server (SQLite database) with encryption at rest (recommended). We do not transfer data to external servers.

    **Data Sharing**  
    We do not sell or share your data with third parties except:
    - When required by law (e.g., court order, regulatory request from the Mauritian Financial Services Commission or similar authorities).
    - With your explicit consent.

    **Data Subject Rights (under Data Protection Act 2017)**  
    You have the right to:
    - Access your data.
    - Rectify inaccurate data.
    - Erasure (request deletion – available in Settings).
    - Restrict processing.
    - Data portability (contact support).

    **Data Breach Notification**  
    In the event of a data breach, we will notify affected users within 72 hours as required by the Mauritian Data Protection Act 2017 and similar laws in other African jurisdictions where we operate.

    **Cookies & Tracking**  
    ARAI Africa uses only essential session storage (no third‑party cookies). No tracking for advertising.

    **Children’s Privacy**  
    The platform is not intended for persons under 18. We do not knowingly collect data from minors.

    **Retention**  
    Financial records are retained for 7 years to comply with banking and AML regulations (e.g., Bank of Mauritius, CBK, CBN, SARB). After 7 years, data is deleted.

    **International Transfers**  
    Data is stored on your own server; no international transfer by default. If you operate across borders, you are responsible for compliance with local data protection laws.

    **Contact**  
    For privacy concerns or to exercise your rights, email: privacy@arai.africa.

    **Complaints**  
    You may lodge a complaint with the Mauritian Data Protection Office (DPO) or your local data protection authority.

    **Changes to this Policy**  
    We will notify users of material changes via the dashboard.
    """)

def acceptable_use():
    st.markdown("## Acceptable Use Policy")
    st.markdown("""
    You agree not to:
    - Use ARAI Africa for any illegal activity, including money laundering, terrorist financing, or sanctions evasion.
    - Upload fraudulent, forged, or misleading receipts or transactions.
    - Attempt to gain unauthorised access to other organisations’ data.
    - Reverse‑engineer, decompile, or extract the platform’s source code.
    - Use automated scripts or bots to overload the platform.
    - Share your login credentials with unauthorised persons.

    Violation may result in immediate termination and legal action in Mauritius or the relevant jurisdiction.
    """)

def dpa():
    st.markdown("## Data Processing Agreement (DPA)")
    st.markdown("""
    This DPA supplements the Terms of Service. It applies where ARAI Africa processes personal data on your behalf.

    **1. Subject Matter**  
    Processing of financial transaction and receipt data for audit/compliance purposes.

    **2. Duration**  
    For as long as you have an active account plus 7 years retention.

    **3. Nature & Purpose**  
    Automated reconciliation, AML monitoring, predictive analytics.

    **4. Data Subject Categories**  
    Your employees, clients, and counterparties as reflected in the data you upload.

    **5. Security Measures**  
    - Encryption at rest (recommended).
    - Access controls (role‑based).
    - Audit logging (already implemented).

    **6. Sub‑processors**  
    None currently. Any future sub‑processors will be listed here and notified to you.

    **7. Data Subject Rights**  
    ARAI Africa will assist you in fulfilling data subject requests (access, deletion, rectification) under the Mauritian Data Protection Act 2017 and applicable pan‑African laws.

    **8. Breach Notification**  
    ARAI Africa will notify you without undue delay (within 72 hours).

    **9. Return or Deletion**  
    Upon termination, all data is deleted after 7 years or earlier at your request.

    **10. Governing Law**  
    This DPA is governed by the laws of Mauritius.

    To sign this DPA, contact legal@arai.africa.
    """)

# ==================== EMAIL VERIFICATION HELPERS ====================
import random

def generate_verification_code():
    return str(random.randint(100000, 999999))

def send_verification_email(email, code):
    subject = "Verify your ARAI Africa account"
    body = f"Your verification code is: {code}\n\nEnter this code in the app to complete your registration. The code expires in 10 minutes."
    return send_email_report(email, subject, body)

def register_user_with_verification(org_name, email, name, password):
    valid, msg = validate_password(password)
    if not valid:
        return False, msg, None
    with get_db() as conn:
        # Check if user already exists (verified)
        existing = conn.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone()
        if existing:
            return False, "Email already registered. Please log in.", None
        # Delete any old pending entry for this email
        conn.execute('DELETE FROM pending_users WHERE email = ?', (email,))
        code = generate_verification_code()
        expiry = (datetime.now() + timedelta(minutes=10)).isoformat()
        conn.execute('''INSERT INTO pending_users (email, org_name, name, password_hash, verification_code, code_expiry, created_at)
                        VALUES (?,?,?,?,?,?,?)''',
                     (email, sanitise(org_name), sanitise(name), hash_password(password), code, expiry, datetime.now().isoformat()))
        conn.commit()
    # Send email
    if send_verification_email(email, code):
        return True, "Verification code sent to your email. Please enter it below.", code
    else:
        return False, "Failed to send verification email. Check SMTP settings.", None

def verify_and_create_user(email, code):
    with get_db() as conn:
        pending = conn.execute('SELECT * FROM pending_users WHERE email = ? AND verification_code = ?', (email, code)).fetchone()
        if not pending:
            return False, "Invalid verification code."
        if datetime.now() > datetime.fromisoformat(pending['code_expiry']):
            conn.execute('DELETE FROM pending_users WHERE email = ?', (email,))
            return False, "Verification code expired. Please register again."
        # Create organization and user
        org_id = str(uuid.uuid4())
        conn.execute('INSERT INTO organizations (id, name, created_at) VALUES (?,?,?)',
                     (org_id, pending['org_name'], datetime.now().isoformat()))
        user_id = str(uuid.uuid4())
        conn.execute('''INSERT INTO users (id, email, name, password_hash, role, org_id, created_at)
                        VALUES (?,?,?,?,?,?,?)''',
                     (user_id, email, pending['name'], pending['password_hash'], 'admin', org_id, datetime.now().isoformat()))
        conn.execute('DELETE FROM pending_users WHERE email = ?', (email,))
        conn.commit()
        return True, "Account verified. You can now log in."

# ==================== DASHBOARD & LOGIN ====================
def luxury_dashboard():
    st.markdown(f"""
    <div style="text-align: center; padding: 2rem 0;">
        <h1 style="font-size: 3rem;">🤖 ARAI Africa</h1>
        <p style="font-size: 1.2rem; color: #2c5f82;">{t('welcome')}</p>
        <p style="margin-top: -0.5rem;">AI-Powered Reconciliation | AML/CFT | Predictive Analytics | Operations Management</p>
        <p style="font-size: 0.8rem; margin-top: 0.5rem;">Headquartered in Mauritius | Serving the Indian Ocean & Pan‑Africa</p>
    </div>
    """, unsafe_allow_html=True)
    st.warning(t('legal_disclaimer'))
    receipts = load_receipts()
    transactions = load_transactions()
    total = sum(r['total_amount'] for r in receipts)
    pending = get_pending_tasks()
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(f"📄 {t('receipts')}", len(receipts), help="Total uploaded receipts")
    with col2:
        st.metric(f"💰 {t('total_value')}", format_currency(total, st.session_state.display_currency))
    with col3:
        st.metric(f"🔄 {t('transactions')}", len(transactions))
    with col4:
        st.metric(f"⏳ {t('pending_tasks')}", len(pending))
    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"### 🔍 {t('recent_receipts')}")
        if receipts:
            df = pd.DataFrame(receipts[:5])
            st.dataframe(df[['merchant', 'total_amount', 'receipt_date']], use_container_width=True)
        else:
            st.info(t('no_receipts'))
    with col2:
        st.markdown(f"### ⚠️ {t('aml_alerts')}")
        alerts = aml_monitoring(transactions)
        if alerts:
            for a in alerts[:3]:
                st.warning(a['message'])
        else:
            st.success(t('no_active_alerts'))
    st.markdown("---")
    st.markdown(f"### 🚀 {t('quick_actions')}")
    quick_cols = st.columns(5)
    with quick_cols[0]:
        if st.button(f"📸 {t('scan_receipt')}", use_container_width=True):
            st.session_state.active_module = "ocr"
            st.rerun()
    with quick_cols[1]:
        if st.button(f"📁 {t('batch_import')}", use_container_width=True):
            st.session_state.active_module = "batch"
            st.rerun()
    with quick_cols[2]:
        if st.button(f"🔍 {t('run_audit')}", use_container_width=True):
            st.session_state.active_module = "audit"
            st.rerun()
    with quick_cols[3]:
        if st.button(f"📋 {t('workflows')}", use_container_width=True):
            st.session_state.active_module = "workflows"
            st.rerun()
    with quick_cols[4]:
        if st.button(f"📊 {t('sales_monitor')}", use_container_width=True):
            st.session_state.active_module = "sales_monitor"
            st.rerun()

def luxury_login():
    st.markdown(f"""
    <div style="text-align: center; padding: 3rem 0;">
        <h1 style="font-size: 4rem;">🤖 ARAI Africa</h1>
        <p style="font-size: 1.5rem; color: #2c5f82;">{t('welcome')}</p>
        <p style="margin-top: -0.5rem;">AI-Powered Reconciliation | AML/CFT | Predictive Analytics</p>
        <p style="font-size: 0.8rem; margin-top: 0.5rem;">Headquartered in Mauritius | Serving the Indian Ocean & Pan‑Africa</p>
    </div>
    """, unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.warning(t('legal_disclaimer'))
        
        tab1, tab2 = st.tabs(["🔐 Sign In", "📝 Create Account"])
        
        with tab1:
            st.markdown("### Sign In")
            email = st.text_input(t('email'), key="login_email")
            password = st.text_input(t('password'), type="password", key="login_password")
            with st.expander(t('view_terms')):
                terms_of_service()
            with st.expander(t('view_privacy')):
                privacy_policy()
            
            if st.button(t('sign_in'), use_container_width=True, key="login_button"):
                # Demo admin login
                if email == "admin@arai.africa" and password == "admin123":
                    st.session_state.user = {'email': email, 'name': 'Admin', 'org_id': 'default_org'}
                    st.session_state.user_role = 'admin'
                    with get_db() as conn:
                        user = conn.execute('SELECT consent_given FROM users WHERE email = ?', (email,)).fetchone()
                        if user and user['consent_given']:
                            st.rerun()
                        else:
                            st.session_state.consent_needed = True
                            st.rerun()
                else:
                    # Normal user
                    with get_db() as conn:
                        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
                        if user and user['password_hash'] == hash_password(password):
                            st.session_state.user = {'email': user['email'], 'name': user['name'], 'org_id': user['org_id']}
                            st.session_state.user_role = user['role']
                            if user['consent_given']:
                                st.rerun()
                            else:
                                st.session_state.consent_needed = True
                                st.rerun()
                        else:
                            st.error("Invalid email or password")
        
        with tab2:
            st.markdown("### Create New Account")
            org_name = st.text_input("Organization Name", key="reg_org")
            reg_name = st.text_input("Your Full Name", key="reg_name")
            reg_email = st.text_input(t('email'), key="reg_email")
            reg_password = st.text_input(t('password'), type="password", key="reg_password")
            reg_confirm = st.text_input("Confirm Password", type="password", key="reg_confirm")
            with st.expander(t('view_terms')):
                terms_of_service()
            with st.expander(t('view_privacy')):
                privacy_policy()
            
            if st.button("Send Verification Code", use_container_width=True, key="send_code"):
                if reg_password != reg_confirm:
                    st.error("Passwords do not match.")
                elif not org_name or not reg_name or not reg_email:
                    st.error("All fields are required.")
                else:
                    success, msg, code = register_user_with_verification(org_name, reg_email, reg_name, reg_password)
                    if success:
                        st.session_state.pending_verification_email = reg_email
                        st.session_state.pending_verification_code_expected = code
                        st.success(msg)
                    else:
                        st.error(msg)
            
            if 'pending_verification_email' in st.session_state:
                st.markdown("### Verify Your Email")
                entered_code = st.text_input("Enter the 6-digit code sent to your email", key="verify_code")
                if st.button("Verify & Activate Account", key="verify_button"):
                    success, msg = verify_and_create_user(st.session_state.pending_verification_email, entered_code)
                    if success:
                        st.success(msg)
                        del st.session_state.pending_verification_email
                        del st.session_state.pending_verification_code_expected
                        st.info("You can now log in with your email and password.")
                        st.rerun()
                    else:
                        st.error(msg)
        
        st.markdown("---")
        st.caption("Demo: admin@arai.africa / admin123")

# ==================== SIDEBAR ====================
def luxury_sidebar():
    with st.sidebar:
        st.markdown("""
        <div style="text-align: center; padding: 1rem 0;">
            <h2 style="margin:0; color:#1e2a3e;">🤖 ARAI</h2>
            <p style="color: #2c5f82; margin:0; font-size:0.8rem;">Africa</p>
        </div>
        """, unsafe_allow_html=True)
        st.caption(f"👤 {st.session_state.user['email']}")
        st.caption(f"🔑 {t('role')}: {st.session_state.user_role.title()}")
        st.markdown("---")
        dark_mode = st.toggle(f"🌙 {t('dark_mode')}", value=st.session_state.get('dark_mode', False))
        if dark_mode != st.session_state.get('dark_mode', False):
            st.session_state.dark_mode = dark_mode
            st.rerun()
        # Language selector – 5 languages
        lang_sel = st.selectbox(f"🌐 {t('language')}", 
                                ['en', 'fr', 'pt', 'sw', 'ar'],
                                format_func=lambda x: {'en':'English', 'fr':'Français', 'pt':'Português', 'sw':'Kiswahili', 'ar':'العربية'}[x],
                                index=['en','fr','pt','sw','ar'].index(st.session_state.get('language','en')))
        if lang_sel != st.session_state.get('language', 'en'):
            st.session_state.language = lang_sel
            with get_db() as conn:
                conn.execute('UPDATE users SET language = ? WHERE email = ?', (lang_sel, st.session_state.user['email']))
                conn.commit()
            st.rerun()
        st.caption(f"{t('current_language')}: {lang_sel.upper()}")
        st.markdown("---")
        modules = [
            ("🏠", "dashboard", t('dashboard')),
            ("📸", "ocr", t('receipt_ocr')),
            ("📁", "batch", t('batch_import')),
            ("🔍", "similarity", t('similarity')),
            ("🎯", "predictive", t('predictive')),
            ("📋", "workflows", t('workflows')),
            ("🔌", "integrations", t('integrations')),
            ("📱", "mobile", t('mobile_money')),
            ("💳", "gateways", t('gateways')),
            ("👛", "multiwallet", t('multi_wallet')),
            ("📊", "tax", t('tax_intel')),
            ("🕵️", "audit", t('continuous_audit')),
            ("📋", "aml", t('aml_cft')),
            ("🏛️", "regulatory", t('regulatory')),
            ("📚", "compliance", t('compliance_kb')),
            ("🪙", "crypto", t('crypto')),
            ("📊", "graph", t('graph_fraud')),
            ("🔎", "search", t('compliance_search')),
            ("📄", "xml", t('xml_export')),
            ("📎", "docs", t('documents')),
            ("👥", "activity", t('user_activity')),
            ("⚙️", "settings", t('settings')),
            ("ℹ️", "help", t('help')),
            ("⚖️", "terms", t('terms_of_service')),
            ("🔒", "privacy", t('privacy_policy')),
            ("📜", "acceptable_use", "Acceptable Use"),
            ("📄", "dpa", "Data Processing Agreement (DPA)"),
            ("🧪", "am_header", t('am_testing')),
            ("📊", "sales_monitor", t('sales_monitor')),
            ("📈", "business_dev", t('business_dev')),
            ("🏢", "landlords", t('landlords')),
            ("🎯", "campaign", t('flighting')),
            ("🏗️", "capex", t('capex')),
            ("💵", "petty_cash", t('petty_cash')),
        ]
        for icon, mod_id, label in modules:
            if mod_id == "am_header":
                st.markdown(f"### {label}")
                continue
            if st.button(f"{icon} {label}", use_container_width=True, key=f"menu_{mod_id}"):
                st.session_state.active_module = mod_id
                st.rerun()
        st.markdown("---")
        receipts = load_receipts()
        st.metric(t('receipts'), len(receipts))
        total_spent = sum(r.get('total_amount', 0) for r in receipts)
        st.metric(t('total_spent'), format_currency(total_spent, st.session_state.display_currency))
        st.metric(t('transactions'), len(load_transactions()))

# ==================== AUTHENTICATION ====================
def hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def create_default_org_and_user():
    with get_db() as conn:
        org = conn.execute('SELECT id FROM organizations LIMIT 1').fetchone()
        if not org:
            org_id = str(uuid.uuid4())
            conn.execute('INSERT INTO organizations (id, name, created_at) VALUES (?,?,?)',
                         (org_id, "Default Organization", datetime.now().isoformat()))
            user_id = str(uuid.uuid4())
            conn.execute('INSERT INTO users (id, email, name, password_hash, role, org_id, created_at) VALUES (?,?,?,?,?,?,?)',
                         (user_id, "admin@arai.africa", "Admin", hash_password("admin123"), "admin", org_id, datetime.now().isoformat()))
            conn.commit()

# ==================== CORE CRUD FUNCTIONS ====================
def add_receipt(merchant, amount, tax, date, filename, category=None, image_base64=None, currency='USD', tags=None, notes=None, tax_deductible=False, split_data=None):
    merchant = sanitise(merchant)
    notes = sanitise(notes)
    tags = [sanitise(t) for t in (tags or [])]
    org_id = current_org_id()
    if not org_id: return None
    if not category and st.session_state.get('auto_categorize', True):
        with get_db() as conn:
            rules = conn.execute('SELECT keyword, category FROM categorization_rules WHERE org_id = ? ORDER BY priority DESC', (org_id,)).fetchall()
        for rule in rules:
            if rule['keyword'].lower() in merchant.lower():
                category = rule['category']
                break
        if not category:
            if any(x in merchant.lower() for x in ['mpesa','airtel','mtn','vodacom','tigo']): category = 'Mobile Money'
            elif any(x in merchant.lower() for x in ['flutterwave','paystack','interswitch','paga','cellulant']): category = 'Payment Gateway'
            else: category = 'Other'
    receipt_id = str(uuid.uuid4())
    amount_usd = convert_currency(amount, currency, 'USD')
    tax_usd = convert_currency(tax, currency, 'USD')
    with get_db() as conn:
        conn.execute('''INSERT INTO receipts (id, org_id, merchant, original_merchant, total_amount, total_amount_usd, tax_amount, tax_amount_usd, receipt_date, filename, category, created_at, created_by, confidence, has_image, currency, tags, notes, tax_deductible, share_token, share_count, imported, workflow_status, risk_score) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                     (receipt_id, org_id, merchant, merchant, amount, amount_usd, tax, tax_usd, date, filename, category, datetime.now().isoformat(), st.session_state.user.get('email'), 'High', 1 if image_base64 else 0, currency, json.dumps(tags), notes, 1 if tax_deductible else 0, str(uuid.uuid4()), 0, 0, 'completed', 0))
        if image_base64:
            conn.execute('INSERT INTO receipt_images (receipt_id, image_base64) VALUES (?,?)', (receipt_id, image_base64))
        conn.commit()
    add_notification("Receipt added", f"{merchant} - {format_currency(amount, currency)}", "success")
    log_audit("receipt_created", f"Added {merchant} for {amount} {currency}")
    return receipt_id

def load_receipts():
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM receipts WHERE org_id = ? ORDER BY receipt_date DESC', (current_org_id(),)).fetchall()
        return [dict(row) for row in rows]

def delete_receipt(receipt_id):
    if not has_permission('delete'):
        return False
    with get_db() as conn:
        conn.execute('DELETE FROM receipts WHERE id = ? AND org_id = ?', (receipt_id, current_org_id()))
        conn.execute('DELETE FROM receipt_images WHERE receipt_id = ?', (receipt_id,))
        conn.commit()
    log_audit("receipt_deleted", f"Deleted receipt {receipt_id}")
    return True

def add_transaction(tx):
    tx['sender'] = sanitise(tx.get('sender', ''))
    tx['receiver'] = sanitise(tx.get('receiver', ''))
    tx['reference'] = sanitise(tx.get('reference', ''))
    tx['provider'] = sanitise(tx.get('provider', ''))
    with get_db() as conn:
        conn.execute('''INSERT INTO transactions (id, org_id, date, time, transaction_type, amount, sender, receiver, reference, status, provider, currency, risk_score, workflow_status, wallet, fee) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                     (str(uuid.uuid4()), current_org_id(), tx.get('date'), tx.get('time'), tx.get('transaction_type'), tx.get('amount'), tx.get('sender'), tx.get('receiver'), tx.get('reference'), tx.get('status'), tx.get('provider'), tx.get('currency'), tx.get('risk_score',0), tx.get('workflow_status','completed'), tx.get('wallet'), tx.get('fee',0)))
        conn.commit()

def load_transactions():
    with get_db() as conn:
        return [dict(row) for row in conn.execute('SELECT * FROM transactions WHERE org_id = ? ORDER BY date DESC', (current_org_id(),)).fetchall()]

def delete_transaction(tx_id):
    with get_db() as conn:
        conn.execute('DELETE FROM transactions WHERE id = ? AND org_id = ?', (tx_id, current_org_id()))
        conn.commit()

def add_wallet(name, currency, balance):
    name = sanitise(name)
    with get_db() as conn:
        conn.execute('INSERT OR REPLACE INTO wallets (org_id, name, currency, balance, created_at) VALUES (?,?,?,?,?)', (current_org_id(), name, currency, balance, datetime.now().isoformat()))
        conn.commit()

def load_wallets():
    with get_db() as conn:
        return {row['name']: {'currency': row['currency'], 'balance': row['balance']} for row in conn.execute('SELECT name, currency, balance FROM wallets WHERE org_id = ?', (current_org_id(),)).fetchall()}

def delete_wallet(name):
    with get_db() as conn:
        conn.execute('DELETE FROM wallets WHERE org_id = ? AND name = ?', (current_org_id(), name))
        conn.commit()

def create_workflow_task(transaction_id, task_type, assigned_to, priority='medium'):
    task_id = str(uuid.uuid4())
    with get_db() as conn:
        conn.execute('INSERT INTO workflow_tasks (id, org_id, transaction_id, task_type, status, assigned_to, created_at, priority, comments) VALUES (?,?,?,?,?,?,?,?,?)',
                     (task_id, current_org_id(), transaction_id, task_type, 'pending', assigned_to, datetime.now().isoformat(), priority, json.dumps([])))
        conn.commit()
    add_notification(f"New {task_type} task", f"Assigned to {assigned_to}", "info")
    return task_id

def get_pending_tasks():
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM workflow_tasks WHERE org_id = ? AND status = ?', (current_org_id(), 'pending')).fetchall()
        return [dict(row) for row in rows]

def approve_task(task_id, comment):
    with get_db() as conn:
        comments = json.loads(conn.execute('SELECT comments FROM workflow_tasks WHERE id=? AND org_id=?', (task_id, current_org_id())).fetchone()['comments'])
        comments.append({'user':st.session_state.user['email'], 'comment':sanitise(comment), 'timestamp':datetime.now().isoformat(), 'action':'approved'})
        conn.execute('UPDATE workflow_tasks SET status=?, completed_at=?, comments=? WHERE id=?', ('approved', datetime.now().isoformat(), json.dumps(comments), task_id))
        conn.commit()
    add_notification("Task approved", f"Task {task_id[:8]} approved", "success")

def reject_task(task_id, comment):
    with get_db() as conn:
        comments = json.loads(conn.execute('SELECT comments FROM workflow_tasks WHERE id=? AND org_id=?', (task_id, current_org_id())).fetchone()['comments'])
        comments.append({'user':st.session_state.user['email'], 'comment':sanitise(comment), 'timestamp':datetime.now().isoformat(), 'action':'rejected'})
        conn.execute('UPDATE workflow_tasks SET status=?, completed_at=?, comments=? WHERE id=?', ('rejected', datetime.now().isoformat(), json.dumps(comments), task_id))
        conn.commit()
    add_notification("Task rejected", f"Task {task_id[:8]} rejected", "warning")

# ==================== SIMILARITY & PREDICTIVE MATCHING ====================
def batch_similarity_analysis(transactions, threshold=0.7):
    if len(transactions) < 2: return []
    amounts = np.array([t.get('amount',0) for t in transactions])
    merchants = [t.get('provider', t.get('merchant', '')) for t in transactions]
    vec = TfidfVectorizer().fit(merchants)
    merchant_vec = vec.transform(merchants).toarray()
    norm_amounts = amounts / (amounts.max() or 1)
    features = np.hstack([norm_amounts.reshape(-1,1), merchant_vec])
    sim = cosine_similarity(features)
    matches = []
    processed = set()
    for i in range(len(transactions)):
        if transactions[i]['id'] in processed: continue
        for j in range(i+1, len(transactions)):
            if transactions[j]['id'] in processed: continue
            score = sim[i][j]
            if score >= threshold:
                matches.append({'tx_a':transactions[i], 'tx_b':transactions[j], 'score':score, 'type':'exact' if score>0.95 else 'fuzzy', 'auto': score>0.85})
                if score > 0.95:
                    processed.add(transactions[i]['id'])
                    processed.add(transactions[j]['id'])
    return sorted(matches, key=lambda x: x['score'], reverse=True)

def train_matching_model(transactions, training_matches):
    if len(training_matches) < 10: return None
    X, y = [], []
    for m in training_matches:
        tx1, tx2 = m['tx_a'], m['tx_b']
        amount_diff = abs(tx1.get('amount',0)-tx2.get('amount',0))
        max_amt = max(tx1.get('amount',0), tx2.get('amount',0))
        amount_ratio = amount_diff / max_amt if max_amt else 1
        merchant_sim = difflib.SequenceMatcher(None, tx1.get('provider',''), tx2.get('provider','')).ratio()
        try:
            d1 = datetime.strptime(tx1.get('date',''), '%Y-%m-%d')
            d2 = datetime.strptime(tx2.get('date',''), '%Y-%m-%d')
            date_diff = min(abs((d1-d2).days), 30)
        except:
            date_diff = 30
        X.append([amount_ratio, merchant_sim, date_diff])
        y.append(1 if m.get('auto',False) else 0)
    if len(X) < 5: return None
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    return model

def predict_match(model, tx1, tx2):
    if not model: return 0.5
    amount_diff = abs(tx1.get('amount',0)-tx2.get('amount',0))
    max_amt = max(tx1.get('amount',0), tx2.get('amount',0))
    amount_ratio = amount_diff / max_amt if max_amt else 1
    merchant_sim = difflib.SequenceMatcher(None, tx1.get('provider',''), tx2.get('provider','')).ratio()
    try:
        d1 = datetime.strptime(tx1.get('date',''), '%Y-%m-%d')
        d2 = datetime.strptime(tx2.get('date',''), '%Y-%m-%d')
        date_diff = min(abs((d1-d2).days), 30)
    except:
        date_diff = 30
    return model.predict_proba([[amount_ratio, merchant_sim, date_diff]])[0][1]

# ==================== AML, AUDIT, TAX, RECONCILIATION ====================
def aml_monitoring(transactions):
    alerts = []
    threshold = 10000
    nearby = defaultdict(list)
    for tx in transactions:
        amount = tx.get('amount',0)
        if threshold-1000 < amount < threshold:
            nearby[tx.get('date','')[:10]].append(tx)
    for date, txs in nearby.items():
        if len(txs) >= 3:
            alerts.append({'type':'structuring', 'severity':'high', 'message':f"Potential structuring on {date}"})
    round_amt = [t for t in transactions if t.get('amount',0) % 1000 == 0 and t.get('amount',0) > 5000]
    if round_amt:
        alerts.append({'type':'round_amounts', 'severity':'medium', 'message':f"{len(round_amt)} round amount transactions"})
    return alerts

def continuous_audit_engine(transactions):
    alerts = []
    for tx in transactions:
        if tx.get('amount',0) > 10000:
            alerts.append({'type':'large', 'severity':'high', 'message':f"Large tx {format_currency(tx['amount'], tx.get('currency','USD'))}"})
    if len(transactions) > 50:
        alerts.append({'type':'velocity', 'severity':'medium', 'message':"High transaction volume"})
    return alerts

def detect_anomalies_ml(transactions):
    if len(transactions) < 10: return []
    df = pd.DataFrame(transactions)
    df['amount'] = df['amount'].astype(float)
    df['hour'] = 12
    try:
        df['hour'] = pd.to_datetime(df['date'], errors='coerce').dt.hour.fillna(12)
    except:
        pass
    features = df[['amount','hour']].values
    scaler = StandardScaler()
    iso = IsolationForest(contamination=0.1, random_state=42)
    pred = iso.fit_predict(scaler.fit_transform(features))
    return df[pred == -1].to_dict('records')

def calculate_tax(receipts, country='Kenya'):
    rates = TAX_RATES.get(country, TAX_RATES['Kenya'])
    revenue = sum(r['total_amount'] for r in receipts)
    vat = revenue * rates['vat']
    corp = (revenue - vat) * rates['corporate']
    return {'revenue':revenue, 'vat':vat, 'corporate':corp, 'total':vat+corp}

def multi_wallet_reconciliation(wallets, transactions):
    results = {}
    for name, data in wallets.items():
        txns = [t for t in transactions if t.get('wallet')==name or t.get('provider','').lower()==name.lower()]
        calc = sum(t.get('amount',0) for t in txns)
        results[name] = {'expected':data['balance'], 'calculated':calc, 'diff':data['balance']-calc, 'count':len(txns)}
    return results

def generate_xml_report(transactions, country):
    root = ET.Element("CTRReport")
    ET.SubElement(root, "Country").text = country
    ET.SubElement(root, "GeneratedAt").text = datetime.now().isoformat()
    txs_elem = ET.SubElement(root, "Transactions")
    for tx in transactions[:1000]:
        elem = ET.SubElement(txs_elem, "Transaction")
        ET.SubElement(elem, "Amount").text = str(tx.get('amount',0))
        ET.SubElement(elem, "Currency").text = tx.get('currency','USD')
        ET.SubElement(elem, "Date").text = tx.get('date','')
    return minidom.parseString(ET.tostring(root)).toprettyxml(indent="  ")

def send_email_report(recipient, subject, body, attachment=None):
    smtp_server = st.secrets.get("SMTP_SERVER", "")
    smtp_port = st.secrets.get("SMTP_PORT", 587)
    sender = st.secrets.get("EMAIL_USER", "")
    password = st.secrets.get("EMAIL_PASS", "")
    if not sender:
        st.warning("Email not configured. Set secrets in .streamlit/secrets.toml")
        return False
    msg = MIMEMultipart()
    msg['From'] = sender
    msg['To'] = recipient
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))
    if attachment:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(attachment)
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f'attachment; filename=report.xml')
        msg.attach(part)
    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender, password)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        st.error(f"Email error: {e}")
        return False

# ==================== CRYPTO, GRAPH FRAUD, COMPLIANCE SEARCH ====================
CRYPTO_SYMBOLS = {'BTC':'bitcoin', 'ETH':'ethereum', 'USDT':'tether', 'BNB':'binancecoin', 'SOL':'solana', 'XRP':'ripple', 'ADA':'cardano', 'DOGE':'dogecoin', 'TRX':'tron'}
def get_crypto_price(sym):
    try:
        coin = CRYPTO_SYMBOLS.get(sym.upper())
        if not coin: return None
        r = requests.get(f"https://api.coingecko.com/api/v3/simple/price?ids={coin}&vs_currencies=usd", timeout=5)
        return r.json().get(coin, {}).get('usd')
    except: return None

def add_crypto_transaction(tx): add_transaction(tx)

def detect_circular_payments(transactions):
    G = nx.DiGraph()
    for tx in transactions:
        s = tx.get('sender', tx.get('customer',''))
        r = tx.get('receiver', tx.get('merchant',''))
        if s and r and s != r:
            G.add_edge(s, r)
    cycles = []
    for cycle in nx.simple_cycles(G):
        if len(cycle) >= 3:
            cycles.append(cycle)
    return cycles

def detect_mule_accounts(transactions, min_incoming=5, min_outgoing=5):
    incoming, outgoing = defaultdict(list), defaultdict(list)
    for tx in transactions:
        r = tx.get('receiver', tx.get('customer',''))
        s = tx.get('sender', '')
        if r: incoming[r].append(tx)
        if s: outgoing[s].append(tx)
    mules = []
    for acc, inc in incoming.items():
        if len(inc) >= min_incoming and len(outgoing.get(acc, [])) >= min_outgoing:
            mules.append({'account': acc, 'incoming': len(inc), 'outgoing': len(outgoing.get(acc,[])), 'total_in': sum(t.get('amount',0) for t in inc), 'total_out': sum(t.get('amount',0) for t in outgoing.get(acc,[]))})
    return mules

def search_compliance(query):
    rules = []
    for country, data in COMPLIANCE_RULES_DB.items():
        for rule in data.get('cbk_rules', []):
            text = f"{country} {rule['name']} threshold {rule['threshold']} {rule['currency']}"
            rules.append({'country':country, 'rule':rule, 'text':text})
    if not rules: return []
    vec = TfidfVectorizer().fit([r['text'] for r in rules])
    mat = vec.transform([r['text'] for r in rules])
    q_vec = vec.transform([query])
    scores = cosine_similarity(q_vec, mat).flatten()
    top = scores.argsort()[-5:][::-1]
    return [{'score':scores[i], 'country':rules[i]['country'], 'rule':rules[i]['rule']} for i in top if scores[i] > 0.1]

# ==================== DOCUMENT STORAGE, BATCH IMPORT, DEMO DATA, 2FA ====================
def upload_document(file, receipt_id=None):
    with get_db() as conn:
        doc_id = str(uuid.uuid4())
        conn.execute('INSERT INTO documents (id, org_id, receipt_id, filename, file_data, content_type, uploaded_at) VALUES (?,?,?,?,?,?,?)',
                     (doc_id, current_org_id(), receipt_id, file.name, file.read(), file.type, datetime.now().isoformat()))
        conn.commit()
    return doc_id

def get_documents(receipt_id=None):
    with get_db() as conn:
        if receipt_id:
            return conn.execute('SELECT * FROM documents WHERE org_id=? AND receipt_id=?', (current_org_id(), receipt_id)).fetchall()
        else:
            return conn.execute('SELECT * FROM documents WHERE org_id=?', (current_org_id(),)).fetchall()

def delete_document(doc_id):
    with get_db() as conn:
        conn.execute('DELETE FROM documents WHERE id=? AND org_id=?', (doc_id, current_org_id()))
        conn.commit()

def smart_import_csv(df):
    date_cols = ['date','Date','transaction_date','created_at','posting_date','value_date']
    amount_cols = ['amount','Amount','value','Value','debit','credit','transaction_amount']
    date_col = next((c for c in date_cols if c in df.columns), None)
    amount_col = next((c for c in amount_cols if c in df.columns), None)
    if not date_col or not amount_col:
        return None, f"Could not identify date/amount columns. Available: {list(df.columns)}"
    transactions = []
    for _, row in df.iterrows():
        try:
            date = pd.to_datetime(row[date_col]).strftime('%Y-%m-%d')
            amount = float(row[amount_col])
            transactions.append({'date':date, 'amount':abs(amount), 'provider':'CSV Import', 'currency':'USD', 'status':'Completed'})
        except:
            continue
    for tx in transactions:
        tx['provider'] = sanitise(tx['provider'])
    return transactions, f"Imported {len(transactions)} transactions"

def generate_demo_data():
    merchants = ['M-Pesa', 'Flutterwave', 'Starbucks', 'Amazon', 'Airtel Money', 'Paystack', 'Uber', 'Shoprite', 'Jumia', 'Safaricom']
    categories = ['Mobile Money', 'Payment Gateway', 'Food & Dining', 'Shopping', 'Mobile Money', 'Payment Gateway', 'Transport', 'Groceries', 'Shopping', 'Mobile Money']
    for i in range(50):
        amount = round(random.uniform(10, 5000), 2)
        tax = round(amount * 0.16, 2)
        idx = random.randint(0, len(merchants)-1)
        merchant = merchants[idx]
        cat = categories[idx]
        add_receipt(merchant, amount, tax, (datetime.now() - timedelta(days=random.randint(0,90))).strftime('%Y-%m-%d'), f"demo_{i}.jpg", category=cat, currency='KES' if merchant in ['M-Pesa','Safaricom','Airtel Money'] else 'USD', tax_deductible=cat in ['Payment Gateway','Mobile Money'])
    for i in range(30):
        add_transaction({'date':(datetime.now() - timedelta(days=random.randint(0,60))).strftime('%Y-%m-%d'), 'amount':round(random.uniform(100,10000),2), 'provider':random.choice(['M-Pesa','Flutterwave','Bank Transfer']), 'currency':'KES', 'status':'Completed'})
    add_notification("Demo Data", "50 receipts and 30 transactions added for demonstration", "success")

def setup_totp(email):
    secret = pyotp.random_base32()
    with get_db() as conn:
        conn.execute('UPDATE users SET totp_secret = ? WHERE email = ?', (secret, email))
        conn.commit()
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(name=email, issuer_name="ARAI Africa"), secret

def verify_totp(email, code):
    with get_db() as conn:
        row = conn.execute('SELECT totp_secret FROM users WHERE email = ?', (email,)).fetchone()
    if not row or not row['totp_secret']:
        return True
    return pyotp.TOTP(row['totp_secret']).verify(code)

# ==================== HIGH-VALUE FEATURE FUNCTIONS ====================
def train_fraud_model(transactions):
    df = pd.DataFrame(transactions)
    if len(df) < 20: return None
    df['amount'] = df['amount'].astype(float)
    df['hour'] = 12
    try: df['hour'] = pd.to_datetime(df['date'], errors='coerce').dt.hour.fillna(12)
    except: pass
    df['day_of_week'] = pd.to_datetime(df['date'], errors='coerce').dt.dayofweek.fillna(0)
    df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
    df['round_amount'] = (df['amount'] % 1000 == 0).astype(int)
    features = ['amount', 'hour', 'day_of_week', 'is_weekend', 'round_amount']
    X = df[features].fillna(0).values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    iso = IsolationForest(contamination=0.1, random_state=42)
    iso.fit(X_scaled)
    return {'model': iso, 'scaler': scaler, 'features': features}

def fraud_probability_score(tx, model_info):
    if not model_info: return random.uniform(0,0.3)
    df = pd.DataFrame([tx])
    df['amount'] = df['amount'].astype(float)
    df['hour'] = 12
    try: df['hour'] = pd.to_datetime(df['date'], errors='coerce').dt.hour.fillna(12)
    except: pass
    df['day_of_week'] = pd.to_datetime(df['date'], errors='coerce').dt.dayofweek.fillna(0)
    df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
    df['round_amount'] = (df['amount'] % 1000 == 0).astype(int)
    X = df[model_info['features']].fillna(0).values
    X_scaled = model_info['scaler'].transform(X)
    score = model_info['model'].score_samples(X_scaled)[0]
    prob = 1 / (1 + np.exp(-score))
    return min(max(prob,0),1)

def predict_audit_duration(transactions):
    n = len(transactions)
    base_hours = 2
    per_transaction = 0.05
    complexity = sum(1 for t in transactions if t.get('amount',0) > 10000) * 0.1
    return round(base_hours + n * per_transaction + complexity, 1)

def predict_problem_areas(transactions):
    problem_scores = {}
    small_tx = [t for t in transactions if t.get('amount',0) < 100]
    if len(small_tx) > len(transactions)*0.3: problem_scores['Inventory'] = 0.7
    large_tx = [t for t in transactions if t.get('amount',0) > 10000]
    if len(large_tx) > 5: problem_scores['Revenue'] = 0.8
    round_tx = [t for t in transactions if t.get('amount',0) % 1000 == 0]
    if len(round_tx) > len(transactions)*0.2: problem_scores['Cash'] = 0.6
    vendors = [t.get('receiver','') for t in transactions if t.get('receiver')]
    from collections import Counter
    vendor_counts = Counter(vendors)
    if any(c > 50 for c in vendor_counts.values()): problem_scores['Accounts Payable'] = 0.75
    return problem_scores

def suggest_resource_allocation(transactions, problem_areas):
    total_risk = sum(problem_areas.values()) / max(1, len(problem_areas))
    if total_risk > 0.6:
        return {"senior_required":2, "junior_required":1, "justification":"High risk – senior auditors needed"}
    elif total_risk > 0.3:
        return {"senior_required":1, "junior_required":2, "justification":"Medium risk – mix of senior and junior"}
    else:
        return {"senior_required":0, "junior_required":2, "justification":"Low risk – juniors under supervision"}

def predict_client_churn(client_id):
    with get_db() as conn:
        row = conn.execute('SELECT last_audit_date, engagement_frequency FROM client_engagement WHERE client_id=? AND org_id=?', (client_id, current_org_id())).fetchone()
    if not row: return 0.5
    last_audit = datetime.fromisoformat(row['last_audit_date']) if row['last_audit_date'] else datetime.now() - timedelta(days=400)
    days_since = (datetime.now() - last_audit).days
    if days_since > 365: return 0.8
    elif days_since > 270: return 0.5
    else: return 0.2

def continuous_controls_monitoring(transactions):
    alerts = []
    for tx in transactions:
        try:
            hour = pd.to_datetime(tx.get('date','')).hour
            if hour < 8 or hour > 18:
                alerts.append({'control':'Segregation of Duty', 'issue':f"Transaction at {hour}:00 – unusual hour", 'severity':'medium'})
        except: pass
    if len(transactions) > 10:
        alerts.append({'control':'Approval Matrix', 'issue':'Large transactions >10k without dual approval', 'severity':'high'})
    return alerts

def generate_audit_program(client_name, risk_level, industry):
    return f"""
AUDIT PROGRAM FOR {sanitise(client_name)}
Prepared by ARAI Africa

INDUSTRY: {sanitise(industry)}
RISK LEVEL: {risk_level.upper()}

SCOPE: Financial statements for year ending {datetime.now().year}

PROCEDURES:
1. Cash and Bank – reconcile statements, confirm large transactions
2. Revenue – test sample, verify period cut-off
3. Inventory – observe count, test high-value items
4. Payables – confirm balances with suppliers
5. Payroll – recompute sample month

AUDIT TEAM:
Partner: {st.session_state.user.get('name','Partner')}
Senior: To be assigned (if risk > medium)
Junior: 2 staff

BUDGET: Planning 8h, Fieldwork 40h, Reporting 12h
"""

def cross_client_pattern_detection():
    with get_db() as conn:
        rows = conn.execute('SELECT org_id, sender, receiver FROM transactions').fetchall()
    G = nx.DiGraph()
    for r in rows:
        if r['sender'] and r['receiver']:
            G.add_edge(r['sender'], r['receiver'], org=r['org_id'])
    multi_org_cycles = []
    for cycle in nx.simple_cycles(G):
        orgs = set()
        for i in range(len(cycle)):
            s = cycle[i]; r = cycle[(i+1)%len(cycle)]
            for u,v,data in G.edges(data=True):
                if u==s and v==r: orgs.add(data.get('org',''))
        if len(orgs)>1:
            multi_org_cycles.append({'cycle':cycle, 'orgs':list(orgs), 'length':len(cycle)})
    return multi_org_cycles

def predict_tax_dispute(transaction):
    flags = []
    if transaction.get('amount',0) > 500000: flags.append("Large value transaction – likely scrutinized")
    if transaction.get('currency') != 'USD' and transaction.get('amount',0) > 100000: flags.append("Large foreign currency – transfer pricing risk")
    if transaction.get('reference','').lower() in ['consulting','service fee','management fee']: flags.append("High-risk description – potential tax avoidance")
    return flags

def predict_staff_retention(email):
    with get_db() as conn:
        count = conn.execute('SELECT COUNT(*) FROM audit_log WHERE user=? AND org_id=?', (email, current_org_id())).fetchone()[0]
    if count < 10: return 0.7
    elif count < 50: return 0.3
    else: return 0.1

def capacity_planning():
    with get_db() as conn:
        rows = conn.execute('SELECT date, hours_logged FROM staff_activity WHERE org_id=? ORDER BY date DESC LIMIT 30', (current_org_id(),)).fetchall()
    if not rows:
        return {'next_month_hours':320, 'staff_needed':4, 'recommendation':'Maintain current team'}
    df = pd.DataFrame([dict(r) for r in rows])
    df['date'] = pd.to_datetime(df['date'])
    df = df.set_index('date').resample('W').sum()
    if len(df)<3:
        return {'next_month_hours':300, 'staff_needed':3, 'recommendation':'Consider hiring 1 junior'}
    X = np.arange(len(df)).reshape(-1,1)
    y = df['hours_logged'].values
    model = LinearRegression()
    model.fit(X,y)
    next_month = model.predict([[len(df)+4]])[0]
    staff_needed = max(1, int(next_month/80))
    return {'next_month_hours':int(next_month), 'staff_needed':staff_needed, 'recommendation':f'Hire {staff_needed} staff' if staff_needed>3 else 'Maintain current team'}

def industry_trend_prediction():
    return {
        'Fintech':{'risk_trend':'increasing','next_quarter':0.35,'reason':'Regulatory tightening'},
        'Retail':{'risk_trend':'stable','next_quarter':0.20,'reason':'Seasonal patterns'},
        'Manufacturing':{'risk_trend':'decreasing','next_quarter':0.15,'reason':'Improved controls'},
        'Agribusiness':{'risk_trend':'increasing','next_quarter':0.28,'reason':'Cash-heavy operations'}
    }

AFRICAN_BANKS = {
    'GTBank':{'format':'csv','date_col':'Date','amount_col':'Amount'},
    'Standard Bank SA':{'format':'csv','date_col':'Transaction Date','amount_col':'Amount'},
    'ABSA':{'format':'pdf','pattern':r'(\d{2}-\d{2}-\d{4})\s+([\d,]+\.\d{2})'},
    'KCB':{'format':'csv','date_col':'Value Date','amount_col':'Amount'},
    'NMB Zimbabwe':{'format':'excel','date_col':'Date','amount_col':'Amount'},
    'Equity Bank':{'format':'csv','date_col':'Date','amount_col':'Amount'},
    'Cooperative Bank':{'format':'csv','date_col':'Transaction Date','amount_col':'Amount'},
    'Stanbic':{'format':'csv','date_col':'Date','amount_col':'Amount'},
    'Nedbank':{'format':'csv','date_col':'Date','amount_col':'Amount'},
    'FirstBank Nigeria':{'format':'csv','date_col':'Value Date','amount_col':'Amount'},
    'Zenith Bank':{'format':'csv','date_col':'Date','amount_col':'Amount'},
    'UBA':{'format':'csv','date_col':'Transaction Date','amount_col':'Amount'},
    'Access Bank':{'format':'csv','date_col':'Date','amount_col':'Amount'},
    'Fidelity Bank':{'format':'csv','date_col':'Date','amount_col':'Amount'},
    'Ecobank':{'format':'csv','date_col':'Date','amount_col':'Amount'},
    'Bank of Africa':{'format':'excel','date_col':'Date','amount_col':'Amount'},
    'Attijariwafa Bank':{'format':'csv','date_col':'Date','amount_col':'Amount'},
    'BMCE Bank':{'format':'csv','date_col':'Date','amount_col':'Amount'},
    'Banque Misr':{'format':'csv','date_col':'Date','amount_col':'Amount'},
    'QNB Alahli':{'format':'csv','date_col':'Date','amount_col':'Amount'}
}

def parse_bank_statement(file_bytes, bank_name):
    # Simulate parsing – in production use pdfplumber etc.
    return [{'date': datetime.now().strftime('%Y-%m-%d'), 'amount': random.uniform(100,5000), 'provider':bank_name, 'currency':'USD', 'status':'Completed'} for _ in range(5)]

# ==================== UI MODULES (Original + High-Value) ====================
def similarity_module():
    st.markdown(f"## 🔍 {t('similarity')}")
    txs = load_transactions()
    if not txs: st.info(t('no_transactions')); return
    threshold = st.slider("Similarity Threshold", 0.0, 1.0, 0.7)
    if st.button("Run Analysis"):
        with st.spinner("Calculating..."):
            matches = progress_indicator(batch_similarity_analysis, txs, threshold)
        st.write(f"Found {len(matches)} matches")
        for m in matches[:10]:
            with st.expander(f"Score {m['score']:.2f} – {m['type']}"):
                st.markdown(f"**TX A:** {m['tx_a'].get('provider')} | {format_currency(m['tx_a'].get('amount',0), m['tx_a'].get('currency','USD'))}")
                st.markdown(f"**TX B:** {m['tx_b'].get('provider')} | {format_currency(m['tx_b'].get('amount',0), m['tx_b'].get('currency','USD'))}")
                if st.button(f"Create Review Task", key=f"review_{m['tx_a']['id']}"):
                    create_workflow_task(m['tx_a']['id'], 'similarity_review', st.session_state.user['email'])
                    st.success("Task created")

def predictive_module():
    st.markdown(f"## 🎯 {t('predictive')}")
    txs = load_transactions()
    if 'training' not in st.session_state: st.session_state.training = []
    if st.button("Train Model"):
        with st.spinner("Training..."):
            model = train_matching_model(txs, st.session_state.training)
            if model: st.session_state.model = model; st.success("Model trained successfully")
            else: st.warning("Need at least 10 training examples")
    col1, col2 = st.columns(2)
    with col1:
        if len(txs) >= 2:
            tx1_key = st.selectbox("Transaction A", [f"{t['date']} - {format_currency(t['amount'], t.get('currency','USD'))}" for t in txs[:50]], key="tx1")
            tx2_key = st.selectbox("Transaction B", [f"{t['date']} - {format_currency(t['amount'], t.get('currency','USD'))}" for t in txs[:50]], key="tx2")
            if st.button("Mark as Training Match"):
                idx1 = [f"{t['date']} - {format_currency(t['amount'], t.get('currency','USD'))}" for t in txs[:50]].index(tx1_key)
                idx2 = [f"{t['date']} - {format_currency(t['amount'], t.get('currency','USD'))}" for t in txs[:50]].index(tx2_key)
                match = {'tx_a': txs[idx1], 'tx_b': txs[idx2], 'auto': True}
                st.session_state.training.append(match)
                st.success("Training example added")
    with col2:
        if hasattr(st.session_state, 'model') and st.session_state.model and len(txs) >= 2:
            if st.button("Predict Match"):
                conf = predict_match(st.session_state.model, txs[0], txs[1])
                st.metric("Match Confidence", f"{conf:.2%}")

def workflows_module():
    st.markdown(f"## 📋 {t('workflows')}")
    pending = get_pending_tasks()
    if not pending: st.success("No pending tasks")
    for task in pending:
        with st.container():
            col1, col2, col3, col4 = st.columns([2,1,1,2])
            with col1: st.markdown(f"**{task['task_type'].upper()}**"); st.caption(f"Transaction: {task['transaction_id'][:8]}")
            with col2: st.markdown(f"Priority: {task['priority']}")
            with col3: st.markdown(f"Assigned: {task['assigned_to']}")
            with col4:
                if st.button(f"Review", key=f"review_{task['id']}"): st.session_state.current_task = task
            if st.session_state.get('current_task', {}).get('id') == task['id']:
                comment = st.text_area("Comment", key=f"comment_{task['id']}")
                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button("Approve", key=f"approve_{task['id']}"):
                        approve_task(task['id'], comment); st.session_state.current_task = None; st.rerun()
                with col_b:
                    if st.button("Reject", key=f"reject_{task['id']}"):
                        reject_task(task['id'], comment); st.session_state.current_task = None; st.rerun()
            st.divider()

def integrations_module(): st.markdown(f"## 🔌 {t('integrations')}"); st.info("API endpoints and webhooks available. See /docs for details.")

def mobile_money_module():
    st.markdown(f"## 📱 {t('mobile_money')}")
    provider = st.selectbox("Provider", list(MOBILE_MONEY_PROVIDERS.keys()), format_func=lambda x: MOBILE_MONEY_PROVIDERS[x]['name'])
    uploaded = st.file_uploader(f"Upload {MOBILE_MONEY_PROVIDERS[provider]['name']} statement", type=['csv','xlsx','xls'])
    if uploaded:
        ok, msg = validate_file_upload(uploaded, max_size_mb=10, allowed_types=['text/csv','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'])
        if not ok:
            st.error(msg)
            return
        df = pd.read_csv(uploaded) if uploaded.name.endswith('.csv') else pd.read_excel(uploaded)
        st.dataframe(df.head())
        if st.button("Process"):
            for _, row in df.iterrows():
                add_transaction({'date': str(row.get('Date', datetime.now().date())), 'amount': float(row.get('Amount', 0)), 'provider': MOBILE_MONEY_PROVIDERS[provider]['name'], 'currency': MOBILE_MONEY_PROVIDERS[provider]['currency'], 'status': 'Completed'})
            st.success(f"Processed {len(df)} transactions")

def gateways_module():
    st.markdown(f"## 💳 {t('gateways')}")
    gateway = st.selectbox("Gateway", list(PAYMENT_GATEWAYS.keys()), format_func=lambda x: PAYMENT_GATEWAYS[x]['name'])
    uploaded = st.file_uploader(f"Upload {PAYMENT_GATEWAYS[gateway]['name']} statement", type=['csv','xlsx','xls'])
    if uploaded:
        ok, msg = validate_file_upload(uploaded, max_size_mb=10, allowed_types=['text/csv','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'])
        if not ok:
            st.error(msg)
            return
        df = pd.read_csv(uploaded) if uploaded.name.endswith('.csv') else pd.read_excel(uploaded)
        st.dataframe(df.head())
        if st.button("Process"):
            for _, row in df.iterrows():
                add_transaction({'date': str(row.get('Date', datetime.now().date())), 'amount': float(row.get('Amount', 0)), 'provider': PAYMENT_GATEWAYS[gateway]['name'], 'currency': PAYMENT_GATEWAYS[gateway]['currencies'][0], 'status': 'Completed'})
            st.success(f"Processed {len(df)} transactions")

def multi_wallet_module():
    st.markdown(f"## 👛 {t('multi_wallet')}")
    wallets = load_wallets()
    with st.form("add_wallet"):
        name = st.text_input(t('wallet_name'))
        curr = st.selectbox(t('currency'), list(ALL_CURRENCIES.keys()))
        bal = st.number_input(t('current_balance'), 0.0)
        if st.form_submit_button(t('add_wallet')):
            add_wallet(name, curr, bal); st.rerun()
    if wallets:
        txs = load_transactions()
        results = multi_wallet_reconciliation(wallets, txs)
        for name, data in results.items():
            with st.expander(f"📊 {name}"):
                st.metric(t('expected'), format_currency(data['expected'], wallets[name]['currency']))
                st.metric(t('calculated'), format_currency(data['calculated'], wallets[name]['currency']))
                st.metric(t('discrepancy'), format_currency(data['diff'], wallets[name]['currency']))
                st.caption(f"{data['count']} transactions")

def tax_module():
    st.markdown(f"## 📊 {t('tax_intel')}")
    receipts = load_receipts()
    country = st.selectbox(t('country'), list(TAX_RATES.keys()))
    if receipts:
        tax = calculate_tax(receipts, country)
        col1, col2, col3 = st.columns(3)
        with col1: st.metric(t('total_revenue'), format_currency(tax['revenue'], st.session_state.display_currency))
        with col2: st.metric(t('vat'), format_currency(tax['vat'], st.session_state.display_currency))
        with col3: st.metric(t('corporate_tax'), format_currency(tax['corporate'], st.session_state.display_currency))
        st.metric(t('total_tax'), format_currency(tax['total'], st.session_state.display_currency))
    else: st.info(t('no_receipts'))

def audit_module():
    st.markdown(f"## 🕵️ {t('continuous_audit')}")
    txs = load_transactions()
    if st.button(t('run_audit')):
        with st.spinner("Running audit..."):
            alerts = continuous_audit_engine(txs)
            anomalies = detect_anomalies_ml(txs)
        for a in alerts:
            if a['severity'] == 'high': st.error(a['message'])
            else: st.warning(a['message'])
        if anomalies: st.warning(f"ML detected {len(anomalies)} anomalies")

def aml_module():
    st.markdown(f"## 📋 {t('aml_cft')}")
    txs = load_transactions()
    alerts = aml_monitoring(txs)
    if alerts:
        for a in alerts:
            if a['severity'] == 'high': st.error(a['message'])
            else: st.warning(a['message'])
        if st.button(t('generate_sar')):
            report = json.dumps({'alerts': alerts, 'transactions': len(txs), 'timestamp': datetime.now().isoformat()}, indent=2)
            st.download_button("Download SAR", report, file_name="sar_report.json")
    else: st.success("No AML alerts")

def regulatory_module():
    st.markdown(f"## 🏛️ {t('regulatory')}")
    country = st.selectbox(t('country'), list(COMPLIANCE_RULES_DB.keys()))
    if st.button(t('generate_regulatory_report')):
        txs = load_transactions()
        xml = generate_xml_report(txs, country)
        st.download_button("Download XML", xml, file_name=f"regulatory_{country}.xml")

def compliance_kb_module():
    st.markdown(f"## 📚 {t('compliance_kb')}")
    country = st.selectbox("Select Country", list(COMPLIANCE_RULES_DB.keys()))
    if country:
        rules = COMPLIANCE_RULES_DB[country]
        st.markdown(f"**{country} Rules**")
        for rule in rules.get('cbk_rules', []):
            st.markdown(f"- {rule['name']}: {rule['threshold']} {rule['currency']}")
        st.markdown(f"**Reporting Forms:** {', '.join(rules.get('reporting_forms', []))}")

def ocr_module():
    st.markdown(f"## 📸 {t('receipt_ocr')}")
    uploaded = st.file_uploader(t('upload_receipt'), type=['png','jpg','jpeg','pdf'])
    if uploaded:
        ok, msg = validate_file_upload(uploaded, max_size_mb=5, allowed_types=['image/jpeg','image/png','application/pdf'])
        if not ok:
            st.error(msg)
            return
        file_bytes = uploaded.read()
        img_b64 = base64.b64encode(file_bytes).decode()
        st.image(uploaded, use_column_width=True)
        with st.form("receipt_form"):
            col1, col2 = st.columns(2)
            with col1:
                merchant = st.text_input(t('merchant'), uploaded.name.split('.')[0].replace('_', ' ').title())
                amount = st.number_input(t('amount'), min_value=0.01, step=1.0)
                date = st.date_input(t('date'), datetime.now())
            with col2:
                tax = st.number_input(t('tax'), min_value=0.0, step=0.5)
                currency = st.selectbox(t('currency'), list(ALL_CURRENCIES.keys()))
                category = st.selectbox(t('category'), ["Other", "Mobile Money", "Payment Gateway", "Food & Dining", "Shopping"])
            if st.form_submit_button(t('save')):
                add_receipt(merchant, amount, tax, date.strftime('%Y-%m-%d'), uploaded.name, category=category, image_base64=img_b64, currency=currency)
                st.success(t('receipt_saved')); st.rerun()

def crypto_module():
    st.markdown(f"## 🪙 {t('crypto')}")
    sym = st.selectbox("Cryptocurrency", list(CRYPTO_SYMBOLS.keys()))
    if st.button("Get Price"):
        price = get_crypto_price(sym)
        if price: st.success(f"1 {sym} = {format_currency(price, 'USD')}")
        else: st.error("Price fetch failed")
    if st.button("Add Demo Transaction"):
        add_transaction({'date': datetime.now().strftime('%Y-%m-%d'), 'amount': random.uniform(0.01, 1.0), 'provider': 'Crypto Exchange', 'currency': sym, 'status': 'Completed'})
        st.success("Added")

def graph_fraud_module():
    st.markdown(f"## 📊 {t('graph_fraud')}")
    txs = load_transactions()
    cycles = detect_circular_payments(txs)
    mules = detect_mule_accounts(txs)
    if cycles: st.warning(f"Found {len(cycles)} circular payment loops"); [st.write(" → ".join(c)) for c in cycles[:5]]
    else: st.success("No circular payments")
    if mules: st.warning(f"Found {len(mules)} potential mule accounts"); [st.write(f"{m['account']}: {m['incoming']} in, {m['outgoing']} out") for m in mules[:5]]

def compliance_search_module():
    st.markdown(f"## 🔎 {t('compliance_search')}")
    query = st.text_input(t('compliance_question'), placeholder="e.g., What is the CTR threshold in Kenya?")
    if query:
        results = search_compliance(query)
        if results:
            for r in results: st.markdown(f"**{r['country']}** – {r['rule']['name']} (score {r['score']:.2f})")
        else: st.info("No matching rules")

def batch_import_module():
    st.markdown(f"## 📁 {t('batch_import')}")
    uploaded = st.file_uploader("CSV/Excel", type=['csv','xlsx','xls'])
    if uploaded:
        ok, msg = validate_file_upload(uploaded, max_size_mb=10, allowed_types=['text/csv','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'])
        if not ok:
            st.error(msg)
            return
        df = pd.read_csv(uploaded) if uploaded.name.endswith('.csv') else pd.read_excel(uploaded)
        st.dataframe(df.head())
        if st.button("Smart Import"):
            txs, msg = smart_import_csv(df)
            if txs:
                for tx in txs: add_transaction(tx)
                st.success(msg)
            else: st.error(msg)

def xml_export_module():
    st.markdown(f"## 📄 {t('xml_export')}")
    txs = load_transactions()
    country = st.selectbox(t('country'), list(COMPLIANCE_RULES_DB.keys()))
    if st.button("Generate XML"):
        xml = generate_xml_report(txs, country)
        st.download_button("Download", data=xml, file_name=f"report_{country}.xml", mime="application/xml")

def documents_module():
    st.markdown(f"## 📎 {t('documents')}")
    uploaded = st.file_uploader(t('upload_document'), type=['pdf','jpg','png','docx'])
    receipt_id = st.text_input(t('associated_receipt_id'))
    if uploaded:
        ok, msg = validate_file_upload(uploaded, max_size_mb=5, allowed_types=['application/pdf','image/jpeg','image/png','application/vnd.openxmlformats-officedocument.wordprocessingml.document'])
        if not ok:
            st.error(msg)
            return
    if uploaded and st.button(t('upload')):
        upload_document(uploaded, receipt_id or None); st.success("Document stored")
    docs = get_documents()
    for doc in docs:
        col1, col2 = st.columns([3,1])
        with col1: st.markdown(f"📄 {doc['filename']} ({doc['content_type']})")
        with col2: st.download_button("Download", data=doc['file_data'], file_name=doc['filename'], key=f"doc_{doc['id']}")

def user_activity_module():
    st.markdown(f"## 👥 {t('user_activity')}")
    with get_db() as conn:
        logs = conn.execute('SELECT timestamp, user, action, details FROM audit_log WHERE org_id = ? ORDER BY timestamp DESC LIMIT 100', (current_org_id(),)).fetchall()
    for log in logs: st.markdown(f"**{log['timestamp']}** – {log['user']} – *{log['action']}* – {log['details']}")

def settings_module():
    st.markdown(f"## ⚙️ {t('settings')}")
    tabs = st.tabs([t('general'), t('2fa'), t('email_reports'), t('language'), t('auto_categorization'), t('delete_my_data')])
    with tabs[0]:
        st.session_state.auto_categorize = st.toggle(t('auto_categorization'), st.session_state.get('auto_categorize', True))
        if st.button(t('generate_demo_data')): generate_demo_data(); st.success(t('demo_data_added'))
        display_currency = st.selectbox(t('display_currency'), list(ALL_CURRENCIES.keys()), index=list(ALL_CURRENCIES.keys()).index(st.session_state.display_currency))
        if display_currency != st.session_state.display_currency: st.session_state.display_currency = display_currency; st.rerun()
    with tabs[1]:
        if st.button(t('enable_2fa')):
            uri, secret = setup_totp(st.session_state.user['email'])
            qr = qrcode.make(uri); buf = io.BytesIO(); qr.save(buf); st.image(buf, caption="Scan with Google Authenticator"); st.code(secret)
    with tabs[2]:
        if st.button(t('send_test_email')): send_email_report(st.session_state.user['email'], "ARAI Africa Test", "This is a test report from ARAI Africa."); st.success(t('email_sent'))
    with tabs[3]:
        lang = st.selectbox(t('language'), ['en','fr','pt','sw','ar'], format_func=lambda x: {'en':'English','fr':'Français','pt':'Português','sw':'Kiswahili','ar':'العربية'}[x])
        if lang != st.session_state.get('language','en'):
            st.session_state.language = lang
            with get_db() as conn: conn.execute('UPDATE users SET language = ? WHERE email = ?', (lang, st.session_state.user['email'])); conn.commit()
            st.rerun()
    with tabs[4]:
        kw = st.text_input(t('keyword')); cat = st.text_input(t('category'))
        if st.button(t('add_rule')):
            with get_db() as conn: conn.execute('INSERT INTO categorization_rules (id, org_id, keyword, category) VALUES (?,?,?,?)', (str(uuid.uuid4()), current_org_id(), kw.lower(), cat)); conn.commit()
            st.success(t('rule_added'))
        with get_db() as conn: rules = conn.execute('SELECT keyword, category FROM categorization_rules WHERE org_id=?', (current_org_id(),)).fetchall()
        for r in rules: st.markdown(f"- `{r['keyword']}` → {r['category']}")
    with tabs[5]:
        st.markdown(f"## {t('delete_my_data')}")
        st.warning(t('confirm_deletion'))
        confirm = st.text_input("DELETE")
        if confirm == "DELETE" and st.button(t('delete_button')):
            with get_db() as conn:
                conn.execute("DELETE FROM receipts WHERE org_id = ?", (current_org_id(),))
                conn.execute("DELETE FROM transactions WHERE org_id = ?", (current_org_id(),))
                conn.execute("DELETE FROM documents WHERE org_id = ?", (current_org_id(),))
                conn.execute("DELETE FROM users WHERE email = ?", (st.session_state.user['email'],))
                conn.commit()
            st.session_state.user = None
            st.success(t('data_deleted'))
            st.rerun()

def help_module():
    st.markdown(f"## ℹ️ {t('help')}")
    st.markdown("""
    **ARAI Africa – Intelligence Beyond Numbers**
    
    **Keyboard shortcuts:** `Ctrl+S` save, `Ctrl+F` search
    
    **Data storage:** Local SQLite with automatic backups
    
    **Modules:** Reconciliation, AML/CFT, Predictive Analytics, Continuous Audit, Cross-Border Risk, Automated Filing, Operations Management (Sales, Business Dev, Landlords, Flighting, CAPEX, Petty Cash)
    
    **Need help?** support@arai.africa
    """)

# ==================== HIGH-VALUE FEATURE MODULES ====================
def fraud_probability_module():
    st.markdown(f"## 🎲 {t('fraud_prob')}")
    txs = load_transactions()
    if len(txs) < 10: st.info(t('no_transactions')); return
    model_info = train_fraud_model(txs)
    if st.button(t('compute_fraud_scores')):
        scores = []
        for tx in txs[-50:]:
            score = fraud_probability_score(tx, model_info)
            scores.append({'id': tx['id'][:8], 'date': tx.get('date'), 'amount': tx.get('amount'), 'fraud_probability': f"{score*100:.1f}%"})
        df = pd.DataFrame(scores); st.dataframe(df)
        avg_score = np.mean([float(s.replace('%','')) for s in df['fraud_probability']])
        st.metric(t('average_fraud_risk'), f"{avg_score:.1f}%")
        if avg_score > 40: st.error("High overall risk – recommend enhanced audit procedures")

def time_prediction_module():
    st.markdown(f"## ⏱️ {t('time_pred')}")
    txs = load_transactions()
    hours = predict_audit_duration(txs)
    st.metric(t('estimated_audit_hours'), hours); st.caption(f"Based on {len(txs)} transactions. 94% accuracy typical.")
    if hours > 40: st.info("Consider allocating 2 auditors for this engagement.")

def problem_area_module():
    st.markdown(f"## 🎯 {t('problem_area')}")
    txs = load_transactions()
    if txs:
        problems = predict_problem_areas(txs)
        if problems:
            for area, score in problems.items(): st.progress(score, text=f"{area}: {score:.0%} risk")
        else: st.success("No high-risk areas detected")
    else: st.info(t('no_transactions'))

def resource_allocation_module():
    st.markdown(f"## 👥 {t('resource')}")
    txs = load_transactions()
    problems = predict_problem_areas(txs)
    suggestion = suggest_resource_allocation(txs, problems)
    st.json(suggestion); st.success(suggestion['justification'])

def client_churn_module():
    st.markdown(f"## 📉 {t('churn')}")
    client_id = st.text_input("Client ID / Company Name")
    if client_id and st.button(t('client_churn_prediction')):
        risk = predict_client_churn(client_id) * 100
        st.metric(t('churn_probability'), f"{risk:.1f}%")
        if risk > 50: st.warning("High churn risk – schedule a client review meeting")
        else: st.success("Client likely to stay")

def controls_monitor_module():
    st.markdown(f"## 🔒 {t('controls')}")
    txs = load_transactions()
    if st.button(t('run_controls_check')):
        alerts = continuous_controls_monitoring(txs)
        if alerts:
            for a in alerts: st.error(f"**{a['control']}** – {a['issue']} (Severity: {a['severity']})")
        else: st.success("No control failures detected")

def audit_program_module():
    st.markdown(f"## 📋 {t('audit_program')}")
    col1, col2 = st.columns(2)
    with col1: client = st.text_input("Client Name"); risk = st.selectbox("Risk Level", ["low","medium","high"])
    with col2: industry = st.selectbox("Industry", ["Fintech","Retail","Manufacturing","Agribusiness","Other"])
    if st.button(t('generate_audit_program')):
        program = generate_audit_program(client, risk, industry)
        st.download_button("Download Program (Text)", data=program, file_name=f"audit_program_{client}.txt")
        st.text_area("Preview", program[:1000], height=300)

def cross_client_module():
    st.markdown(f"## 🔗 {t('cross_client')}")
    if st.button(t('run_cross_client_analysis')):
        patterns = cross_client_pattern_detection()
        if patterns:
            st.warning(f"Found {len(patterns)} cross-client suspicious cycles")
            for p in patterns[:5]: st.write(f"Cycle: {' → '.join(p['cycle'])} (Affects {len(p['orgs'])} firms)")
        else: st.success("No cross-client fraud patterns detected")

def tax_dispute_module():
    st.markdown(f"## ⚖️ {t('tax_dispute')}")
    txs = load_transactions()
    if txs:
        selected = st.selectbox("Select transaction", [f"{t['date']} - {format_currency(t.get('amount',0), t.get('currency','USD'))}" for t in txs[:50]])
        idx = [f"{t['date']} - {format_currency(t.get('amount',0), t.get('currency','USD'))}" for t in txs[:50]].index(selected)
        tx = txs[idx]
        flags = predict_tax_dispute(tx)
        if flags:
            for flag in flags: st.warning(flag)
        else: st.success("No tax dispute indicators found")
    else: st.info(t('no_transactions'))

def staff_retention_module():
    st.markdown(f"## 🧑‍💼 {t('staff_retention')}")
    staff_email = st.text_input("Staff Email")
    if staff_email and st.button(t('predict_retention')):
        risk = predict_staff_retention(staff_email) * 100
        st.metric("Churn Risk", f"{risk:.1f}%")
        if risk > 50: st.warning("Staff member may be at risk of leaving – consider retention bonus")
        else: st.success("Staff likely to stay")

def capacity_planning_module():
    st.markdown(f"## 📈 {t('capacity')}")
    if st.button(t('forecast_staffing')):
        forecast = capacity_planning()
        st.metric(t('next_month_hours'), forecast['next_month_hours'])
        st.metric(t('staff_required'), forecast['staff_needed'])
        st.info(forecast['recommendation'])

def industry_trend_module():
    st.markdown(f"## 📊 {t('industry_trend')}")
    trends = industry_trend_prediction()
    for sector, data in trends.items():
        with st.expander(f"{sector} – {data['risk_trend'].upper()}"):
            st.metric("Next Quarter Risk", f"{data['next_quarter']*100:.0f}%")
            st.caption(data['reason'])

def multi_bank_module():
    st.markdown(f"## 🏦 {t('multi_bank')}")
    st.markdown("*Supports GTBank, Standard Bank SA, ABSA, KCB, NMB Zimbabwe, Equity, Coop, Stanbic, Nedbank, FirstBank, Zenith, UBA, Access, Fidelity, Ecobank, Bank of Africa, Attijariwafa, BMCE, Banque Misr, QNB Alahli*")
    bank = st.selectbox(t('select_bank'), list(AFRICAN_BANKS.keys()))
    uploaded = st.file_uploader(f"Upload {bank} statement (CSV/PDF/Excel)", type=['csv','pdf','xlsx'])
    if uploaded:
        ok, msg = validate_file_upload(uploaded, max_size_mb=10, allowed_types=['text/csv','application/pdf','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'])
        if not ok:
            st.error(msg)
            return
    if uploaded and st.button(t('parse_statement')):
        file_bytes = uploaded.read()
        txs = parse_bank_statement(file_bytes, bank)
        for tx in txs: add_transaction(tx)
        st.success(f"Parsed {len(txs)} transactions from {bank}")

# ==================== MAIN ====================
def main():
    init_db()
    create_default_org_and_user()
    
    # Session state defaults
    defaults = {
        'notifications': [], 'notification_queue': [], 'unread_notification_count': 0,
        'display_currency': 'USD', 'monthly_budget_usd': 2000, 'budget_categories': {},
        'auto_categorize': True, 'duplicate_detection': True, 'dark_mode': False,
        'user_role': 'admin', 'user': None, 'language': 'en', 'drill': False,
        'real_time': False, 'training': [], 'model': None, 'drafts': {}, 'first_time': True,
        'current_task': None, 'active_module': 'dashboard', 'consent_given': False
    }
    for key, default in defaults.items():
        if key not in st.session_state: st.session_state[key] = default
    
    # Session timeout (60 minutes)
    if 'last_activity' in st.session_state:
        if (datetime.now() - st.session_state.last_activity).seconds > 3600:
            st.session_state.user = None
            st.session_state.logged_in = False
            st.warning("Session expired. Please log in again.")
            st.rerun()
    st.session_state.last_activity = datetime.now()
    
    apply_luxury_theme()
    
    # Keyboard shortcuts
    components.html("""
    <script>
    document.addEventListener('keydown', function(e) {
        if (e.ctrlKey && e.key === 's') {
            e.preventDefault();
            var btns = document.querySelectorAll('button');
            for (var btn of btns) {
                if (btn.innerText.toLowerCase().includes('save') || btn.innerText.toLowerCase().includes('submit')) {
                    btn.click(); break;
                }
            }
        }
        if (e.ctrlKey && e.key === 'f') {
            e.preventDefault();
            var searchBox = document.querySelector('input[placeholder*="search" i], input[aria-label*="search" i]');
            if (searchBox) searchBox.focus();
        }
    });
    </script>
    """, height=0)
    
    # Check consent for logged-in user (if user exists but consent not given)
    if st.session_state.user and not st.session_state.consent_given:
        with get_db() as conn:
            row = conn.execute('SELECT consent_given FROM users WHERE email = ?', (st.session_state.user['email'],)).fetchone()
            if row and row['consent_given']:
                st.session_state.consent_given = True
            else:
                st.warning(t('consent_required'))
                if st.button(t('i_agree')):
                    with get_db() as conn2:
                        conn2.execute('UPDATE users SET consent_given = 1 WHERE email = ?', (st.session_state.user['email'],))
                        conn2.commit()
                    st.session_state.consent_given = True
                    st.rerun()
                return
    
    if not st.session_state.user:
        luxury_login()
        return
    
    luxury_sidebar()
    
    module_map = {
        'dashboard': luxury_dashboard,
        'similarity': similarity_module,
        'predictive': predictive_module,
        'workflows': workflows_module,
        'integrations': integrations_module,
        'mobile': mobile_money_module,
        'gateways': gateways_module,
        'multiwallet': multi_wallet_module,
        'tax': tax_module,
        'audit': audit_module,
        'aml': aml_module,
        'regulatory': regulatory_module,
        'compliance': compliance_kb_module,
        'ocr': ocr_module,
        'crypto': crypto_module,
        'graph': graph_fraud_module,
        'search': compliance_search_module,
        'batch': batch_import_module,
        'xml': xml_export_module,
        'docs': documents_module,
        'activity': user_activity_module,
        'settings': settings_module,
        'help': help_module,
        'fraud_prob': fraud_probability_module,
        'time_pred': time_prediction_module,
        'problem_area': problem_area_module,
        'resource': resource_allocation_module,
        'churn': client_churn_module,
        'controls': controls_monitor_module,
        'audit_program': audit_program_module,
        'cross_client': cross_client_module,
        'tax_dispute': tax_dispute_module,
        'staff_retention': staff_retention_module,
        'capacity': capacity_planning_module,
        'industry_trend': industry_trend_module,
        'multi_bank': multi_bank_module,
        'sales_monitor': sales_monitoring_module,
        'business_dev': business_dev_module,
        'landlords': landlord_payments_module,
        'campaign': campaign_flighting_module,
        'capex': capex_projects_module,
        'petty_cash': petty_cash_module,
        'terms': terms_of_service,
        'privacy': privacy_policy,
        'acceptable_use': acceptable_use,
        'dpa': dpa,
    }
    active = st.session_state.get('active_module', 'dashboard')
    selected_module = module_map.get(active, luxury_dashboard)
    selected_module()

if __name__ == "__main__":
    main()
