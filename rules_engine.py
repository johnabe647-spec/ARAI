# rules_engine.py
import json
import streamlit as st

RULES_FILE = "fraud_rules.json"

def load_rules():
    try:
        with open(RULES_FILE, "r") as f:
            return json.load(f)
    except:
        return []

def save_rules(rules):
    with open(RULES_FILE, "w") as f:
        json.dump(rules, f, indent=2)

def evaluate_rule(rule, transaction):
    """rule = {"field": "amount", "operator": ">", "value": 10000}"""
    field_value = transaction.get(rule["field"])
    if field_value is None:
        return False
    op = rule["operator"]
    val = rule["value"]
    if op == ">":
        return field_value > val
    elif op == "<":
        return field_value < val
    elif op == "==":
        return field_value == val
    elif op == "contains":
        return val in str(field_value)
    return False

def check_transaction_against_rules(transaction, rules):
    triggered = []
    for rule in rules:
        if evaluate_rule(rule, transaction):
            triggered.append(rule)
    return triggered

def rule_builder_ui():
    st.subheader("Fraud Rule Builder")
    rules = load_rules()
    with st.form("new_rule"):
        col1, col2, col3 = st.columns(3)
        with col1:
            field = st.selectbox("Field", ["amount", "sender", "receiver", "provider", "currency"])
        with col2:
            operator = st.selectbox("Operator", [">", "<", "==", "contains"])
        with col3:
            value = st.text_input("Value")
        if st.form_submit_button("Add Rule"):
            rules.append({"field": field, "operator": operator, "value": value})
            save_rules(rules)
            st.success("Rule added")
    for i, rule in enumerate(rules):
        col1, col2 = st.columns([4,1])
        col1.write(f"{rule['field']} {rule['operator']} {rule['value']}")
        if col2.button("Delete", key=f"del_{i}"):
            rules.pop(i)
            save_rules(rules)
            st.rerun()
    return rules
