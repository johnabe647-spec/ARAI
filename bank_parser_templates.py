# bank_parser_templates.py
import json
import streamlit as st
from pathlib import Path

TEMPLATES_DIR = Path("bank_templates")
TEMPLATES_DIR.mkdir(exist_ok=True)

def save_template(bank_name, mapping):
    with open(TEMPLATES_DIR / f"{bank_name}.json", "w") as f:
        json.dump(mapping, f)

def load_template(bank_name):
    try:
        with open(TEMPLATES_DIR / f"{bank_name}.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return None

def list_templates():
    return [p.stem for p in TEMPLATES_DIR.glob("*.json")]

def parse_with_template(uploaded_file, template):
    import pandas as pd
    if uploaded_file.name.endswith('.csv'):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file, engine='openpyxl')
    # rename columns according to template
    column_map = template.get("columns", {})
    df = df.rename(columns=column_map)
    # select relevant columns
    required = ["date", "amount", "description"]
    available = [c for c in required if c in df.columns]
    if not available:
        return None, "No required columns found after mapping"
    return df[available].to_dict('records'), "OK"

def template_ui():
    st.subheader("Custom Bank Statement Templates")
    templates = list_templates()
    if templates:
        selected = st.selectbox("Load existing template", templates)
        if selected:
            mapping = load_template(selected)
            st.json(mapping)
    with st.form("new_template"):
        bank_name = st.text_input("Bank name")
        st.markdown("Column mapping (original column name → standard name: date, amount, description)")
        col_map = st.text_area("JSON mapping", value='{"Transaction Date": "date", "Value": "amount", "Narration": "description"}')
        if st.form_submit_button("Save Template"):
            try:
                mapping = json.loads(col_map)
                save_template(bank_name, {"columns": mapping})
                st.success(f"Template saved for {bank_name}")
            except json.JSONDecodeError:
                st.error("Invalid JSON")
