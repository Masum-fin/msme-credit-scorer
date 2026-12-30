import streamlit as st
import streamlit.components.v1 as components
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from parser import load_statement
from scoring_engine import analyze_credit_health
from pdf_report import generate_cam_pdf

st.set_page_config(
    page_title="MSME Credit & Cash-Flow Health Scorer",
    page_icon="💠",
    layout="wide",
)
st.markdown("""
<style>
    /* Adaptive Glass Cards (Works in both Light & Dark Mode) */
    .kpi-deck, .cam-deck {
        background-color: var(--secondary-background-color);
        border: 1px solid rgba(128, 128, 128, 0.22);
        border-radius: 12px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
        transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
        cursor: default;
    }
    .kpi-deck {
        padding: 16px;
        display: flex;
        align-items: flex-start;
        gap: 13px;
        min-height: 112px;
    }
    .cam-deck {
        padding: 20px 22px;
        min-height: 230px;
    }
    .kpi-deck:hover, .cam-deck:hover {
        transform: translateY(-4px) scale(1.01);
        border-color: #0284C7;
        box-shadow: 0 10px 24px rgba(0, 0, 0, 0.16);
    }
    .kpi-icon-box {
        width: 38px;
        height: 38px;
        min-width: 38px;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-top: 2px;
    }
    .kpi-label {
        font-size: 0.80rem;
        font-weight: 600;
        color: var(--text-color);
        opacity: 0.72;
        margin-bottom: 4px;
        line-height: 1.2;
    }
    .kpi-value {
        font-size: 1.48rem;
        font-weight: 700;
        color: var(--text-color);
        line-height: 1.2;
        margin-bottom: 6px;
    }
    .kpi-badge {
        display: inline-block;
        font-size: 0.75rem;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 999px;
    }
    .cam-header {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 14px;
        padding-bottom: 10px;
        border-bottom: 1px solid rgba(128, 128, 128, 0.20);
    }
    .cam-title {
        font-size: 1.02rem;
        font-weight: 700;
        color: var(--text-color);
    }
    .cam-list {
        margin: 0;
        padding-left: 18px;
        color: var(--text-color);
        opacity: 0.90;
        font-size: 0.90rem;
        line-height: 1.65;
    }
    .cam-list li {
        margin-bottom: 8px;
    }
    .pillar-card {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background-color: var(--secondary-background-color);
        border: 1px solid rgba(128, 128, 128, 0.20);
        padding: 7px 12px;
        border-radius: 8px;
        margin-bottom: 6px;
        font-size: 0.84rem;
        color: var(--text-color);
        transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
    }
    .pillar-card:hover {
        transform: translateX(4px) translateY(-2px);
        border-color: #0284C7;
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.14);
    }
    .stDownloadButton > button {
        background: linear-gradient(135deg, #0284C7 0%, #1D4ED8 100%);
        color: #FFFFFF !important;
        border-radius: 8px;
        font-weight: 600;
        border: none;
        padding: 0.55rem 1.25rem;
    }
</style>

""", unsafe_allow_html=True)


# --- Header ---
st.markdown("""
<div style="display:flex; align-items:center; gap:16px; margin-bottom:6px; padding-top:4px;">
    <div style="width:52px; height:52px; min-width:52px; border-radius:14px;
                background: linear-gradient(135deg, rgba(14,165,233,0.22) 0%, rgba(99,102,241,0.25) 100%);
                border: 1px solid rgba(56,189,248,0.40);
                box-shadow: 0 6px 18px rgba(14,165,233,0.18);
                display:flex; align-items:center; justify-content:center;">
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="url(#brandGrad)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <defs>
                <linearGradient id="brandGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stop-color="#38BDF8"/>
                    <stop offset="100%" stop-color="#818CF8"/>
                </linearGradient>
            </defs>
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            <polyline points="7.5 12.5 10.5 12.5 12 9 13.8 15 15.2 12.5 17 12.5"/>
        </svg>
    </div>
    <div>
        <div style="font-size:0.74rem; font-weight:700; letter-spacing:0.09em; text-transform:uppercase; color:#38BDF8; margin-bottom:2px;">
            INSTITUTIONAL CASH-FLOW UNDERWRITING ENGINE
        </div>
        <div style="font-size:2.05rem; font-weight:800; color:var(--text-color); line-height:1.15; letter-spacing:-0.02em;">
            Automated MSME Credit &amp; Cash-Flow Health Scorer
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

st.caption(
    "Cash-Flow Underwriting Engine, GST Reconciliation & PDF Credit Memo Generator | Built by Masum Hassan Khan"
)

# --- Sidebar: Data Input, GST Cross-Check & Stress Testing ---
with st.sidebar:
    st.header("1. Bank Statement Input")
    input_mode = st.radio(
        "Choose Data Source:",
        ["Use Sample MSME Profile (Demo)", "Upload CSV or Bank PDF"],
    )

    uploaded_file = None
    pdf_password = ""
    sample_choice = "Healthy Manufacturer (Pune)"

    if input_mode == "Use Sample MSME Profile (Demo)":
        sample_choice = st.selectbox(
            "Select Sample Borrower:",
            [
                "Healthy Manufacturer (Pune)",
                "Seasonal Wholesale Trader (Surat)",
                "Distressed Electronics Retailer (Jaipur)",
            ],
        )
    else:
        uploaded_file = st.file_uploader(
            "Upload 6–12 Month Statement (.csv or .pdf)",
            type=["csv", "pdf"],
        )
        pdf_password = st.text_input("PDF Password (if encrypted)", type="password")

    st.divider()
    st.header("2. GST Cross-Check (Optional)")
    enable_gst = st.checkbox("Compare against GSTR-3B Turnover", value=True)
    gst_multiplier = 1.0
    if enable_gst and input_mode == "Use Sample MSME Profile (Demo)":
        gst_scenario = st.selectbox(
            "Sample GST Filing Scenario:",
            [
                "Aligned GST Filings (~98% Bank Realization)",
                "Inflated GST Turnover (Suspected Paper Billing)",
                "Unreported Cash Sales (Bank Credits > GST)",
            ],
        )
        gst_multiplier = {
            "Aligned GST Filings (~98% Bank Realization)": 1.02,
            "Inflated GST Turnover (Suspected Paper Billing)": 1.65,
            "Unreported Cash Sales (Bank Credits > GST)": 0.65,
        }[gst_scenario]

    st.divider()
    st.header("3. Sensitivity & Stress Testing")
    rev_shock = st.slider("Simulate Monthly Revenue Drop (%)", 0, 50, 0, 5)
    rate_hike = st.slider("Simulate Interest Rate Hike (bps)", 0, 500, 0, 50)

# --- Load Statement ---
sample_map = {
    "Healthy Manufacturer (Pune)": ("sample_data/healthy_manufacturer.csv", "Precision Auto Components Pvt Ltd"),
    "Seasonal Wholesale Trader (Surat)": ("sample_data/seasonal_trader.csv", "Shree Ganesh Garments & Textiles"),
    "Distressed Electronics Retailer (Jaipur)": ("sample_data/distressed_retailer.csv", "Apex Electronics & Mobiles"),
}

try:
    if input_mode == "Use Sample MSME Profile (Demo)":
        file_path, borrower_name = sample_map[sample_choice]
        df = load_statement(file_path)
    else:
        if uploaded_file is None:
            st.info("👈 Upload a bank statement CSV/PDF or switch to **Use Sample MSME Profile (Demo)** in the sidebar to begin.")
            st.stop()
        borrower_name = uploaded_file.name.rsplit(".", 1)[0].replace("_", " ").title()
        df = load_statement(uploaded_file, filename=uploaded_file.name, password=pdf_password)
except Exception as e:
    st.error(f"Error parsing bank statement: {e}")
    st.stop()

# --- Run Underwriting Engine ---
result = analyze_credit_health(df, rev_shock_pct=rev_shock, rate_hike_bps=rate_hike)
kpis = result["kpis"]
m_df = result["monthly_df"].copy()

# --- GST vs. Bank Statement Cross-Checking Logic ---
gst_summary = None
if enable_gst:
    if input_mode == "Use Sample MSME Profile (Demo)":
        m_df["GSTR3B_Turnover"] = (m_df["Operating_Inflow"] * gst_multiplier).round(0)
    else:
        st.sidebar.markdown("**Enter Monthly GSTR-3B Sales (₹):**")
        gst_inputs = []
        for idx, row in m_df.iterrows():
            val = st.sidebar.number_input(
                f"GST {row['Month']}", min_value=0.0, value=float(row["Operating_Inflow"]), step=10000.0, key=f"gst_{idx}"
            )
            gst_inputs.append(val)
        m_df["GSTR3B_Turnover"] = gst_inputs

    total_gst = m_df["GSTR3B_Turnover"].sum()
    total_bank = m_df["Operating_Inflow"].sum()
    realization_ratio = (total_bank / total_gst) if total_gst > 0 else 1.0

    if realization_ratio < 0.75:
        gst_status = "RED FLAG: Suspected Turnover Inflation (Bank credits < 75% of GST sales)"
        result["score"] = max(0, result["score"] - 12)
        result["reasons"].append(
            f"GST-Bank Mismatch: Only {realization_ratio*100:.1f}% of reported GSTR-3B turnover (₹{total_gst:,.0f}) realized in bank."
        )
    elif realization_ratio > 1.30:
        gst_status = "WATCHLIST: Unreported / Non-GST Inflows (Bank credits > 130% of GST sales)"
        result["reasons"].append(
            f"GST Under-Reporting Alert: Bank credits exceed GSTR-3B turnover by {(realization_ratio-1)*100:.1f}%."
        )
    else:
        gst_status = "VERIFIED: Strong Alignment Between GSTR-3B & Bank Credits"
        result["strengths"].append(
            f"Healthy GST-to-Bank realization ({realization_ratio*100:.1f}% of GSTR-3B sales routed through bank)."
        )

    gst_summary = {
        "total_gst": total_gst,
        "total_bank": total_bank,
        "ratio": realization_ratio,
        "status": gst_status,
    }

# --- Two-Deck Borrower Profile & Underwriting Decision Strip ---
score = result["score"]
if " — " in result["decision"]:
    verdict_badge, verdict_detail = result["decision"].split(" — ", 1)
else:
    verdict_badge, verdict_detail = result["decision"], ""

# Pull primary reason or top strength as executive rationale
if result["reasons"]:
    primary_rationale = result["reasons"][0]
elif result["strengths"]:
    primary_rationale = result["strengths"][0]
else:
    primary_rationale = "Evaluated across 6-month operating cash flows and debt obligations."

if score >= 75:
    dec_bg, dec_fg, dec_border = "rgba(34,197,94,0.16)", "#22C55E", "rgba(34,197,94,0.45)"
elif score >= 50:
    dec_bg, dec_fg, dec_border = "rgba(245,158,11,0.16)", "#F59E0B", "rgba(245,158,11,0.45)"
else:
    dec_bg, dec_fg, dec_border = "rgba(239,68,68,0.16)", "#EF4444", "rgba(239,68,68,0.45)"

icon_building = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2" ry="2"/><path d="M9 22v-4h6v4"/><path d="M8 6h.01"/><path d="M16 6h.01"/><path d="M12 6h.01"/><path d="M12 10h.01"/><path d="M12 14h.01"/><path d="M16 10h.01"/><path d="M16 14h.01"/><path d="M8 10h.01"/><path d="M8 14h.01"/></svg>'
icon_gavel = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>'

b_col1, b_col2 = st.columns([1.15, 1.85])

with b_col1:
    st.markdown(f"""
    <div class="kpi-deck" style="min-height: 118px;">
        <div class="kpi-icon-box" style="background:rgba(99,102,241,0.18); color:#818CF8; width:42px; height:42px; min-width:42px;">
            {icon_building}
        </div>
        <div>
            <div class="kpi-label">Borrower Entity Under Review</div>
            <div style="font-size:1.18rem; font-weight:700; color:var(--text-color); line-height:1.3; margin-bottom:6px;">
                {borrower_name}
            </div>
            <div class="kpi-badge" style="background:rgba(148,163,184,0.16); color:#64748B;">
                {len(m_df)}-Month Cash-Flow Audit • {result['risk_tier']}
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

with b_col2:
    st.markdown(f"""
    <div class="kpi-deck" style="min-height: 118px; border-left: 4px solid {dec_border};">
        <div class="kpi-icon-box" style="background:{dec_bg}; color:{dec_fg}; width:42px; height:42px; min-width:42px;">
            {icon_gavel}
        </div>
        <div>
            <div class="kpi-label">Underwriting Verdict & Primary Rationale</div>
            <div style="font-size:1.12rem; font-weight:800; color:{dec_fg}; line-height:1.25; margin-bottom:5px;">
                {verdict_badge} <span style="font-weight:600; font-size:0.95rem; color:var(--text-color); opacity:0.9;">— {verdict_detail}</span>
            </div>
            <div style="font-size:0.86rem; color:var(--text-color); opacity:0.82; line-height:1.4;">
                <strong>Key Driver:</strong> {primary_rationale}
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)


# --- Top KPI Row with Rounded Icon Badges ---
def render_kpi_card(col, title, value, svg_icon, icon_bg, icon_color, badge_text="", badge_bg="rgba(34,197,94,0.16)", badge_color="#4ADE80"):
    badge_html = f'<div class="kpi-badge" style="background:{badge_bg}; color:{badge_color};">{badge_text}</div>' if badge_text else ""
    col.markdown(f"""
    <div class="kpi-deck">
        <div class="kpi-icon-box" style="background:{icon_bg}; color:{icon_color};">
            {svg_icon}
        </div>
        <div>
            <div class="kpi-label">{title}</div>
            <div class="kpi-value">{value}</div>
            {badge_html}
        </div>
    </div>
    """, unsafe_allow_html=True)

icon_shield = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>'
icon_pulse = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>'
icon_bank = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="22" x2="21" y2="22"/><line x1="6" y1="18" x2="6" y2="11"/><line x1="10" y1="18" x2="10" y2="11"/><line x1="14" y1="18" x2="14" y2="11"/><line x1="18" y1="18" x2="18" y2="11"/><polygon points="12 2 20 7 4 7"/></svg>'
icon_alert = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>'
icon_limit = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/></svg>'

c1, c2, c3, c4, c5 = st.columns(5)

tier_bg = "rgba(34,197,94,0.16)" if score >= 75 else ("rgba(245,158,11,0.16)" if score >= 50 else "rgba(239,68,68,0.16)")
tier_fg = "#4ADE80" if score >= 75 else ("#FBBF24" if score >= 50 else "#F87171")
render_kpi_card(c1, "Credit Health Score", f"{score} / 100", icon_shield, "rgba(99,102,241,0.18)", "#818CF8", f"↑ {result['risk_tier']}", tier_bg, tier_fg)

dscr_bg = "rgba(34,197,94,0.16)" if kpis["stressed_dscr"] >= 1.25 else "rgba(239,68,68,0.16)"
dscr_fg = "#4ADE80" if kpis["stressed_dscr"] >= 1.25 else "#F87171"
render_kpi_card(c2, "Cash-Flow DSCR", f"{kpis['dscr']:.2f}x", icon_pulse, "rgba(14,165,233,0.18)", "#38BDF8", f"Stressed: {kpis['stressed_dscr']:.2f}x", dscr_bg, dscr_fg)

render_kpi_card(c3, "Avg Monthly Balance", f"₹{kpis['amb']:,.0f}", icon_bank, "rgba(16,185,129,0.18)", "#34D399", "6M Closing Avg", "rgba(148,163,184,0.14)", "#94A3B8")

b_bg = "rgba(239,68,68,0.16)" if kpis["bounce_count"] > 0 else "rgba(34,197,94,0.16)"
b_fg = "#F87171" if kpis["bounce_count"] > 0 else "#4ADE80"
b_txt = "⚠ Red Flag" if kpis["bounce_count"] > 0 else "✓ Clean"
render_kpi_card(c4, "Cheque / ECS Bounces", f"{kpis['bounce_count']}", icon_alert, "rgba(244,63,94,0.18)", "#FB7185", b_txt, b_bg, b_fg)

render_kpi_card(c5, "Recommended WC Limit", f"₹{result['recommended_limit']:,.0f}", icon_limit, "rgba(245,158,11,0.18)", "#FBBF24", "24M @ 15% Cap", "rgba(245,158,11,0.14)", "#FBBF24")


st.divider()

# --- Charts Row ---
col_left, col_right = st.columns([3, 2])

with col_left:
    st.subheader("Monthly Cash-Flow & Debt Service Trajectory")

    months_json = json.dumps(m_df["Month"].tolist())
    inflows_json = json.dumps(m_df["Operating_Inflow"].round(0).tolist())
    outflows_json = json.dumps(m_df["Operating_Outflow"].round(0).tolist())
    emi_json = json.dumps(m_df["EMI_Obligation"].round(0).tolist())
    zeros_json = json.dumps([0] * len(m_df))

    gst_json = json.dumps(m_df["GSTR3B_Turnover"].round(0).tolist()) if enable_gst else "null"
    stressed_json = json.dumps((m_df["Operating_Inflow"] * (1 - rev_shock / 100.0)).round(0).tolist()) if rev_shock > 0 else "null"

    animated_chart_html = f"""
    <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
    <style>
      .chart-deck {{
        background: rgba(255, 255, 255, 0.04);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 12px;
        padding: 14px 14px 8px 14px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25);
        transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
      }}
      .chart-deck:hover {{
        transform: translateY(-3px);
        border-color: rgba(56, 189, 248, 0.45);
        box-shadow: 0 10px 24px rgba(0, 0, 0, 0.45);
      }}
    </style>
    <div style="padding: 4px;">
      <div class="chart-deck">
        <div id="cashflowChart" style="width:100%; height:415px;"></div>
      </div>
    </div>
    <script>
      const months = {months_json};
      const inflows = {inflows_json};
      const outflows = {outflows_json};
      const emi = {emi_json};
      const zeros = {zeros_json};
      const gst = {gst_json};
      const stressed = {stressed_json};

      const initialTraces = [
        {{ x: months, y: zeros, name: "Bank Operating Inflows", type: "bar", marker: {{ color: "#2E86AB", borderRadius: 4 }} }}
      ];
      const targetData = [{{ y: inflows }}];

      if (gst !== null) {{
        initialTraces.push({{ x: months, y: zeros, name: "Reported GSTR-3B Sales", type: "bar", marker: {{ color: "#64748B" }} }});
        targetData.push({{ y: gst }});
      }}

      initialTraces.push({{ x: months, y: zeros, name: "Operating Outflows", type: "bar", marker: {{ color: "#F59E0B" }} }});
      targetData.push({{ y: outflows }});

      if (stressed !== null) {{
        initialTraces.push({{
          x: months, y: stressed, name: "Stressed Inflows (-{rev_shock}%)",
          type: "scatter", mode: "lines+markers",
          line: {{ color: "#A855F7", width: 2.5, dash: "dash" }}
        }});
        targetData.push({{ y: stressed }});
      }}

      initialTraces.push({{
        x: months, y: emi, name: "Debt / EMI Service",
        type: "scatter", mode: "lines+markers",
        line: {{ color: "#EF4444", width: 3 }}, marker: {{ size: 7 }}
      }});
      targetData.push({{ y: emi }});

      const maxVal = Math.max(...inflows, ...(gst || [0]), ...outflows) * 1.15;

      const layout = {{
        barmode: "group",
        bargap: 0.22,
        bargroupgap: 0.08,
        margin: {{ l: 45, r: 15, t: 45, b: 35 }},
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "rgba(0,0,0,0)",
                font: {{ color: "#64748B", family: "Inter, sans-serif", size: 12 }},
        xaxis: {{ showgrid: false, tickfont: {{ color: "#64748B" }} }},
        yaxis: {{
          range: [0, maxVal],
          gridcolor: "rgba(128,128,128,0.18)",
          zerolinecolor: "rgba(128,128,128,0.28)",
          tickfont: {{ color: "#64748B" }}
        }},
        legend: {{ orientation: "h", y: 1.16, x: 0, font: {{ color: "#64748B", size: 11 }} }}

      }};

      Plotly.newPlot("cashflowChart", initialTraces, layout, {{ displayModeBar: false, responsive: true }}).then(() => {{
        requestAnimationFrame(() => {{
          Plotly.animate("cashflowChart", {{ data: targetData }}, {{
            transition: {{ duration: 950, easing: "cubic-out" }},
            frame: {{ duration: 950, redraw: false }}
          }});
        }});
      }});
    </script>
    """
    components.html(animated_chart_html, height=455)


with col_right:
    st.subheader("Credit Health Risk Gauge")
    prev_score = st.session_state.get("prev_credit_score", score)
    delta_val = score - prev_score
    st.session_state["prev_credit_score"] = score

    gauge_color = "#22C55E" if score >= 75 else ("#F59E0B" if score >= 50 else "#EF4444")
    arc_length = 408.41
    target_offset = arc_length * (1 - max(0, min(100, score)) / 100.0)

    delta_html = ""
    if delta_val > 0:
        delta_html = f'<div style="color:#22C55E; font-size:14px; font-weight:700; margin-top:2px;">▲ +{delta_val} pts</div>'
    elif delta_val < 0:
        delta_html = f'<div style="color:#EF4444; font-size:14px; font-weight:700; margin-top:2px;">▼ {delta_val} pts</div>'

    liquid_gauge_html = f"""
    <style>
      .gauge-deck {{
        background: rgba(128, 128, 128, 0.08);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(128, 128, 128, 0.25);
        border-radius: 12px;
        padding: 18px 16px 14px 16px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        font-family: 'Inter', sans-serif;
        transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease, background 0.22s ease;
      }}
      .gauge-deck:hover {{
        transform: translateY(-4px) scale(1.015);
        background: rgba(255, 255, 255, 0.08);
        border-color: rgba(56, 189, 248, 0.45);
        box-shadow: 0 10px 24px rgba(0, 0, 0, 0.45);
      }}
    </style>
    <div style="padding: 4px;">
      <div class="gauge-deck">
        <svg viewBox="0 0 380 205" width="100%" style="max-width:360px; overflow:visible;">
          <defs>
            <filter id="liquidGlow" x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation="4" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>
          <path d="M 60 175 A 130 130 0 0 1 320 175" fill="none" stroke="rgba(128, 128, 128, 0.08)" stroke-width="22" stroke-linecap="round"/>
          <path d="M 60 175 A 130 130 0 0 1 190 45" fill="none" stroke="rgba(239,68,68,0.22)" stroke-width="22" stroke-dasharray="204.2 408.41"/>
          <path d="M 190 45 A 130 130 0 0 1 281.9 83.1" fill="none" stroke="rgba(245,158,11,0.22)" stroke-width="22" stroke-dasharray="102.1 408.41"/>
          <path d="M 281.9 83.1 A 130 130 0 0 1 320 175" fill="none" stroke="rgba(34,197,94,0.22)" stroke-width="22" stroke-dasharray="102.1 408.41"/>
          <path id="liquidArc" d="M 60 175 A 130 130 0 0 1 320 175"
                fill="none" stroke="{gauge_color}" stroke-width="22" stroke-linecap="round"
                stroke-dasharray="{arc_length}" stroke-dashoffset="{arc_length}"
                filter="url(#liquidGlow)"
                style="transition: stroke-dashoffset 1.35s cubic-bezier(0.22, 1, 0.36, 1);" />
          <text x="36" y="180" text-anchor="end" fill="#64748B" font-size="13" font-weight="600">0</text>
          <text x="190" y="20" text-anchor="middle" fill="#64748B" font-size="13" font-weight="600">50</text>
          <text x="344" y="180" text-anchor="start" fill="#64748B" font-size="13" font-weight="600">100</text>
          <text id="scoreText" x="190" y="148" text-anchor="middle" fill="{gauge_color}" font-size="40" font-weight="800">0 / 100</text>

        </svg>
        {delta_html}
      </div>
    </div>
    <script>
      requestAnimationFrame(() => {{
        setTimeout(() => {{
          const arc = document.getElementById("liquidArc");
          if (arc) arc.style.strokeDashoffset = "{target_offset}";
        }}, 60);
      }});
      const targetScore = {score};
      const duration = 1200;
      const startTime = performance.now();
      const scoreEl = document.getElementById("scoreText");
      function animateCounter(now) {{
        const progress = Math.min((now - startTime) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        const current = Math.round(eased * targetScore);
        if (scoreEl) scoreEl.textContent = current + " / 100";
        if (progress < 1) requestAnimationFrame(animateCounter);
      }}
      requestAnimationFrame(animateCounter);
    </script>
    """
    components.html(liquid_gauge_html, height=245)

    pillar_html = ""
    for pillar, pts in result["sub_scores"].items():
        badge_color = "#EF4444" if pts < 0 else ("#22C55E" if pts >= 15 else "#F59E0B")
        pillar_html += f"""
        <div class="pillar-card">
            <span style="opacity:0.85;">{pillar}</span>
            <span style="font-weight:700; color:{badge_color};">{pts} pts</span>
        </div>
        """
    st.markdown(pillar_html, unsafe_allow_html=True)



# --- GST Reconciliation Summary Strip with Icon Badges ---
if gst_summary:
    st.subheader("🧾 GSTR-3B Turnover vs. Bank Credit Cross-Check")

    icon_gst_doc = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>'
    icon_bank_check = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="m9 12 2 2 4-4"/></svg>'
    icon_ratio = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><line x1="19" y1="5" x2="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/></svg>'

    g1, g2, g3 = st.columns(3)

    render_kpi_card(
        g1,
        "6-Month Reported GSTR-3B Sales",
        f"₹{gst_summary['total_gst']:,.0f}",
        icon_gst_doc,
        "rgba(99,102,241,0.18)",
        "#818CF8",
        "Filed Tax Returns",
        "rgba(148,163,184,0.14)",
        "#94A3B8",
    )

    render_kpi_card(
        g2,
        "6-Month Verified Bank Credits",
        f"₹{gst_summary['total_bank']:,.0f}",
        icon_bank_check,
        "rgba(14,165,233,0.18)",
        "#38BDF8",
        "Operating Inflows",
        "rgba(148,163,184,0.14)",
        "#94A3B8",
    )

    gst_tag = gst_summary["status"].split(":")[0]
    gst_bg = "rgba(34,197,94,0.16)" if gst_tag == "VERIFIED" else ("rgba(245,158,11,0.16)" if gst_tag == "WATCHLIST" else "rgba(239,68,68,0.16)")
    gst_fg = "#4ADE80" if gst_tag == "VERIFIED" else ("#FBBF24" if gst_tag == "WATCHLIST" else "#F87171")
    gst_prefix = "✓ " if gst_tag == "VERIFIED" else "⚠ "

    render_kpi_card(
        g3,
        "Bank-to-GST Realization Ratio",
        f"{gst_summary['ratio']*100:.1f}%",
        icon_ratio,
        gst_bg,
        gst_fg,
        f"{gst_prefix}{gst_tag}",
        gst_bg,
        gst_fg,
    )


st.divider()

# --- Automated Credit Assessment Memo (CAM) ---
st.subheader("📋 Automated Credit Assessment Memo (CAM)")
cam_col1, cam_col2 = st.columns(2)

icon_check_badge = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>'
icon_warn_badge = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>'

with cam_col1:
    strengths_items = "".join([f"<li>{s}</li>" for s in result["strengths"]]) if result["strengths"] else "<li style='color:#94A3B8; font-style:italic;'>No material strengths identified.</li>"
    st.markdown(f"""
    <div class="cam-deck">
        <div class="cam-header">
            <div class="kpi-icon-box" style="background:rgba(34,197,94,0.18); color:#4ADE80; width:34px; height:34px; min-width:34px;">
                {icon_check_badge}
            </div>
            <div class="cam-title">Key Credit Strengths</div>
        </div>
        <ul class="cam-list">
            {strengths_items}
        </ul>
    </div>
    """, unsafe_allow_html=True)

with cam_col2:
    reasons_items = "".join([f"<li>{r}</li>" for r in result["reasons"]]) if result["reasons"] else "<li style='color:#94A3B8; font-style:italic;'>No adverse risk flags triggered.</li>"
    st.markdown(f"""
    <div class="cam-deck">
        <div class="cam-header">
            <div class="kpi-icon-box" style="background:rgba(245,158,11,0.18); color:#FBBF24; width:34px; height:34px; min-width:34px;">
                {icon_warn_badge}
            </div>
            <div class="cam-title">Risk Factors & Policy Reason Codes</div>
        </div>
        <ul class="cam-list">
            {reasons_items}
        </ul>
    </div>
    """, unsafe_allow_html=True)

# Generate downloadable PDF CAM
st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)
pdf_bytes = generate_cam_pdf(borrower_name, result, rev_shock, rate_hike, gst_summary=gst_summary)
st.download_button(
    label="📄 Download Bank-Grade Credit Assessment Memo (PDF)",
    data=pdf_bytes,
    file_name=f"{borrower_name.replace(' ', '_')}_CAM_Report.pdf",
    mime="application/pdf",
)

# --- Red-Flag & Ledger Audit Tabs ---
st.divider()
tab1, tab2 = st.tabs(["🚨 Red-Flag & Governance Audit", "📑 Categorized Bank Ledger"])

with tab1:
    if result["red_flag_df"].empty:
        st.success("No bounced cheques, NACH returns, heavy ATM withdrawals, or circular transfers detected.")
    else:
        st.dataframe(
            result["red_flag_df"][["Date", "Narration", "Category", "Debit", "Credit", "Balance"]],
            use_container_width=True,
        )

with tab2:
    st.dataframe(
        result["tagged_df"][["Date", "Narration", "Category", "Debit", "Credit", "Balance"]],
        use_container_width=True,
    )
    csv_export = result["tagged_df"].to_csv(index=False).encode("utf-8")
    st.download_button(
        "📤 Export Standardized Transactions (CSV)",
        data=csv_export,
        file_name="standardized_bank_statement.csv",
        mime="text/csv",
    )
