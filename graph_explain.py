# graph_explain.py
"""
Graph explainability module for Super ARAI.
Provides human-readable explanations for circular payment cycles and mule accounts.
"""

import networkx as nx

def explain_circular_cycle(G: nx.DiGraph, cycle_nodes: list) -> str:
    """
    Generate an explanation for a detected circular payment cycle.

    Args:
        G: NetworkX DiGraph containing transactions with 'amount' edge attribute.
        cycle_nodes: List of node IDs in the cycle order.

    Returns:
        String explanation.
    """
    if len(cycle_nodes) < 3:
        return "Short cycle (less than 3 nodes) – likely a data error or test pattern."

    # Gather edges with amounts
    edges = []
    total_amount = 0
    for i in range(len(cycle_nodes)):
        u = cycle_nodes[i]
        v = cycle_nodes[(i + 1) % len(cycle_nodes)]
        if G.has_edge(u, v):
            amount = G[u][v].get('amount', 'unknown')
            if amount != 'unknown':
                total_amount += amount
            edges.append((u, v, amount))

    if not edges:
        return "Cycle detected but no transaction data available for explanation."

    explanation = f"🔁 **Circular payment cycle** detected among {len(cycle_nodes)} entities:\n\n"
    for u, v, amt in edges:
        explanation += f"  • {u} → {v} (amount: {amt})\n"
    explanation += f"\n**Total amount cycled:** {total_amount}\n\n"
    explanation += "**Why this matters:** Circular payments can indicate money laundering, round‑tripping to inflate revenue, or test transactions. "
    explanation += "Investigate the original invoices and confirm whether these transactions are legitimate business flows or attempts to disguise fund movements."

    return explanation


def explain_mule_account(account: str, incoming_txs: list, outgoing_txs: list) -> str:
    """
    Generate an explanation for a potential mule account.

    Args:
        account: Account identifier (e.g., account number, customer ID).
        incoming_txs: List of transaction dicts where this account is receiver.
        outgoing_txs: List of transaction dicts where this account is sender.

    Returns:
        String explanation.
    """
    total_in = sum(tx.get('amount', 0) for tx in incoming_txs)
    total_out = sum(tx.get('amount', 0) for tx in outgoing_txs)
    in_count = len(incoming_txs)
    out_count = len(outgoing_txs)

    explanation = f"🐟 **Potential mule account:** `{account}`\n\n"
    explanation += f"**Incoming:** {in_count} transaction(s) totalling {total_in:.2f}\n"
    explanation += f"**Outgoing:** {out_count} transaction(s) totalling {total_out:.2f}\n\n"

    if in_count > 0 and out_count > 0 and abs(total_in - total_out) < total_in * 0.1:
        explanation += "⚠️ **Pattern:** Incoming and outgoing amounts are nearly equal. "
        explanation += "This suggests pass‑through activity, where funds are quickly forwarded – a classic mule behaviour.\n\n"
        explanation += "Investigate whether this account belongs to a legitimate payment processor or aggregator. "
        explanation += "If not, it may be part of a money‑muling scheme."

    elif total_in > 0 and total_out == 0:
        explanation += "ℹ️ **Pattern:** Funds are received but not yet sent out. This could be a temporary holding point. "
        explanation += "Monitor for future outflows."

    elif total_out > total_in * 1.5:
        explanation += "⚠️ **Pattern:** Outgoing funds significantly exceed incoming funds. "
        explanation += "This may indicate that the account is sending funds that were not received through this tracked system – possible off‑book funding."

    else:
        explanation += "The flow is not strongly indicative of mule activity, but the volume or frequency may still warrant manual review."

    return explanation
