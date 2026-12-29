import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from parser import load_statement
from scoring_engine import analyze_credit_health

st.set_page_config(
    page_title="MSME Credit & Cash-Flow Health Scorer",
    page_icon="🏦",
    layout="wide",
)

# --- Header ---
st.title("🏦 Automated MSME Credit & Cash-Flow Health Scorer")
st.caption(
    "Cash-Flow Underwriting Engine for Indian MSMEs, DSAs & Credit Analysts | Built by Masum Hassan Khan"
)

# --- Sidebar: Data Input & Stress Testing ---
with st.sidebar:
    st.header("1. Upload Bank Statement")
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
        pdf_password = st.text_input(
            "PDF Password (if encrypted)", type="password"
        )

    st.divider()
    st.header("2. Sensitivity & Stress Testing")
    rev_shock = st.slider(
        "Simulate Monthly Revenue Drop (%)", min_value=0, max_value=50, value=0, step=5
    )
    rate_hike = st.slider(
        "Simulate Interest Rate Hike (bps)", min_value=0, max_value=500, value=0, step=50
    )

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

# --- Decision Banner ---
score = result["score"]
if score >= 75:
    st.success(f"**Borrower:** {borrower_name} | **Underwriting Decision:** {result['decision']}")
elif score >= 50:
    st.warning(f"**Borrower:** {borrower_name} | **Underwriting Decision:** {result['decision']}")
else:
    st.error(f"**Borrower:** {borrower_name} | **Underwriting Decision:** {result['decision']}")

# --- Top KPI Row ---
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Credit Health Score", f"{score} / 100", result["risk_tier"])
c2.metric("Cash-Flow DSCR", f"{kpis['dscr']:.2f}x", f"Stressed: {kpis['stressed_dscr']:.2f}x")
c3.metric("Avg Monthly Balance", f"₹{kpis['amb']:,.0f}")
c4.metric("Cheque / ECS Bounces", f"{kpis['bounce_count']}", "Red Flag" if kpis["bounce_count"] > 0 else "Clean", delta_color="inverse")
c5.metric("Recommended WC Limit", f"₹{result['recommended_limit']:,.0f}")

st.divider()

# --- Charts Row ---
col_left, col_right = st.columns([3, 2])

with col_left:
    st.subheader("Monthly Cash-Flow & Debt Service Trajectory")
    m_df = result["monthly_df"]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=m_df["Month"], y=m_df["Operating_Inflow"], name="Operating Inflows", marker_color="#2E86AB"))
    fig.add_trace(go.Bar(x=m_df["Month"], y=m_df["Operating_Outflow"], name="Operating Outflows", marker_color="#F18F01"))
    fig.add_trace(go.Scatter(x=m_df["Month"], y=m_df["EMI_Obligation"], name="Debt / EMI Service", mode="lines+markers", line=dict(color="#C73E1D", width=3)))
    fig.update_layout(barmode="group", height=360, margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.subheader("Underwriting Pillar Breakdown")
    sub_df = pd.DataFrame({
        "Pillar": list(result["sub_scores"].keys()),
        "Points": list(result["sub_scores"].values()),
    })
    fig2 = px.bar(
        sub_df,
        x="Points",
        y="Pillar",
        orientation="h",
        text="Points",
        color="Points",
        color_continuous_scale="RdYlGn",
    )
    fig2.update_layout(height=360, margin=dict(l=10, r=10, t=20, b=10), showlegend=False, coloraxis_showscale=False)
    st.plotly_chart(fig2, use_container_width=True)

# --- Automated Credit Assessment Memo (CAM) ---
st.subheader("📋 Automated Credit Assessment Memo (CAM)")
cam_col1, cam_col2 = st.columns(2)

with cam_col1:
    st.markdown("**✅ Key Credit Strengths**")
    if result["strengths"]:
        for s in result["strengths"]:
            st.markdown(f"- {s}")
    else:
        st.markdown("- *No material credit strengths identified.*")

with cam_col2:
    st.markdown("**⚠️ Risk Factors & Policy Reason Codes**")
    if result["reasons"]:
        for r in result["reasons"]:
            st.markdown(f"- {r}")
    else:
        st.markdown("- *No adverse risk flags triggered.*")

# Generate downloadable text CAM
cam_text = f"""CREDIT ASSESSMENT MEMO (CAM) — MSME CASH-FLOW UNDERWRITING
============================================================
Borrower Name          : {borrower_name}
Credit Health Score    : {score}/100 ({result['risk_tier']})
Underwriting Decision  : {result['decision']}
Recommended Loan Limit : INR {result['recommended_limit']:,.0f}

KEY FINANCIAL METRICS (MONTHLY AVERAGES)
------------------------------------------------------------
Avg Operating Inflow   : INR {kpis['avg_monthly_inflow']:,.2f}
Avg Operating Outflow  : INR {kpis['avg_monthly_outflow']:,.2f}
Net Operating CashFlow : INR {kpis['avg_net_op_cf']:,.2f}
Existing Debt / EMIs   : INR {kpis['avg_monthly_emi']:,.2f}
Average Monthly Bal.   : INR {kpis['amb']:,.2f}
Baseline Cash DSCR     : {kpis['dscr']:.2f}x
Stressed Cash DSCR     : {kpis['stressed_dscr']:.2f}x (at -{rev_shock}% rev, +{rate_hike} bps)
Inflow Volatility (CV) : {kpis['inflow_cv']:.2f}
Cheque/ECS Bounces     : {kpis['bounce_count']}
ATM Cash Leakage Ratio : {kpis['cash_withdrawal_ratio']*100:.1f}%

STRENGTHS:
{chr(10).join(['- ' + s for s in result['strengths']]) if result['strengths'] else '- None'}

RISK FLAGS & REASON CODES:
{chr(10).join(['- ' + r for r in result['reasons']]) if result['reasons'] else '- None'}
"""

st.download_button(
    label="📥 Download Credit Assessment Memo (CAM.txt)",
    data=cam_text,
    file_name=f"{borrower_name.replace(' ', '_')}_CAM_Report.txt",
    mime="text/plain",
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
