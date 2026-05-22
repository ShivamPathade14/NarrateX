"""
Transaction Network Graph
Visualises suspicious money flow between accounts using NetworkX + Plotly.
Light banking theme — matches the enterprise UI redesign.
"""
from __future__ import annotations
from typing import List, Dict, Optional
import plotly.graph_objects as go
import networkx as nx
import math

HIGH_RISK = {"KY", "PA", "AE", "RU", "NG", "IR", "KP"}

TYPOLOGY_COLORS = {
    "structuring":       "#DC2626",
    "rapid_aggregation": "#D97706",
    "layering":          "#7C3AED",
    "clean":             "#059669",
}

NODE_COLORS = {
    "primary":    "#DC2626",
    "suspicious": "#D97706",
    "high_risk":  "#7C3AED",
    "normal":     "#1A4F9C",
}

# Light theme palette
BG_COLOR      = "rgba(0,0,0,0)"   # transparent — Streamlit card shows through
PLOT_BG       = "#F4F7FB"
GRID_COLOR    = "#E8EFF9"
FONT_COLOR    = "#4A5D7E"
LEGEND_BG     = "rgba(255,255,255,0.92)"
LEGEND_BORDER = "#D1DCF0"
ANNOT_BG      = "rgba(255,255,255,0.82)"
NODE_LINE     = "#FFFFFF"


def build_network_graph(
    alert: Dict,
    all_transactions: List[Dict],
    title: str = "Suspicious Transaction Network",
) -> go.Figure:
    """
    Build an interactive Plotly network graph for a given alert.
    Nodes = accounts, Edges = transactions coloured by typology.
    """
    G = nx.DiGraph()

    # Collect relevant transactions
    relevant_tx_ids = set()
    for m in alert.get("matches", []):
        relevant_tx_ids.update(m.transaction_ids)

    relevant_txs = [t for t in all_transactions if t["tx_id"] in relevant_tx_ids]
    if not relevant_txs:
        # Fallback: use all transactions for this account
        primary = alert["primary_account"]
        relevant_txs = [
            t for t in all_transactions
            if t["sender_account"] == primary or t["receiver_account"] == primary
        ][:30]

    # Build account metadata
    account_meta: Dict[str, Dict] = {}
    for tx in relevant_txs:
        for acc, country, name in [
            (tx["sender_account"],   tx.get("sender_country", ""),   tx.get("sender_name", "")),
            (tx["receiver_account"], tx.get("receiver_country", ""), tx.get("receiver_name", "")),
        ]:
            if acc not in account_meta:
                account_meta[acc] = {"country": country, "name": name,
                                     "total_in": 0.0, "total_out": 0.0}

    # Determine node types
    primary_acc = alert["primary_account"]
    suspicious_accounts = set()
    for m in alert.get("matches", []):
        suspicious_accounts.update(m.affected_accounts)

    # Add nodes
    for acc, meta in account_meta.items():
        G.add_node(acc, **meta)

    # Add edges (one per tx, coloured by typology)
    typology_map: Dict[str, str] = {}
    for m in alert.get("matches", []):
        for tid in m.transaction_ids:
            typology_map[tid] = m.typology

    for tx in relevant_txs:
        typology = typology_map.get(tx["tx_id"], "clean")
        G.add_edge(
            tx["sender_account"],
            tx["receiver_account"],
            amount=tx["amount"],
            typology=typology,
            tx_id=tx["tx_id"][:8],
            timestamp=tx["timestamp"][:16],
        )
        if tx["sender_account"] in account_meta:
            account_meta[tx["sender_account"]]["total_out"] += tx["amount"]
        if tx["receiver_account"] in account_meta:
            account_meta[tx["receiver_account"]]["total_in"] += tx["amount"]

    # Layout
    if len(G.nodes) <= 2:
        pos = nx.spring_layout(G, seed=42, k=2)
    else:
        try:
            pos = nx.kamada_kawai_layout(G)
        except Exception:
            pos = nx.spring_layout(G, seed=42, k=1.5)

    # ── Edge traces (one per typology for legend) ──────────────────────────
    edge_traces = {}
    annotation_list = []

    for u, v, data in G.edges(data=True):
        typology = data.get("typology", "clean")
        color = TYPOLOGY_COLORS.get(typology, "#4A5D7E")
        x0, y0 = pos[u]
        x1, y1 = pos[v]

        if typology not in edge_traces:
            edge_traces[typology] = {
                "x": [], "y": [],
                "color": color,
                "label": typology.replace("_", " ").title(),
            }

        # Curved arrow: add midpoint offset
        mx = (x0 + x1) / 2 + (y1 - y0) * 0.15
        my = (y0 + y1) / 2 + (x0 - x1) * 0.15

        edge_traces[typology]["x"] += [x0, mx, x1, None]
        edge_traces[typology]["y"] += [y0, my, y1, None]

        # Annotation: amount label at midpoint
        annotation_list.append(dict(
            x=mx, y=my,
            text=f"${data['amount']:,.0f}",
            showarrow=False,
            font=dict(size=9, color=color, family="DM Sans"),
            bgcolor=ANNOT_BG,
            bordercolor=color,
            borderwidth=1,
            borderpad=3,
            opacity=0.9,
        ))

    plotly_edge_traces = []
    for typology, ed in edge_traces.items():
        plotly_edge_traces.append(go.Scatter(
            x=ed["x"], y=ed["y"],
            mode="lines",
            line=dict(width=2.5, color=ed["color"]),
            name=ed["label"],
            hoverinfo="none",
            legendgroup=typology,
            opacity=0.85,
        ))

    # ── Node trace ──────────────────────────────────────────────────────────
    node_x, node_y, node_colors, node_sizes = [], [], [], []
    node_text, node_hover = [], []
    node_line_colors = []

    for node in G.nodes():
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        meta = account_meta.get(node, {})
        country = meta.get("country", "")

        if node == primary_acc:
            color = NODE_COLORS["primary"]
            size = 30
        elif country in HIGH_RISK:
            color = NODE_COLORS["high_risk"]
            size = 24
        elif node in suspicious_accounts:
            color = NODE_COLORS["suspicious"]
            size = 22
        else:
            color = NODE_COLORS["normal"]
            size = 16

        node_colors.append(color)
        node_sizes.append(size)
        node_line_colors.append(NODE_LINE)
        node_text.append(node[:8])
        node_hover.append(
            f"<b>{node}</b><br>"
            f"Name: {meta.get('name', 'Unknown')}<br>"
            f"Country: {country or 'N/A'}<br>"
            f"Total In:  ${meta.get('total_in', 0):,.2f}<br>"
            f"Total Out: ${meta.get('total_out', 0):,.2f}"
        )

    node_trace = go.Scatter(
        x=node_x, y=node_y,
        mode="markers+text",
        marker=dict(
            size=node_sizes,
            color=node_colors,
            line=dict(width=2.5, color=node_line_colors),
            symbol="circle",
        ),
        text=node_text,
        textposition="bottom center",
        textfont=dict(size=10, color=FONT_COLOR, family="JetBrains Mono"),
        hovertext=node_hover,
        hoverinfo="text",
        name="Accounts",
    )

    # ── Assemble figure ─────────────────────────────────────────────────────
    fig = go.Figure(
        data=plotly_edge_traces + [node_trace],
        layout=go.Layout(
            title=dict(
                text=title,
                font=dict(size=14, color="#0F1D36", family="DM Sans"),
                x=0.01,
            ),
            paper_bgcolor=BG_COLOR,
            plot_bgcolor=PLOT_BG,
            showlegend=True,
            legend=dict(
                bgcolor=LEGEND_BG,
                bordercolor=LEGEND_BORDER,
                borderwidth=1,
                font=dict(color=FONT_COLOR, size=12, family="DM Sans"),
            ),
            margin=dict(l=20, r=20, t=50, b=20),
            xaxis=dict(
                showgrid=False, zeroline=False, showticklabels=False,
                showline=False,
            ),
            yaxis=dict(
                showgrid=False, zeroline=False, showticklabels=False,
                showline=False,
            ),
            hovermode="closest",
            annotations=annotation_list,
        ),
    )

    # Arrow annotations for directionality
    for u, v, data in G.edges(data=True):
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        color = TYPOLOGY_COLORS.get(data.get("typology", "clean"), "#4A5D7E")
        dx, dy = x1 - x0, y1 - y0
        dist = math.sqrt(dx**2 + dy**2) or 1
        offset = 0.08
        ax = x1 - dx / dist * offset
        ay = y1 - dy / dist * offset
        fig.add_annotation(
            x=x1, y=y1, ax=ax, ay=ay,
            xref="x", yref="y", axref="x", ayref="y",
            showarrow=True,
            arrowhead=2, arrowsize=1.2, arrowwidth=1.8,
            arrowcolor=color,
        )

    return fig


def build_global_network(all_transactions: List[Dict],
                         flagged_only: bool = True) -> go.Figure:
    """Full overview network for all flagged transactions."""
    txs = [t for t in all_transactions if t.get("flagged") == 1] if flagged_only else all_transactions
    fake_alert = {
        "primary_account": "",
        "matches": [],
    }
    from backend.rules.rule_engine import RuleMatch
    typology_groups: Dict[str, List] = {}
    for t in txs:
        typ = t.get("typology") or "clean"
        typology_groups.setdefault(typ, []).append(t["tx_id"])

    matches = []
    for typ, ids in typology_groups.items():
        matches.append(RuleMatch(
            rule_id=f"GLOBAL-{typ[:3].upper()}",
            typology=typ,
            description="",
            severity="HIGH",
            affected_accounts=[],
            transaction_ids=ids,
            evidence=[],
            timestamps=[],
            total_amount=sum(t["amount"] for t in txs if t.get("typology") == typ),
        ))

    if txs:
        fake_alert["primary_account"] = txs[0]["sender_account"]
        fake_alert["matches"] = matches

    return build_network_graph(fake_alert, txs, title="Global Suspicious Transaction Network")
