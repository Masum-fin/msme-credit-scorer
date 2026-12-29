# 🏦 Automated MSME Credit & Cash-Flow Health Scorer

An automated cash-flow underwriting and credit-scoring web application built for Indian MSMEs, Loan Agents (DSAs), and Credit Analysts.

### Key Capabilities
- **Multi-Format Ingestion:** Parses CSV and digital/password-protected Indian bank statement PDFs (`pdfplumber`), normalizing varied bank schemas into a unified ledger.
- **Automated Cash-Flow Forensics:** Classifies operating inflows/outflows, existing EMI/NACH/ECS obligations, statutory tax payments, cheque/ECS returns, ATM cash leakage, and 72-hour circular/round-trip transfers.
- **100-Point Credit Scorecard & Limit Sizing:** Evaluates Debt Service Capacity (Cash DSCR), Banking Conduct, Inflow Volatility (CV), and Liquidity Buffers (AMB) to recommend safe working capital limits.
- **Interactive Stress Testing & CAM Generation:** Simulates revenue shocks and interest rate hikes in real time and exports a structured Credit Assessment Memo (CAM).
