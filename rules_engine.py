# rules_engine.py
import json
import re
import streamlit as st
from datetime import datetime
from typing import List, Dict, Any

RULES_FILE = "fraud_rules.json"
RULE_VERSIONS_FILE = "fraud_rules_versions.json"

def load_rules():
    try:
        with open(RULES_FILE, "r") as f:
            return json.load(f)
    except:
        return []

def save_rules(rules):
    # Save current rules
    with open(RULES_FILE, "w") as f:
        json.dump(rules, f, indent=2)
    # Save version (append timestamp)
    try:
        with open(RULE_VERSIONS_FILE, "r") as f:
            versions = json.load(f)
    except:
        versions = []
    versions.append({
        "timestamp": datetime.now().isoformat(),
        "rules": rules
    })
    # Keep only last 50 versions
    versions = versions[-50:]
    with open(RULE_VERSIONS_FILE, "w") as f:
        json.dump(versions, f, indent=2)

def evaluate_rule(rule: Dict, transaction: Dict) -> bool:
    """Evaluate a single rule against a transaction."""
    field_value = transaction.get(rule["field"])
    if field_value is None:
        return False
    op = rule["operator"]
    val = rule["value"]

    if op == ">":
        return float(field_value) > float(val)
    elif op == "<":
        return float(field_value) < float(val)
    elif op == "==":
        return str(field_value) == str(val)
    elif op == "contains":
        return str(val) in str(field_value)
    elif op == "regex":
        return bool(re.search(str(val), str(field_value)))
    elif op == "in_list":
        # val is a list of strings
        return str(field_value) in [str(v) for v in val]
    elif op == "between":
        # val is [min, max]
        try:
            min_val, max_val = float(val[0]), float(val[1])
            return min_val <= float(field_value) <= max_val
        except:
            return False
    return False

def check_transaction_against_rules(transaction: Dict, rules: List[Dict]) -> List[Dict]:
    """Return list of rules that triggered."""
    triggered = []
    for rule in rules:
        if evaluate_rule(rule, transaction):
            triggered.append(rule)
    return triggered

def test_rules_on_transactions(rules: List[Dict], transactions: List[Dict]) -> List[Dict]:
    """Test rules against a set of transactions. Returns list of transactions that triggered any rule."""
    results = []
    for tx in transactions:
        triggered = check_transaction_against_rules(tx, rules)
        if triggered:
            results.append({
                "transaction": tx,
                "triggered_rules": triggered
            })
    return results

def group_alerts_by_rule(alerts: List[Dict]) -> Dict[str, int]:
    """Group alerts by rule name (or rule text) to manage alert fatigue."""
    grouped = {}
    for alert in alerts:
        for rule in alert["triggered_rules"]:
            rule_key = f"{rule['field']} {rule['operator']} {rule['value']}"
            grouped[rule_key] = grouped.get(rule_key, 0) + 1
    return grouped

def rule_builder_ui():
    """Streamlit UI for rule builder with sandbox."""
    st.subheader("🛡️ Fraud Rule Builder")
    st.markdown("Create custom rules to flag suspicious transactions. Rules are evaluated in real time.")

    rules = load_rules()

    # Add new rule form
    with st.expander("➕ Add New Rule", expanded=False):
        with st.form("new_rule_form"):
            col1, col2, col3 = st.columns(3)
            with col1:
                field = st.selectbox("Field", ["amount", "sender", "receiver", "provider", "currency", "date", "reference"])
            with col2:
                operator = st.selectbox("Operator", [">", "<", "==", "contains", "regex", "in_list", "between"])
            with col3:
                if operator == "in_list":
                    value = st.text_area("Values (one per line)", help="Enter each value on a new line")
                    value = [v.strip() for v in value.splitlines() if v.strip()]
                elif operator == "between":
                    min_val = st.number_input("Min value", value=0.0)
                    max_val = st.number_input("Max value", value=10000.0)
                    value = [min_val, max_val]
                else:
                    value = st.text_input("Value")
            submitted = st.form_submit_button("Add Rule")
            if submitted:
                new_rule = {"field": field, "operator": operator, "value": value}
                rules.append(new_rule)
                save_rules(rules)
                st.success("Rule added successfully")
                st.rerun()

    # Display existing rules with delete buttons
    if rules:
        st.subheader("📋 Existing Rules")
        for i, rule in enumerate(rules):
            col1, col2 = st.columns([4, 1])
            with col1:
                st.markdown(f"**{rule['field']} {rule['operator']} {rule['value']}**")
            with col2:
                if st.button("🗑️ Delete", key=f"del_rule_{i}"):
                    rules.pop(i)
                    save_rules(rules)
                    st.rerun()

    # Rule testing sandbox
    st.subheader("🧪 Test Rules on Historical Data")
    col1, col2 = st.columns(2)
    with col1:
        lookback_days = st.number_input("Lookback days", min_value=1, max_value=90, value=30)
    with col2:
        if st.button("Run Test", use_container_width=True):
            from app import load_transactions
            txs = load_transactions()
            # Filter by date range
            from datetime import datetime, timedelta
            cutoff = datetime.now() - timedelta(days=lookback_days)
            filtered_txs = [tx for tx in txs if datetime.strptime(tx.get('date', '2000-01-01'), '%Y-%m-%d') >= cutoff]
            if not filtered_txs:
                st.warning("No transactions in selected date range")
            else:
                test_results = test_rules_on_transactions(rules, filtered_txs[:1000])
                if test_results:
                    grouped = group_alerts_by_rule(test_results)
                    st.warning(f"⚠️ {len(test_results)} transactions would have triggered rules")
                    st.markdown("**Grouped by rule:**")
                    for rule_key, count in grouped.items():
                        st.markdown(f"- `{rule_key}` → {count} times")
                    with st.expander("Show first 5 examples"):
                        for res in test_results[:5]:
                            st.json({
                                "transaction_id": res["transaction"].get("id"),
                                "triggered_rules": [f"{r['field']} {r['operator']} {r['value']}" for r in res["triggered_rules"]]
                            })
                else:
                    st.success("✅ No transactions triggered any rules")

    # Version history (optional)
    with st.expander("📜 Rule Version History"):
        try:
            with open(RULE_VERSIONS_FILE, "r") as f:
                versions = json.load(f)
            for v in versions[-5:]:
                st.caption(f"**{v['timestamp']}** – {len(v['rules'])} rules")
        except:
            st.info("No version history yet")
