"""
SAR Narrative Reconstruction Engine — Streamlit Dashboard
Clean light-blue / white banking UI.
"""
import streamlit as st
import sys, os, time
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from backend.orchestrator import InvestigationEngine
from frontend.network_graph import build_network_graph, build_global_network

st.set_page_config(
    page_title="SAR Engine | AML Intelligence",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"], .stApp {
    font-family: 'Inter', sans-serif !important;
    background-color: #F0F4FA !important;
}
.block-container { padding: 2rem 2.5rem 3rem !important; max-width: 1400px; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background-color: #1B3A6B !important;
    border-right: none !important;
}
[data-testid="stSidebar"] * { color: #CBD8EF !important; }
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3, [data-testid="stSidebar"] strong { color: #FFFFFF !important; }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,0.12) !important; }

[data-testid="stSidebar"] .stButton > button {
    background: rgba(255,255,255,0.08) !important;
    color: #CBD8EF !important;
    border: 1px solid rgba(255,255,255,0.15) !important;
    border-radius: 6px !important;
    font-size: 12px !important;
    text-align: left !important;
    font-weight: 400 !important;
    box-shadow: none !important;
    width: 100% !important;
    margin-bottom: 3px;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(255,255,255,0.16) !important;
    color: #FFFFFF !important;
    transform: none !important;
    border-color: rgba(255,255,255,0.3) !important;
}

/* ── Main buttons ── */
.stButton > button {
    background: #1B4FBB !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 6px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    padding: 0.45rem 1.1rem !important;
    transition: background 0.15s ease !important;
    box-shadow: 0 1px 3px rgba(27,79,187,0.3) !important;
}
.stButton > button:hover {
    background: #1541A0 !important;
    transform: none !important;
    box-shadow: 0 2px 6px rgba(27,79,187,0.35) !important;
}

/* ── Download button ── */
[data-testid="stDownloadButton"] > button {
    background: #FFFFFF !important;
    color: #1B4FBB !important;
    border: 1.5px solid #1B4FBB !important;
    font-weight: 600 !important;
}
[data-testid="stDownloadButton"] > button:hover {
    background: #EEF3FB !important;
    transform: none !important;
}

/* ── Metric cards ── */
[data-testid="metric-container"] {
    background: #FFFFFF !important;
    border: 1px solid #D6E0F0 !important;
    border-radius: 8px !important;
    padding: 16px 20px !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06) !important;
}
[data-testid="stMetricValue"] {
    color: #1B3A6B !important;
    font-size: 1.6rem !important;
    font-weight: 700 !important;
}
[data-testid="stMetricLabel"] {
    color: #6B80A0 !important;
    font-size: 11px !important;
    font-weight: 600 !important;
    letter-spacing: 0.5px !important;
    text-transform: uppercase !important;
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    border-bottom: 2px solid #D6E0F0 !important;
    background: transparent !important;
    gap: 2px;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    color: #6B80A0 !important;
    border: none !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    padding: 8px 16px !important;
    border-radius: 0 !important;
}
.stTabs [aria-selected="true"] {
    color: #1B4FBB !important;
    font-weight: 700 !important;
    border-bottom: 2px solid #1B4FBB !important;
    background: transparent !important;
}

/* ── Expanders ── */
details {
    background: #FFFFFF !important;
    border: 1px solid #D6E0F0 !important;
    border-radius: 8px !important;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05) !important;
}
summary { color: #1B3A6B !important; font-weight: 600 !important; font-size: 13px !important; }

/* ── Alerts ── */
[data-testid="stInfo"]    { background: #EEF3FB !important; border-color: #1B4FBB !important; color: #1B3A6B !important; border-radius: 6px !important; }
[data-testid="stWarning"] { background: #FFFBEB !important; border-color: #D97706 !important; border-radius: 6px !important; }
[data-testid="stSuccess"] { background: #ECFDF5 !important; border-color: #059669 !important; border-radius: 6px !important; }

/* ── Filter box ── */
.filter-box {
    background: #FFFFFF;
    border: 1px solid #D6E0F0;
    border-radius: 8px;
    padding: 8px 0 4px 0;
    margin-bottom: 16px;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: #F0F4FA; }
::-webkit-scrollbar-thumb { background: #BDCCDF; border-radius: 4px; }

/* ── Headings ── */
h1, h2 { color: #1B3A6B !important; }
h3 { color: #1B3A6B !important; font-weight: 600 !important; }
</style>
""", unsafe_allow_html=True)


# ── Helpers ───────────────────────────────────────────────────────────────────
def badge(level: str) -> str:
    styles = {
        "HIGH":   "background:#FEE2E2;color:#B91C1C;border:1px solid #FECACA;",
        "MEDIUM": "background:#FEF3C7;color:#B45309;border:1px solid #FDE68A;",
        "LOW":    "background:#D1FAE5;color:#065F46;border:1px solid #A7F3D0;",
    }
    s = styles.get(level, "background:#EEF3FB;color:#1B4FBB;border:1px solid #BFDBFE;")
    return f'<span style="{s}padding:2px 10px;border-radius:12px;font-size:11px;font-weight:700;">{level}</span>'

def risk_color(level: str) -> str:
    return {"HIGH": "#DC2626", "MEDIUM": "#D97706", "LOW": "#059669"}.get(level, "#1B4FBB")

def typology_icon(t: str) -> str:
    return {"structuring": "🔻", "rapid_aggregation": "⚡", "layering": "🔗"}.get(t, "❓")

def fmt_amount(v: float) -> str:
    if v >= 1_000_000: return f"${v/1_000_000:.2f}M"
    if v >= 1_000:     return f"${v/1_000:.1f}K"
    return f"${v:,.2f}"

def section_title(text: str):
    st.markdown(
        f'<p style="font-size:10px;font-weight:700;letter-spacing:1.5px;color:#6B80A0;'
        f'text-transform:uppercase;margin-bottom:10px;padding-bottom:8px;'
        f'border-bottom:1px solid #D6E0F0;">{text}</p>',
        unsafe_allow_html=True,
    )

def white_card(html: str, border_left: str = "#1B4FBB"):
    """Render a standalone white card — all HTML self-contained, no wrapping widgets."""
    st.markdown(
        f'<div style="background:#FFFFFF;border:1px solid #D6E0F0;'
        f'border-left:4px solid {border_left};border-radius:8px;'
        f'padding:16px 20px;margin-bottom:10px;'
        f'box-shadow:0 1px 4px rgba(0,0,0,0.06);">{html}</div>',
        unsafe_allow_html=True,
    )

def evidence_card(html: str):
    st.markdown(
        f'<div style="background:#F8FAFD;border:1px solid #D6E0F0;'
        f'border-left:3px solid #1B4FBB;border-radius:6px;'
        f'padding:12px 16px;margin-bottom:8px;font-size:12px;">{html}</div>',
        unsafe_allow_html=True,
    )


# ── Session state ─────────────────────────────────────────────────────────────
if "engine"             not in st.session_state: st.session_state.engine             = InvestigationEngine()
if "alerts"             not in st.session_state: st.session_state.alerts             = []
if "selected_alert_idx" not in st.session_state: st.session_state.selected_alert_idx = 0
if "sar_narrative"      not in st.session_state: st.session_state.sar_narrative      = ""
if "evidence_pkg"       not in st.session_state: st.session_state.evidence_pkg       = None
if "page"               not in st.session_state: st.session_state.page               = "Dashboard"
if "sar_authenticated"  not in st.session_state: st.session_state.sar_authenticated  = False
if "sar_auth_attempts"  not in st.session_state: st.session_state.sar_auth_attempts  = 0

engine: InvestigationEngine = st.session_state.engine


# ── SIDEBAR ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding:24px 8px 20px;text-align:center;">
      <div style="font-size:28px;margin-bottom:8px;">🏦</div>
      <div style="font-size:15px;font-weight:700;color:#FFFFFF;">SAR Engine</div>
      <div style="font-size:10px;color:#8FA8CC;letter-spacing:2px;margin-top:4px;text-transform:uppercase;">AML Intelligence</div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()

    nav = st.radio(
        "Navigation",
        ["📊 Dashboard", "🚨 Alerts", "🔬 Investigation", "🌐 Network Graph", "📋 SAR Narrative", "🕐 Audit Log"],
        index=["📊 Dashboard","🚨 Alerts","🔬 Investigation","🌐 Network Graph","📋 SAR Narrative","🕐 Audit Log"].index(
            {"Dashboard":"📊 Dashboard","Alerts":"🚨 Alerts","Investigation":"🔬 Investigation",
             "Network Graph":"🌐 Network Graph","SAR Narrative":"📋 SAR Narrative","Audit Log":"🕐 Audit Log"
             }.get(st.session_state.page, "📊 Dashboard")
        ),
        label_visibility="collapsed",
    )
    page = nav.split(" ", 1)[1].strip()
    st.session_state.page = page

    st.divider()
    if st.button("▶  Run Rule Engine", use_container_width=True):
        with st.spinner("Running detection engine…"):
            st.session_state.alerts        = engine.get_all_alerts()
            st.session_state.sar_narrative = ""
            st.session_state.evidence_pkg  = None
        st.success(f"{len(st.session_state.alerts)} alerts generated")

    # ── Regenerate Data button ────────────────────────────────────────────────
    # Two-click confirmation guard so users don't wipe data accidentally
    if "confirm_regen" not in st.session_state:
        st.session_state.confirm_regen = False

    if not st.session_state.confirm_regen:
        if st.button("🔄  Regenerate Data", use_container_width=True):
            st.session_state.confirm_regen = True
            st.rerun()
    else:
        st.markdown(
            '<div style="background:rgba(251,191,36,0.12);border:1px solid rgba(251,191,36,0.35);'
            'border-radius:6px;padding:8px 10px;font-size:11px;color:#FCD34D;margin-bottom:6px;">'
            '⚠️ This will wipe the current database and generate a fresh dataset. Confirm?'
            '</div>',
            unsafe_allow_html=True,
        )
        col1, col2 = st.columns(2)
        with col1:
            if st.button("✅ Yes", use_container_width=True, key="regen_confirm_yes"):
                with st.spinner("Regenerating synthetic AML dataset…"):
                    engine.regenerate_data()
                    st.session_state.alerts             = engine.get_all_alerts()
                    st.session_state.sar_narrative      = ""
                    st.session_state.evidence_pkg       = None
                    st.session_state.selected_alert_idx = 0
                    st.session_state.confirm_regen      = False
                st.success("✓ Fresh dataset generated!")
                st.rerun()
        with col2:
            if st.button("❌ No", use_container_width=True, key="regen_confirm_no"):
                st.session_state.confirm_regen = False
                st.rerun()

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    ollama    = engine.get_ollama_status()
    dot_color = "#34D399" if ollama["available"] else "#F87171"
    dot_label = ollama.get("model") or "Offline"
    st.markdown(
        f'<div style="background:rgba(255,255,255,0.07);border-radius:6px;padding:10px 12px;font-size:11px;">'
        f'<span style="display:inline-block;width:8px;height:8px;border-radius:50%;'
        f'background:{dot_color};margin-right:6px;vertical-align:middle;"></span>'
        f'<span style="color:#CBD8EF;">Ollama LLM</span><br/>'
        f'<span style="color:#8FA8CC;margin-left:14px;">{dot_label}</span></div>',
        unsafe_allow_html=True,
    )

    if st.session_state.alerts:
        st.divider()
        st.markdown(
            '<p style="font-size:10px;font-weight:700;letter-spacing:1.5px;color:#8FA8CC;'
            'text-transform:uppercase;margin-bottom:8px;">Select Alert</p>',
            unsafe_allow_html=True,
        )
        for i, a in enumerate(st.session_state.alerts):
            lbl = f"{a['risk_level']}  ·  {a['primary_account'][:12]}  ·  {fmt_amount(a['total_amount'])}"
            if st.button(lbl, key=f"sel_{i}", use_container_width=True):
                st.session_state.selected_alert_idx = i
                st.session_state.sar_narrative      = ""
                st.session_state.evidence_pkg       = None


# ── Resolve selected alert ────────────────────────────────────────────────────
alerts    = st.session_state.alerts
sel_idx   = st.session_state.selected_alert_idx
sel_alert = alerts[sel_idx] if alerts and sel_idx < len(alerts) else None


# ═══════════════════════════════════════════════════════════════════════════════
# DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
if page == "Dashboard":
    ts = datetime.now().strftime("%Y-%m-%d %H:%M UTC")
    st.markdown(
        f'<div style="background:#1B4FBB;border-radius:8px;padding:14px 22px;margin-bottom:24px;'
        f'display:flex;justify-content:space-between;align-items:center;">'
        f'<div>'
        f'<div style="color:rgba(255,255,255,0.7);font-size:11px;letter-spacing:0.5px;">'
        f'FinCEN BSA/AML Compliance Platform  ›  Suspicious Activity Report Engine</div>'
        f'<div style="color:#FFFFFF;font-size:18px;font-weight:700;margin-top:3px;">Operations Dashboard</div>'
        f'</div>'
        f'<div style="color:rgba(255,255,255,0.55);font-size:11px;font-family:monospace;">{ts}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    stats = engine.get_db_stats()

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Transactions",      f"{stats['total_transactions']:,}")
    c2.metric("Flagged",           f"{stats['flagged_transactions']:,}")
    c3.metric("Total Volume",      fmt_amount(stats["total_volume"]))
    c4.metric("Suspicious Volume", fmt_amount(stats["suspicious_volume"]))
    c5.metric("Active Alerts",     len(alerts))

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
    col_l, col_r = st.columns([3, 2])

    with col_l:
        section_title("Active Alerts — Risk Ranked")
        if not alerts:
            st.info("No alerts yet. Click **▶ Run Rule Engine** in the sidebar to start the analysis.")
        if alerts:
            for a in alerts[:8]:
                lvl  = a["risk_level"]
                bl   = risk_color(lvl)
                typs = "  ·  ".join(
                    f"{typology_icon(t)} {t.replace('_',' ').title()}" for t in a["typologies"]
                )
                bdg  = badge(lvl)
                amt  = fmt_amount(a["total_amount"])
                sc   = f"{a['risk_score']:.0f}"
                st.markdown(
                    f'<div style="background:#FFFFFF;border:1px solid #D6E0F0;border-left:4px solid {bl};'
                    f'border-radius:8px;padding:16px 20px;margin-bottom:10px;'
                    f'box-shadow:0 1px 4px rgba(0,0,0,0.06);display:flex;'
                    f'justify-content:space-between;align-items:flex-start;">'
                    f'<div>'
                    f'<span style="font-size:10px;color:#6B80A0;font-family:monospace;">{a["alert_id"]}</span><br/>'
                    f'<span style="font-size:14px;font-weight:600;color:#1B3A6B;">{a["primary_name"]}</span>'
                    f'<span style="font-size:11px;color:#6B80A0;"> · {a["primary_account"]}</span><br/>'
                    f'<span style="font-size:11px;color:#6B80A0;margin-top:3px;display:block;">{typs}</span>'
                    f'</div>'
                    f'<div style="text-align:right;flex-shrink:0;margin-left:16px;">'
                    f'<span style="font-size:26px;font-weight:700;color:{bl};line-height:1;">{sc}</span>'
                    f'<span style="font-size:11px;color:#A0B0C8;">/100</span><br/>'
                    f'{bdg}<br/>'
                    f'<span style="font-size:12px;font-weight:600;color:#1B3A6B;font-family:monospace;">{amt}</span>'
                    f'</div></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.info("No alerts. Click **Run Rule Engine** in the sidebar.")

    with col_r:
        section_title("Typology Breakdown")
        tc = stats.get("typology_counts", {})
        if tc:
            import plotly.graph_objects as go
            fig = go.Figure(go.Pie(
                labels=[k.replace("_", " ").title() for k in tc],
                values=list(tc.values()),
                hole=0.6,
                marker=dict(colors=["#DC2626", "#D97706", "#1B4FBB"]),
                textfont=dict(size=11, color="#1B3A6B"),
            ))
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter", color="#6B80A0"),
                legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#1B3A6B", size=12)),
                margin=dict(l=0, r=0, t=0, b=0), height=220,
            )
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        section_title("Risk Distribution")
        if alerts:
            counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
            for a in alerts:
                counts[a["risk_level"]] = counts.get(a["risk_level"], 0) + 1
            for lvl, cnt in counts.items():
                pct = int(cnt / len(alerts) * 100)
                rc  = risk_color(lvl)
                st.markdown(
                    f'<div style="display:flex;align-items:center;margin-bottom:10px;">'
                    f'<span style="width:60px;font-size:11px;font-weight:600;color:{rc};">{lvl}</span>'
                    f'<div style="flex:1;background:#E8EFF9;border-radius:4px;height:8px;overflow:hidden;margin:0 10px;">'
                    f'<div style="width:{pct}%;background:{rc};height:100%;border-radius:4px;"></div></div>'
                    f'<span style="font-size:12px;font-weight:600;color:#1B3A6B;width:20px;">{cnt}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )


# ═══════════════════════════════════════════════════════════════════════════════
# ALERTS
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Alerts":
    st.markdown("## 🚨 Alerts Panel")
    if not alerts:
        st.warning("No alerts. Click **Run Rule Engine** in the sidebar.")
    else:
        # Filter controls
        with st.container():
            fc1, fc2, fc3 = st.columns(3)
            risk_filter = fc1.multiselect("Risk Level", ["HIGH", "MEDIUM", "LOW"], default=["HIGH", "MEDIUM", "LOW"])
            typo_filter = fc2.multiselect(
                "Typology", ["structuring", "rapid_aggregation", "layering"],
                default=["structuring", "rapid_aggregation", "layering"],
            )
            min_amount = fc3.number_input("Min Amount ($)", value=0, step=10000)
        st.divider()

        filtered = [
            a for a in alerts
            if a["risk_level"] in risk_filter
            and any(t in typo_filter for t in a["typologies"])
            and a["total_amount"] >= min_amount
        ]
        st.caption(f"Showing {len(filtered)} of {len(alerts)} alerts")

        for i, a in enumerate(filtered):
            lvl = a["risk_level"]
            with st.expander(
                f"[{lvl}]  {a['alert_id']}  ·  {a['primary_name']}  ·  "
                f"{fmt_amount(a['total_amount'])}  ·  Score {a['risk_score']:.0f}/100",
                expanded=(i == 0),
            ):
                mc1, mc2, mc3, mc4 = st.columns(4)
                mc1.metric("Risk Score",   f"{a['risk_score']:.0f}/100")
                mc2.metric("Total Amount", fmt_amount(a["total_amount"]))
                mc3.metric("Transactions", a["transaction_count"])
                mc4.metric("Typologies",   len(a["typologies"]))

                st.markdown(
                    "**Typologies:**  " +
                    "  ·  ".join(f"{typology_icon(t)} {t.replace('_',' ').title()}" for t in a["typologies"])
                )

                st.markdown("**Rule Matches:**")
                for m in a["matches"]:
                    amt_str = fmt_amount(m.total_amount)
                    st.markdown(
                        f'<div style="background:#F8FAFD;border:1px solid #D6E0F0;border-left:3px solid #1B4FBB;'
                        f'border-radius:6px;padding:10px 14px;margin-bottom:6px;font-size:12px;">'
                        f'<span style="color:#1B4FBB;font-weight:700;font-size:10px;letter-spacing:0.5px;">'
                        f'[{m.rule_id}] {m.typology.upper()}</span>'
                        f'<span style="color:#D97706;font-weight:600;margin-left:10px;">{m.severity}</span>'
                        f'<span style="font-family:monospace;color:#1B3A6B;margin-left:10px;">{amt_str}</span><br/>'
                        f'<span style="color:#374151;margin-top:4px;display:block;">{m.description}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                if st.button("Open in Investigation →", key=f"inv_{i}"):
                    st.session_state.selected_alert_idx = alerts.index(a)
                    st.session_state.page = "Investigation"
                    st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# INVESTIGATION
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Investigation":
    st.markdown("## 🔬 Investigation Panel")
    if not alerts:
        st.warning("No alerts. Click **Run Rule Engine** in the sidebar.")
    elif sel_alert is None:
        st.info("Select an alert from the sidebar.")
    else:
        a   = sel_alert
        lvl = a["risk_level"]
        rc  = risk_color(lvl)
        bdg = badge(lvl)
        sc  = f"{a['risk_score']:.0f}"

        st.markdown(
            f'<div style="background:#FFFFFF;border:1px solid #D6E0F0;border-left:5px solid {rc};'
            f'border-radius:8px;padding:18px 22px;margin-bottom:20px;box-shadow:0 1px 4px rgba(0,0,0,0.06);">'
            f'<span style="font-size:10px;font-weight:600;letter-spacing:1px;color:#6B80A0;font-family:monospace;">'
            f'{a["alert_id"]}</span>'
            f'<div style="font-size:18px;font-weight:700;color:#1B3A6B;margin:5px 0 3px;">{a["primary_name"]}</div>'
            f'<span style="font-family:monospace;font-size:12px;color:#6B80A0;">{a["primary_account"]}</span>'
            f'&ensp;{bdg}&ensp;'
            f'<span style="font-size:13px;font-weight:600;color:{rc};">Score: {sc}/100</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        if (st.session_state.evidence_pkg is None or
                st.session_state.evidence_pkg.alert_id != a["alert_id"]):
            with st.spinner("Building evidence package…"):
                st.session_state.evidence_pkg = engine.get_evidence_package(a)
        pkg = st.session_state.evidence_pkg

        tab1, tab2, tab3, tab4 = st.tabs(["📋 Evidence", "🔢 Risk Scoring", "🕐 Timeline", "📄 Transactions"])

        # ── Evidence ──────────────────────────────────────────────────────────
        with tab1:
            section_title("Explainable Evidence — Regulator Mode")
            st.caption("Each finding: Sentence → Rule → Transactions → Timestamps")
            for ev in pkg.evidence_items:
                with st.expander(
                    f"📌 {ev.rule_name}  ·  Rule {ev.rule_id}  ·  {len(ev.transaction_ids)} transactions",
                    expanded=True,
                ):
                    tx_ids   = ", ".join(t[:10] for t in ev.transaction_ids[:6])
                    tx_trail = tx_ids + ("…" if len(ev.transaction_ids) > 6 else "")
                    t_start  = ev.timestamps[0][:16] if ev.timestamps else "N/A"
                    t_end    = (" → " + ev.timestamps[-1][:16]) if len(ev.timestamps) > 1 else ""
                    st.markdown(
                        f'<div style="background:#F8FAFD;border:1px solid #D6E0F0;border-radius:6px;padding:12px 16px;font-size:12px;">'
                        f'<div style="color:#1B4FBB;font-weight:700;font-size:10px;letter-spacing:0.5px;margin-bottom:6px;">'
                        f'RULE {ev.rule_id} — {ev.rule_name}</div>'
                        f'<div style="color:#1B3A6B;font-size:13px;margin-bottom:8px;">⟶ {ev.sentence}</div>'
                        f'<div style="color:#6B80A0;font-size:10px;font-family:monospace;">Transactions: {tx_trail}</div>'
                        f'<div style="color:#6B80A0;font-size:10px;font-family:monospace;">Time: {t_start}{t_end}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    if ev.amounts:
                        import plotly.graph_objects as go
                        fig = go.Figure(go.Bar(
                            x=[f"TX{j+1}" for j in range(len(ev.amounts))],
                            y=ev.amounts,
                            marker=dict(color=ev.amounts,
                                        colorscale=[[0,"#BFDBFE"],[0.6,"#1B4FBB"],[1,"#DC2626"]]),
                        ))
                        fig.update_layout(
                            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                            font=dict(color="#6B80A0", size=10, family="Inter"),
                            margin=dict(l=0, r=0, t=8, b=0), height=150,
                            xaxis=dict(showgrid=False, color="#A0B0C8"),
                            yaxis=dict(showgrid=True, gridcolor="#E8EFF9", color="#A0B0C8"),
                            shapes=[dict(type="line", y0=9800, y1=9800, x0=0, x1=1, xref="paper",
                                         line=dict(color="#DC2626", width=1.5, dash="dash"))],
                        )
                        st.plotly_chart(fig, use_container_width=True)
                        st.caption("⚠ Dashed line = $10,000 CTR threshold")

        # ── Risk Scoring ──────────────────────────────────────────────────────
        with tab2:
            section_title("Risk Scoring Breakdown")
            rs = pkg.risk_score
            gc1, gc2 = st.columns([1, 2])
            with gc1:
                import plotly.graph_objects as go
                fig = go.Figure(go.Indicator(
                    mode="gauge+number", value=rs.total_score,
                    domain={"x": [0, 1], "y": [0, 1]},
                    number={"font": {"color": risk_color(lvl), "size": 38, "family": "Inter"}},
                    gauge={
                        "axis": {"range": [0, 100], "tickcolor": "#A0B0C8",
                                 "tickfont": {"color": "#A0B0C8", "size": 9}},
                        "bar": {"color": risk_color(lvl), "thickness": 0.22},
                        "bgcolor": "#F0F4FA", "bordercolor": "#D6E0F0",
                        "steps": [
                            {"range": [0,  40], "color": "#DCFCE7"},
                            {"range": [40, 70], "color": "#FEF9C3"},
                            {"range": [70, 100], "color": "#FEE2E2"},
                        ],
                    },
                ))
                fig.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)", font=dict(color="#6B80A0", family="Inter"),
                    margin=dict(l=10, r=10, t=30, b=0), height=210,
                )
                st.plotly_chart(fig, use_container_width=True)
                st.markdown(
                    f'<div style="text-align:center;margin-top:-8px;">{badge(lvl)}</div>',
                    unsafe_allow_html=True,
                )
            with gc2:
                section_title("Score Factors")
                for f in sorted(rs.factors, key=lambda x: x.points, reverse=True):
                    bc  = "#DC2626" if f.points >= 10 else "#D97706" if f.points >= 5 else "#1B4FBB"
                    pts = f"{f.points:.0f}"
                    bar_w = int(min(f.points, 100))
                    st.markdown(
                        f'<div style="background:#FFFFFF;border:1px solid #D6E0F0;border-radius:6px;'
                        f'padding:10px 14px;margin-bottom:8px;">'
                        f'<div style="display:flex;justify-content:space-between;margin-bottom:5px;">'
                        f'<span style="font-size:13px;color:#1B3A6B;font-weight:500;">{f.factor}</span>'
                        f'<span style="font-size:13px;font-weight:700;color:{bc};">+{pts}</span></div>'
                        f'<div style="background:#E8EFF9;border-radius:3px;height:5px;margin-bottom:5px;overflow:hidden;">'
                        f'<div style="width:{bar_w}%;background:{bc};height:100%;border-radius:3px;"></div></div>'
                        f'<div style="font-size:11px;color:#6B80A0;">{f.rationale}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

        # ── Timeline ──────────────────────────────────────────────────────────
        with tab3:
            section_title("Chronological Timeline")
            timeline = pkg.chronological_timeline
            tc_map = {"structuring": "#DC2626", "rapid_aggregation": "#D97706",
                      "layering": "#7C3AED", "clean": "#059669"}
            if timeline:
                for ev in timeline:
                    typ    = ev.get("typology", "clean")
                    c      = tc_map.get(typ, "#1B4FBB")
                    ts     = ev["timestamp"][:16]
                    sender = ev["sender"][:12]
                    recv   = ev["receiver"][:12]
                    amt    = f"${ev['amount']:,.2f}"
                    sc_    = ev.get("sender_country", "")
                    rc_    = ev.get("receiver_country", "")
                    st.markdown(
                        f'<div style="border-left:3px solid {c};padding:8px 16px;margin:0 0 6px 10px;">'
                        f'<span style="font-size:10px;font-family:monospace;color:#6B80A0;">{ts}</span>'
                        f'<span style="font-size:10px;font-weight:700;color:{c};margin-left:8px;">'
                        f'{typ.replace("_"," ").upper()}</span><br/>'
                        f'<span style="font-size:12px;color:#1B3A6B;">'
                        f'{sender}… → {recv}…'
                        f'<strong style="color:{c};margin-left:8px;">{amt}</strong>'
                        f'<span style="color:#6B80A0;font-size:11px;margin-left:8px;">{sc_} → {rc_}</span>'
                        f'</span></div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No timeline data available.")

        # ── Transactions ──────────────────────────────────────────────────────
        with tab4:
            section_title("Transaction Ledger")
            txs = engine.get_transactions(a["primary_account"])
            if txs:
                import pandas as pd
                df = pd.DataFrame(txs)[[
                    "tx_id", "timestamp", "sender_account", "receiver_account",
                    "amount", "transaction_type", "sender_country", "receiver_country",
                    "flagged", "typology",
                ]].copy()
                df["tx_id"]     = df["tx_id"].str[:12] + "…"
                df["timestamp"] = df["timestamp"].str[:16]
                df["amount"]    = df["amount"].apply(lambda x: f"${x:,.2f}")
                st.dataframe(df, use_container_width=True, height=400, hide_index=True)
            else:
                st.info("No transactions found.")


# ═══════════════════════════════════════════════════════════════════════════════
# NETWORK GRAPH
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Network Graph":
    st.markdown("## 🌐 Transaction Network Graph")
    graph_mode = st.radio("View", ["Selected Alert Network", "Global Suspicious Network"], horizontal=True)
    all_txs = engine.get_transactions()

    if graph_mode == "Selected Alert Network":
        if not alerts:
            st.warning("No alerts. Click **Run Rule Engine** in the sidebar.")
        elif sel_alert is None:
            st.info("Select an alert from the sidebar.")
        else:
            a = sel_alert
            st.caption(f"Network for **{a['primary_name']}** ({a['primary_account']})")
            with st.spinner("Building graph…"):
                fig = build_network_graph(
                    a, all_txs,
                    title=f"Suspicious Network: {a['primary_account'][:12]}… [{a['risk_level']}]",
                )
            st.plotly_chart(fig, use_container_width=True)
            st.markdown(
                '<div style="background:#FFFFFF;border:1px solid #D6E0F0;border-radius:8px;'
                'padding:10px 16px;font-size:11px;color:#6B80A0;">'
                '<span style="color:#DC2626;">●</span> Primary &ensp;'
                '<span style="color:#D97706;">●</span> Suspicious &ensp;'
                '<span style="color:#7C3AED;">●</span> High-risk jurisdiction &ensp;'
                '<span style="color:#1B4FBB;">●</span> Other &ensp;&ensp;'
                '<span style="color:#DC2626;">─</span> Structuring &ensp;'
                '<span style="color:#D97706;">─</span> Rapid Aggregation &ensp;'
                '<span style="color:#7C3AED;">─</span> Layering'
                '</div>',
                unsafe_allow_html=True,
            )
    else:
        with st.spinner("Building global network…"):
            fig = build_global_network(all_txs, flagged_only=True)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("All flagged transactions across all typologies.")


# ═══════════════════════════════════════════════════════════════════════════════
# SAR NARRATIVE
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "SAR Narrative":
    st.markdown("## 📋 SAR Narrative Panel")
    if not alerts:
        st.warning("No alerts. Click **Run Rule Engine** in the sidebar.")
    elif sel_alert is None:
        st.info("Select an alert from the sidebar.")
    else:
        a   = sel_alert
        lvl = a["risk_level"]
        rc  = risk_color(lvl)
        bdg = badge(lvl)

        st.markdown(
            f'<div style="background:#FFFFFF;border:1px solid #D6E0F0;border-left:5px solid {rc};'
            f'border-radius:8px;padding:16px 20px;margin-bottom:16px;'
            f'display:flex;justify-content:space-between;align-items:center;">'
            f'<div>'
            f'<div style="font-size:15px;font-weight:700;color:#1B3A6B;">{a["primary_name"]}</div>'
            f'<div style="font-family:monospace;font-size:12px;color:#6B80A0;margin-top:2px;">'
            f'{a["primary_account"]}  ·  {a["alert_id"]}</div>'
            f'</div>{bdg}</div>',
            unsafe_allow_html=True,
        )

        # ── SAR Authentication Gate ───────────────────────────────────────────
        SAR_PIN = "1234"  # Change this PIN to your preferred value
        MAX_ATTEMPTS = 3

        if not st.session_state.sar_authenticated:
            st.markdown(
                '<div style="background:#FFFBEB;border:1px solid #FCD34D;border-radius:8px;'
                'padding:20px 24px;margin-bottom:20px;">'
                '<div style="font-size:14px;font-weight:700;color:#92400E;margin-bottom:6px;">🔒 Restricted Access</div>'
                '<div style="font-size:13px;color:#78350F;">This SAR report contains sensitive regulatory data. '
                'Authentication is required to view or download.</div>'
                '</div>',
                unsafe_allow_html=True,
            )
            remaining = MAX_ATTEMPTS - st.session_state.sar_auth_attempts
            if remaining <= 0:
                st.error("🚫 Too many failed attempts. Access to SAR reports is locked for this session.")
                st.stop()
            col_pin, col_btn = st.columns([2, 1])
            with col_pin:
                entered_pin = st.text_input(
                    f"Enter SAR Access PIN ({remaining} attempt{'s' if remaining != 1 else ''} remaining)",
                    type="password",
                    placeholder="Enter PIN…",
                    key=f"sar_pin_input_{a['alert_id']}",
                )
            with col_btn:
                st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
                unlock_btn = st.button("🔓 Unlock", use_container_width=True)
            if unlock_btn:
                if entered_pin == SAR_PIN:
                    st.session_state.sar_authenticated = True
                    st.success("✅ Authenticated. Access granted.")
                    st.rerun()
                else:
                    st.session_state.sar_auth_attempts += 1
                    left = MAX_ATTEMPTS - st.session_state.sar_auth_attempts
                    if left > 0:
                        st.error(f"❌ Incorrect PIN. {left} attempt{'s' if left != 1 else ''} remaining.")
                    else:
                        st.error("🚫 Too many failed attempts. Access locked for this session.")
                        st.stop()
            st.stop()

        # ── Auth passed — show lock status and allow logout ───────────────────
        col_lock, col_logout = st.columns([4, 1])
        with col_lock:
            st.markdown(
                '<div style="background:#ECFDF5;border:1px solid #A7F3D0;border-radius:6px;'
                'padding:8px 14px;font-size:12px;color:#065F46;margin-bottom:12px;">'
                '🔓 <strong>SAR Access Authenticated</strong> — session active</div>',
                unsafe_allow_html=True,
            )
        with col_logout:
            if st.button("🔒 Lock", use_container_width=True):
                st.session_state.sar_authenticated = False
                st.session_state.sar_auth_attempts = 0
                st.rerun()

        if (st.session_state.evidence_pkg is None or
                st.session_state.evidence_pkg.alert_id != a["alert_id"]):
            with st.spinner("Building evidence package…"):
                st.session_state.evidence_pkg = engine.get_evidence_package(a)
        pkg = st.session_state.evidence_pkg

        ollama        = engine.get_ollama_status()
        model_display = ollama.get("model", "fallback") or "fallback"

        col_btn, col_status = st.columns([1, 2])
        with col_btn:
            generate_btn = st.button("⚡  Generate SAR Narrative", use_container_width=True, type="primary")
        with col_status:
            if ollama["available"]:
                st.markdown(
                    f'<div style="background:#ECFDF5;border:1px solid #A7F3D0;border-radius:6px;'
                    f'padding:10px 14px;font-size:12px;color:#065F46;">'
                    f'● LLM active: <strong>{model_display}</strong></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div style="background:#FFFBEB;border:1px solid #FDE68A;border-radius:6px;'
                    'padding:10px 14px;font-size:12px;color:#92400E;">'
                    '● LLM offline — deterministic template fallback</div>',
                    unsafe_allow_html=True,
                )

        if generate_btn:
            with st.spinner(f"Generating via {model_display}…"):
                t0 = time.time()
                st.session_state.sar_narrative = engine.generate_sar(pkg)
                elapsed = time.time() - t0
            st.success(f"Generated in {elapsed:.1f}s")

        if st.session_state.sar_narrative:
            st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
            section_title("SAR Narrative — Regulator Ready")
            # Use st.text_area in read-only style for the narrative — avoids f-string HTML injection risk
            narrative_text = st.session_state.sar_narrative
            st.markdown(
                f'<div style="background:#FFFFFF;border:1px solid #D6E0F0;border-top:3px solid #1B4FBB;'
                f'border-radius:8px;padding:28px 32px;font-size:14px;line-height:1.9;'
                f'color:#1B3A6B;white-space:pre-wrap;box-shadow:0 1px 4px rgba(0,0,0,0.06);">'
                f'{narrative_text}'
                f'</div>',
                unsafe_allow_html=True,
            )

            st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
            section_title("Explainability Map — Sentence → Rule → Evidence")
            for ev in pkg.evidence_items:
                tx_list  = ", ".join(t[:10] for t in ev.transaction_ids[:5])
                tx_trail = tx_list + ("…" if len(ev.transaction_ids) > 5 else "")
                t_start  = ev.timestamps[0][:16] if ev.timestamps else "N/A"
                t_end    = (" → " + ev.timestamps[-1][:16]) if len(ev.timestamps) > 1 else ""
                st.markdown(
                    f'<div style="background:#F8FAFD;border:1px solid #D6E0F0;border-left:3px solid #1B4FBB;'
                    f'border-radius:6px;padding:12px 16px;margin-bottom:8px;font-size:12px;">'
                    f'<div style="color:#1B4FBB;font-weight:700;font-size:10px;letter-spacing:0.5px;margin-bottom:5px;">'
                    f'🔗 RULE {ev.rule_id} — {ev.rule_name}</div>'
                    f'<div style="color:#1B3A6B;margin-bottom:6px;">"{ev.sentence}"</div>'
                    f'<div style="color:#6B80A0;font-family:monospace;font-size:10px;">📎 {tx_trail}</div>'
                    f'<div style="color:#6B80A0;font-family:monospace;font-size:10px;">🕐 {t_start}{t_end}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
            st.download_button(
                "⬇  Export SAR Narrative (.txt)",
                data=st.session_state.sar_narrative,
                file_name=f"SAR_{a['alert_id']}_{datetime.now().strftime('%Y%m%d')}.txt",
                mime="text/plain",
            )
        else:
            st.info("Click **Generate SAR Narrative** above to produce the regulatory document.")


# ═══════════════════════════════════════════════════════════════════════════════
# AUDIT LOG
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Audit Log":
    st.markdown("## 🕐 Audit Log")
    st.caption("Append-only audit trail of all investigation events")

    logs = engine.get_audit_logs(limit=200)
    if not logs:
        st.info("No audit log entries yet.")
    else:
        lc1, lc2, lc3 = st.columns(3)
        lc1.metric("Total Events",  len(logs))
        lc2.metric("HIGH Severity", len([l for l in logs if l["severity"] == "HIGH"]))
        lc3.metric("Unique Alerts", len({l["alert_id"] for l in logs if l["alert_id"]}))

        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        event_types = sorted({l["event_type"] for l in logs})
        sel_types   = st.multiselect("Filter by event type", event_types, default=event_types)
        filtered_logs = [l for l in logs if l["event_type"] in sel_types]

        sev_colors = {"HIGH": "#DC2626", "MEDIUM": "#D97706", "INFO": "#1B4FBB", "LOW": "#059669"}
        sev_bgs    = {"HIGH": "#FEE2E2", "MEDIUM": "#FEF3C7", "INFO": "#EEF3FB", "LOW": "#D1FAE5"}

        for log in filtered_logs[:100]:
            sev      = log.get("severity", "INFO")
            sc       = sev_colors.get(sev, "#6B80A0")
            sb       = sev_bgs.get(sev, "#F8FAFD")
            ts       = log["timestamp"][:19]
            etype    = log["event_type"]
            desc     = log["description"]
            # Build alert_id span separately to avoid nested f-string
            alert_span = ""
            if log.get("alert_id"):
                aid = log["alert_id"]
                alert_span = (
                    f'<span style="color:#6B80A0;font-family:monospace;font-size:10px;">{aid}</span>'
                )
            st.markdown(
                f'<div style="background:#FFFFFF;border:1px solid #D6E0F0;border-radius:6px;'
                f'padding:9px 14px;margin-bottom:4px;display:flex;gap:10px;align-items:center;font-size:12px;">'
                f'<span style="font-family:monospace;font-size:10px;color:#6B80A0;min-width:130px;">{ts}</span>'
                f'<span style="background:{sb};color:{sc};padding:2px 8px;border-radius:10px;'
                f'font-size:10px;font-weight:700;min-width:56px;text-align:center;">{sev}</span>'
                f'<span style="color:#1B4FBB;font-weight:600;min-width:140px;">{etype}</span>'
                f'<span style="color:#374151;flex:1;">{desc}</span>'
                f'{alert_span}</div>',
                unsafe_allow_html=True,
            )
