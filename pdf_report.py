from fpdf import FPDF
from datetime import datetime

class CAMReport(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(20, 50, 90)
        self.cell(0, 8, "MSME CREDIT & CASH-FLOW ASSESSMENT MEMO (CAM)", new_x="LMARGIN", new_y="NEXT", align="C")
        self.set_font("Helvetica", "", 9)
        self.set_text_color(100, 100, 100)
        self.cell(0, 5, f"Generated on {datetime.now().strftime('%d %b %Y, %H:%M')} | Automated Cash-Flow Underwriting Engine", new_x="LMARGIN", new_y="NEXT", align="C")
        self.ln(4)
        self.set_draw_color(200, 200, 200)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f"Confidential Underwriting Summary - Page {self.page_no()}", align="C")

def clean_text(text):
    return str(text).replace("₹", "INR ").replace("≥", ">=").replace("—", "-").encode("latin-1", "replace").decode("latin-1")

def generate_cam_pdf(borrower_name, result, rev_shock, rate_hike, gst_summary=None):
    pdf = CAMReport()
    pdf.add_page()
    kpis = result["kpis"]

    pdf.set_fill_color(240, 244, 248)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 8, clean_text(f"  1. BORROWER & UNDERWRITING VERDICT: {borrower_name.upper()}"), new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.ln(2)

    summary_rows = [
        ("Credit Health Score:", f"{result['score']} / 100  ({result['risk_tier']})"),
        ("Underwriting Decision:", result["decision"]),
        ("Recommended WC Limit:", f"INR {result['recommended_limit']:,.0f}  (24M Term @ 15% p.a. benchmark)"),
    ]
    for label, val in summary_rows:
        pdf.set_x(10)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(55, 6, clean_text(label))
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 6, clean_text(val), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_x(10)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, "  2. KEY CASH-FLOW & DEBT SERVICE METRICS (MONTHLY AVERAGES)", new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.ln(2)

    metrics = [
        ("Avg Monthly Operating Inflow", f"INR {kpis['avg_monthly_inflow']:,.2f}", "Baseline Cash DSCR", f"{kpis['dscr']:.2f}x"),
        ("Avg Monthly Operating Outflow", f"INR {kpis['avg_monthly_outflow']:,.2f}", f"Stressed DSCR (-{rev_shock}% / +{rate_hike}bps)", f"{kpis['stressed_dscr']:.2f}x"),
        ("Net Operating Cash Flow", f"INR {kpis['avg_net_op_cf']:,.2f}", "Inflow Volatility (CV)", f"{kpis['inflow_cv']:.2f}"),
        ("Existing Monthly EMI Burden", f"INR {kpis['avg_monthly_emi']:,.2f}", "Cheque / ECS Bounces", f"{kpis['bounce_count']}"),
        ("Average Monthly Balance (AMB)", f"INR {kpis['amb']:,.2f}", "ATM Cash Leakage Ratio", f"{kpis['cash_withdrawal_ratio']*100:.1f}%"),
    ]

    pdf.set_font("Helvetica", "", 9)
    for m1, v1, m2, v2 in metrics:
        pdf.set_x(10)
        pdf.cell(52, 6, clean_text(m1), border=1)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(43, 6, clean_text(v1), border=1)
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(55, 6, clean_text(m2), border=1)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(40, 6, clean_text(v2), border=1, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
    pdf.ln(4)

    if gst_summary:
        pdf.set_x(10)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 8, "  3. GSTR-3B TURNOVER VS. BANK CREDIT RECONCILIATION", new_x="LMARGIN", new_y="NEXT", fill=True)
        pdf.ln(2)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_x(10)
        pdf.cell(0, 6, clean_text(f"Reported 6-Month GSTR-3B Turnover : INR {gst_summary['total_gst']:,.2f}"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_x(10)
        pdf.cell(0, 6, clean_text(f"Verified Bank Operating Credits   : INR {gst_summary['total_bank']:,.2f}"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_x(10)
        pdf.cell(0, 6, clean_text(f"Bank-to-GST Realization Ratio     : {gst_summary['ratio']*100:.1f}%  |  Status: {gst_summary['status']}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)

    sec_num = 4 if gst_summary else 3
    pdf.set_x(10)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, f"  {sec_num}. CREDIT STRENGTHS & POLICY REASON CODES", new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.ln(2)

    pdf.set_x(10)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "Key Credit Strengths:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    if result["strengths"]:
        for s in result["strengths"]:
            pdf.set_x(10)
            pdf.multi_cell(190, 5, clean_text(f"  [+] {s}"))
    else:
        pdf.set_x(10)
        pdf.cell(0, 5, "  - No material strengths identified.", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_x(10)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "Risk Flags, Mitigants & Rejection Reason Codes:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    if result["reasons"]:
        for r in result["reasons"]:
            pdf.set_x(10)
            pdf.multi_cell(190, 5, clean_text(f"  [!] {r}"))
    else:
        pdf.set_x(10)
        pdf.cell(0, 5, "  - None. Clean cash-flow conduct.", new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())
