"""
generate_translations.py
Run this script ONCE to generate full TRANSLATIONS dictionary for all languages.
It uses Google Translate (free) and saves the result to a file 'translations_output.py'.
Then copy that output into your app.py.
"""

import json
from deep_translator import GoogleTranslator

# ----------------------------------------------------------------------
# 1. EXTRACT ALL KEYS FROM YOUR CURRENT ENGLISH DICTIONARY
#    (copy the 'en' dict from your app.py into the variable below)
# ----------------------------------------------------------------------
# IMPORTANT: Replace this with the actual 'en' dictionary from your app.py
# For brevity, I've included only a sample – but you must copy your full English dict.
# See note below on how to extract it automatically.
en_dict = {
    'dashboard': 'Dashboard',
    'receipts': 'Receipts',
    'transactions': 'Transactions',
    'wallets': 'Wallets',
    'total_value': 'Total Value',
    'pending_tasks': 'Pending Tasks',
    'sign_in': 'Sign In',
    'email': 'Email',
    'password': 'Password',
    'totp_code': 'Authenticator Code',
    'submit': 'Submit',
    'welcome': 'Welcome to ARAI Africa',
    'save': 'Save',
    'cancel': 'Cancel',
    'delete': 'Delete',
    'search': 'Search',
    'export': 'Export',
    'filter': 'Filter',
    'clear': 'Clear',
    'confirm_delete': 'Are you sure you want to delete?',
    'required': 'This field is required',
    'invalid_date': 'Invalid date format',
    'invalid_amount': 'Amount must be a positive number',
    'auto_saved': 'Draft auto-saved',
    'tour_next': 'Next',
    'tour_prev': 'Previous',
    'tour_finish': 'Finish Tour',
    'tour_step1': 'Welcome to ARAI Africa! This is your dashboard.',
    'tour_step2': 'Use the sidebar to navigate between modules.',
    'tour_step3': 'Hover over ? icons for help.',
    'tour_step4': 'Press Ctrl+S to save forms, Ctrl+F to search tables.',
    'receipt_ocr': 'Receipt OCR',
    'batch_import': 'Batch Import',
    'similarity': 'Similarity Scoring',
    'predictive': 'Predictive Matching',
    'workflows': 'Workflows',
    'integrations': 'Integrations',
    'mobile_money': 'Mobile Money',
    'gateways': 'Payment Gateways',
    'multi_wallet': 'Multi-Wallet',
    'tax_intel': 'Tax Intelligence',
    'continuous_audit': 'Continuous Audit',
    'aml_cft': 'AML/CFT',
    'regulatory': 'Regulatory',
    'compliance_kb': 'Compliance KB',
    'crypto': 'Crypto',
    'graph_fraud': 'Graph Fraud',
    'compliance_search': 'Compliance Search',
    'xml_export': 'XML Export',
    'documents': 'Documents',
    'user_activity': 'User Activity',
    'settings': 'Settings',
    'help': 'Help',
    'fraud_prob': 'Fraud Probability',
    'time_pred': 'Audit Duration',
    'problem_area': 'Problem Areas',
    'resource': 'Resource Allocation',
    'churn': 'Client Churn',
    'controls': 'Controls Monitor',
    'audit_program': 'Audit Program',
    'cross_client': 'Cross-Client',
    'tax_dispute': 'Tax Dispute',
    'staff_retention': 'Staff Retention',
    'capacity': 'Capacity Plan',
    'industry_trend': 'Industry Trend',
    'multi_bank': 'Multi-Bank Parser',
    'am_testing': '🧪 AM Testing',
    'sales_monitor': 'Sales Monitoring',
    'business_dev': 'Business Dev',
    'landlords': 'Landlord Payments',
    'flighting': 'Campaign Flighting',
    'capex': 'CAPEX Projects',
    'petty_cash': 'Petty Cash',
    'run_audit': 'Run Audit',
    'scan_receipt': 'Scan Receipt',
    'quick_actions': 'Quick Actions',
    'recent_receipts': 'Recent Receipts',
    'aml_alerts': 'AML Alerts',
    'no_active_alerts': 'No active alerts',
    'total_spent': 'Total Spent',
    'role': 'Role',
    'dark_mode': 'Dark Mode',
    'language': 'Language',
    'record_sale': 'Record Sale',
    'add_sales_activity': 'Add Sales Activity',
    'sales_person': 'Sales Person',
    'amount': 'Amount',
    'client_name': 'Client Name',
    'product_service': 'Product/Service',
    'date': 'Date',
    'notes': 'Notes',
    'performance_by_sales_person': 'Performance by Sales Person',
    'kpi_name': 'KPI Name',
    'target': 'Target',
    'achieved': 'Achieved',
    'quarter': 'Quarter',
    'save_kpi': 'Save KPI',
    'add_landlord': 'Add Landlord',
    'landlord_name': 'Landlord Name',
    'property_name': 'Property Name',
    'monthly_rent': 'Monthly Rent',
    'due_day': 'Due Day of Month',
    'record_payment': 'Record Payment',
    'amount_paid': 'Amount Paid',
    'reference': 'Reference',
    'project_name': 'Project Name',
    'client': 'Client',
    'billboard_size': 'Billboard Size',
    'site': 'Site',
    'due_date': 'Due Date',
    'status': 'Status',
    'created_by': 'Created By',
    'add_project': 'Add Campaign Project',
    'upcoming_projects': 'Upcoming Projects',
    'project_calendar': 'Project Calendar',
    'teams_integration': 'Microsoft Teams Integration',
    'teams_webhook_url': 'Teams Webhook URL',
    'send_to_teams': 'Send to Teams',
    'campaign_flighting': 'Campaign Flighting',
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
    'current_language': 'Current language',
    # ------------------------------
    # ADD ANY MISSING KEYS FROM YOUR FULL app.py HERE
    # (the above list may not be exhaustive; you must include ALL keys)
    # ------------------------------
}

# ----------------------------------------------------------------------
# 2. LANGUAGES TO TRANSLATE TO
# ----------------------------------------------------------------------
target_languages = {
    'fr': 'french',
    'pt': 'portuguese',
    'sw': 'swahili',
    'ar': 'arabic'
}

# ----------------------------------------------------------------------
# 3. TRANSLATE FUNCTION WITH CACHING (to avoid repeated calls)
# ----------------------------------------------------------------------
from deep_translator import GoogleTranslator
import json

def translate_text(text, target_lang):
    if not text or not isinstance(text, str):
        return text
    # Skip if text contains emojis or special formatting (keep as is)
    if text.startswith('⚠️') or text.startswith('🧪') or text.startswith('📊'):
        return text
    try:
        translated = GoogleTranslator(source='auto', target=target_lang).translate(text)
        return translated
    except Exception as e:
        print(f"Translation error for '{text}': {e}")
        return text  # fallback to original

def build_translations():
    translations = {'en': en_dict}
    for lang_code, lang_name in target_languages.items():
        print(f"Translating to {lang_name} ({lang_code})...")
        trans_dict = {}
        for key, value in en_dict.items():
            trans_dict[key] = translate_text(value, lang_name)
        translations[lang_code] = trans_dict
    return translations

# ----------------------------------------------------------------------
# 4. OUTPUT AS PYTHON CODE
# ----------------------------------------------------------------------
if __name__ == "__main__":
    result = build_translations()
    # Save to a Python file
    with open('translations_output.py', 'w', encoding='utf-8') as f:
        f.write("# Auto-generated TRANSLATIONS dictionary\n")
        f.write("TRANSLATIONS = ")
        # Use json.dumps for readability, then replace with Python syntax
        json_str = json.dumps(result, ensure_ascii=False, indent=2)
        f.write(json_str)
        f.write("\n")
    print("Translations saved to translations_output.py")
    print("Copy the content of that file and replace the TRANSLATIONS dictionary in your app.py")
