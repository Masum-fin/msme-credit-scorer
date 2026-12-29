import numpy as np
import pandas as pd


def classify_transaction(row):
    """Tags each bank transaction into institutional underwriting categories."""
    narr = str(row["Narration"]).upper()
    debit = float(row["Debit"])
    credit = float(row["Credit"])

    # 1. Red-Flag Penal / Bounce Events
    if any(k in narr for k in ["RETURN", "BOUNCE", "INSUFFICIENT", "PENAL", "NON-MAINTENANCE"]):
        return "Red Flag / Bounce"

    # 2. Existing Debt Obligations (EMIs / NACH / ECS)
    if debit > 0 and any(k in narr for k in ["EMI", "LOAN", "NACH", "ECS", "BAJAJ", "LENDINGKART", "TATA CAPITAL", "OD INT"]):
        return "Debt / EMI Obligation"

    # 3. Cash Withdrawals / Leakage
    if debit > 0 and any(k in narr for k in ["ATM", "CASH WITHDRAWAL", "SELF"]):
        return "Cash / Owner Withdrawal"

    # 4. Tax / Statutory Payments
    if debit > 0 and any(k in narr for k in ["GST", "TDS", "INCOME TAX", "CHALLAN"]):
        return "Statutory / Tax Outflow"

    # 5. Operating Inflows vs. Outflows
    if credit > 0 and "OPENING BALANCE" not in narr:
        if any(k in narr for k in ["ACCOMMODATION", "ROUND TRF"]):
            return "Non-Operating / Circular Inflow"
        return "Operating Inflow"

    if debit > 0:
        if any(k in narr for k in ["ROUND TRF"]):
            return "Non-Operating / Circular Outflow"
        return "Operating Outflow"

    return "Opening / Non-Cash"


def detect_circular_transfers(df):
    """Flags matching Credit and Debit amounts occurring within 3 days (accommodation/window-dressing)."""
    credits = df[df["Credit"] >= 25000][["Date", "Credit", "Narration"]]
    debits = df[df["Debit"] >= 25000][["Date", "Debit", "Narration"]]
    circular_flags = []

    for _, c_row in credits.iterrows():
        matches = debits[
            (debits["Debit"] == c_row["Credit"])
            & ((debits["Date"] - c_row["Date"]).abs().dt.days <= 3)
        ]
        for _, d_row in matches.iterrows():
            circular_flags.append({
                "Date": c_row["Date"].strftime("%Y-%m-%d"),
                "Amount": c_row["Credit"],
                "Credit_Narration": c_row["Narration"],
                "Debit_Narration": d_row["Narration"],
            })
    return circular_flags


def analyze_credit_health(df, rev_shock_pct=0.0, rate_hike_bps=0):
    """
    Runs end-to-end MSME cash-flow underwriting and returns metrics, score,
    stress-tested DSCR, and Credit Assessment Memo (CAM) findings.
    """
    data = df.copy()
    data["Category"] = data.apply(classify_transaction, axis=1)
    data["Month"] = data["Date"].dt.to_period("M")

    # Monthly aggregation
    months = sorted(data["Month"].unique())
    num_months = max(len(months), 1)

    monthly_summary = []
    for m in months:
        m_df = data[data["Month"] == m]
        op_in = m_df[m_df["Category"] == "Operating Inflow"]["Credit"].sum()
        op_out = m_df[m_df["Category"].isin(["Operating Outflow", "Statutory / Tax Outflow"])]["Debit"].sum()
        emi_out = m_df[m_df["Category"] == "Debt / EMI Obligation"]["Debit"].sum()
        cash_wd = m_df[m_df["Category"] == "Cash / Owner Withdrawal"]["Debit"].sum()
        end_bal = m_df["Balance"].iloc[-1]

        monthly_summary.append({
            "Month": str(m),
            "Operating_Inflow": op_in,
            "Operating_Outflow": op_out,
            "EMI_Obligation": emi_out,
            "Cash_Withdrawal": cash_wd,
            "Net_Operating_CashFlow": op_in - op_out,
            "Ending_Balance": end_bal,
        })

    monthly_df = pd.DataFrame(monthly_summary)

    # Core Underwriting KPIs
    avg_monthly_inflow = monthly_df["Operating_Inflow"].mean()
    avg_monthly_outflow = monthly_df["Operating_Outflow"].mean()
    avg_monthly_emi = monthly_df["EMI_Obligation"].mean()
    avg_net_op_cf = monthly_df["Net_Operating_CashFlow"].mean()
    amb = monthly_df["Ending_Balance"].mean()

    # Inflow Volatility (Coefficient of Variation)
    inflow_std = monthly_df["Operating_Inflow"].std(ddof=0)
    inflow_cv = (inflow_std / avg_monthly_inflow) if avg_monthly_inflow > 0 else 1.0

    # Bounce / Return Count
    bounce_df = data[data["Category"] == "Red Flag / Bounce"]
    bounce_count = len(bounce_df[bounce_df["Narration"].str.upper().str.contains("RETURN|BOUNCE")])

    # Cash Leakage Ratio (ATM withdrawals as % of inflows)
    total_inflow = monthly_df["Operating_Inflow"].sum()
    total_cash_wd = monthly_df["Cash_Withdrawal"].sum()
    cash_withdrawal_ratio = (total_cash_wd / total_inflow) if total_inflow > 0 else 0.0

    # Circular Transfers
    circular_transfers = detect_circular_transfers(data)

    # Baseline Cash DSCR = Net Operating Cash Flow (Pre-Debt) / Monthly Debt Service
    if avg_monthly_emi > 0:
        dscr = avg_net_op_cf / avg_monthly_emi
    else:
        dscr = 3.0 if avg_net_op_cf > 0 else 0.0

    # Stress-Tested DSCR (incorporating revenue shock & rate hike impact on EMI)
    stressed_inflow = avg_monthly_inflow * (1 - rev_shock_pct / 100.0)
    stressed_net_cf = stressed_inflow - avg_monthly_outflow
    stressed_emi = avg_monthly_emi * (1 + (rate_hike_bps / 10000.0) * 2.5)  # ~2.5x duration sensitivity
    stressed_dscr = (stressed_net_cf / stressed_emi) if stressed_emi > 0 else (3.0 if stressed_net_cf > 0 else 0.0)

    # --- Proprietary 100-Point Credit Health Scorecard ---
    reasons = []
    strengths = []

    active_dscr = stressed_dscr if (rev_shock_pct > 0 or rate_hike_bps > 0) else dscr
    dscr_label = "Stressed DSCR" if (rev_shock_pct > 0 or rate_hike_bps > 0) else "Cash DSCR"

    # 1. Debt Service Capacity / DSCR (Max 35 pts)
    if active_dscr >= 2.0:
        dscr_score = 35
        strengths.append(f"Strong {dscr_label} of {active_dscr:.2f}x (well above 1.25x institutional threshold).")
    elif active_dscr >= 1.5:
        dscr_score = 28
        strengths.append(f"Healthy {dscr_label} of {active_dscr:.2f}x providing adequate debt coverage.")
    elif active_dscr >= 1.25:
        dscr_score = 20
        reasons.append(f"Moderate {dscr_label} ({active_dscr:.2f}x): tight cushion for incremental debt.")
    elif active_dscr >= 1.0:
        dscr_score = 10
        reasons.append(f"Borderline {dscr_label} ({active_dscr:.2f}x): operating cash flows barely cover existing EMIs.")
    else:
        dscr_score = 0
        reasons.append(f"Critical {dscr_label} Deficit ({active_dscr:.2f}x): operating cash flows insufficient to service current debt.")


    # 2. Banking Conduct & Bounce Track Record (Max 30 pts)
    if bounce_count == 0:
        conduct_score = 30
        strengths.append("Clean banking conduct with zero inward/outward cheque or NACH/ECS bounces.")
    elif bounce_count == 1:
        conduct_score = 18
        reasons.append("1 ECS/NACH return observed; requires borrower explanation.")
    elif bounce_count <= 3:
        conduct_score = 8
        reasons.append(f"High bounce frequency ({bounce_count} returns): signals recurring liquidity stress.")
    else:
        conduct_score = 0
        reasons.append(f"Severe banking delinquency ({bounce_count} cheque/ECS bounces): automatic policy red flag.")

    # 3. Cash-Flow Stability & Seasonality (Max 20 pts)
    if inflow_cv <= 0.20:
        stability_score = 20
        strengths.append(f"Highly predictable monthly collections (Volatility CV: {inflow_cv:.2f}).")
    elif inflow_cv <= 0.45:
        stability_score = 14
        reasons.append(f"Moderate seasonality in monthly inflows (Volatility CV: {inflow_cv:.2f}).")
    else:
        stability_score = 6
        reasons.append(f"High cash-flow volatility (CV: {inflow_cv:.2f}): lumpy revenue cycles increase default risk.")

    # 4. Liquidity Buffer / AMB-to-EMI Coverage (Max 15 pts)
    amb_coverage = (amb / avg_monthly_emi) if avg_monthly_emi > 0 else (amb / max(avg_monthly_outflow, 1))
    if amb_coverage >= 2.0:
        liquidity_score = 15
        strengths.append(f"Strong liquidity buffer (AMB of ₹{amb:,.0f} covers {amb_coverage:.1f}x monthly obligations).")
    elif amb_coverage >= 1.0:
        liquidity_score = 10
    else:
        liquidity_score = 3
        reasons.append(f"Thin liquidity reserve (AMB of ₹{amb:,.0f} is below 1 month of obligations).")

    # Governance Penalties (Cash leakage & Circular transactions)
    penalty = 0
    if cash_withdrawal_ratio > 0.20:
        penalty += 8
        reasons.append(f"High cash leakage: {cash_withdrawal_ratio*100:.1f}% of inflows withdrawn via ATM/self-cash.")
    if len(circular_transfers) > 0:
        penalty += 10
        reasons.append(f"Detected {len(circular_transfers)} potential circular/round-trip transfer(s) within 72 hours.")

    total_score = int(np.clip(dscr_score + conduct_score + stability_score + liquidity_score - penalty, 0, 100))

       # Risk Tier & Decisioning
    if total_score >= 75 and bounce_count == 0 and active_dscr >= 1.5:
        risk_tier = "Low Risk (Prime)"
        decision = "APPROVE — Eligible for Preferential Working Capital Limit"
    elif total_score >= 50 and active_dscr >= 1.15:
        risk_tier = "Moderate Risk (Standard)"
        decision = "CONDITIONAL APPROVAL — Approve with Capped Limit / Senior Credit Review"
    else:
        risk_tier = "High Risk (Sub-Prime / Watchlist)"
        decision = "DECLINE / REFER — High Default Probability Under Current Cash Flows"

        # Safe Working Capital Loan Limit Estimation (stress-adjusted)
    annualized_inflow = stressed_inflow * 12
    max_additional_emi = max(0.0, (stressed_net_cf / 1.25) - stressed_emi)
    capacity_based_limit = max_additional_emi / 0.0485
    turnover_based_limit = annualized_inflow * 0.20
    recommended_limit = round(min(capacity_based_limit, turnover_based_limit), -3) if total_score >= 50 else 0.0


    return {
        "score": total_score,
        "risk_tier": risk_tier,
        "decision": decision,
        "recommended_limit": recommended_limit,
        "kpis": {
            "avg_monthly_inflow": avg_monthly_inflow,
            "avg_monthly_outflow": avg_monthly_outflow,
            "avg_monthly_emi": avg_monthly_emi,
            "avg_net_op_cf": avg_net_op_cf,
            "amb": amb,
            "dscr": dscr,
            "stressed_dscr": stressed_dscr,
            "inflow_cv": inflow_cv,
            "bounce_count": bounce_count,
            "cash_withdrawal_ratio": cash_withdrawal_ratio,
        },
        "sub_scores": {
            "DSCR Capacity (35)": dscr_score,
            "Banking Conduct (30)": conduct_score,
            "Cash-Flow Stability (20)": stability_score,
            "Liquidity Buffer (15)": liquidity_score,
            "Governance Penalty": -penalty,
        },
        "strengths": strengths,
        "reasons": reasons,
        "monthly_df": monthly_df,
        "tagged_df": data,
        "red_flag_df": data[
            data["Category"].isin(
                [
                    "Red Flag / Bounce",
                    "Cash / Owner Withdrawal",
                    "Non-Operating / Circular Inflow",
                    "Non-Operating / Circular Outflow",
                ]
            )
        ],
        "circular_transfers": circular_transfers,
    }


if __name__ == "__main__":
    from parser import load_statement

    for name in ["healthy_manufacturer.csv", "seasonal_trader.csv", "distressed_retailer.csv"]:
        df = load_statement(f"sample_data/{name}")
        res = analyze_credit_health(df)
        print(f"\n--- {name.upper()} ({len(df)} txns) ---")
        print(
            f"Score: {res['score']}/100 | Tier: {res['risk_tier']} | DSCR: {res['kpis']['dscr']:.2f}x | Bounces: {res['kpis']['bounce_count']} | Limit: ₹{res['recommended_limit']:,.0f}"
        )

