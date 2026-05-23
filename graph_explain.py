# graph_explain.py
import networkx as nx

def explain_circular_cycle(G, cycle_nodes):
    """
    Returns a human-readable explanation for a detected circular payment cycle.
    """
    if len(cycle_nodes) < 3:
        return "Short cycle – likely data error."
    edges = []
    for i in range(len(cycle_nodes)):
        u = cycle_nodes[i]
        v = cycle_nodes[(i+1) % len(cycle_nodes)]
        if G.has_edge(u, v):
            edges.append((u, v, G[u][v].get('amount', 'unknown')))
    explanation = f"Circular payment cycle detected among {len(cycle_nodes)} entities:\n"
    for u, v, amt in edges:
        explanation += f"  {u} → {v} (amount {amt})\n"
    explanation += "This pattern can indicate money laundering, round‑tripping, or test transactions. Investigate the original invoices."
    return explanation

def explain_mule_account(account, incoming_txs, outgoing_txs):
    total_in = sum(t.get('amount',0) for t in incoming_txs)
    total_out = sum(t.get('amount',0) for t in outgoing_txs)
    explanation = f"Account {account} received {len(incoming_txs)} transactions (total {total_in}) and sent {len(outgoing_txs)} transactions (total {total_out}). "
    if abs(total_in - total_out) < total_in * 0.1:
        explanation += "Inflow and outflow are nearly equal, suggesting pass‑through activity typical of a mule account."
    else:
        explanation += "Disproportionate flows – may be a legitimate business account."
    return explanation
