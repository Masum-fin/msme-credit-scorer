import re
import pandas as pd
import pdfplumber


def clean_amount(val):
    """Converts Indian formatted currency strings (e.g. '1,45,000.00 Cr') to float."""
    if pd.isna(val) or val is None:
        return 0.0
    text = str(val).replace(",", "").replace("Cr", "").replace("Dr", "").replace("INR", "").strip()
    if text in ["", "-", "None", "nan"]:
        return 0.0
    try:
        return float(text)
    except ValueError:
        return 0.0


def standardize_columns(df):
    """Maps varying Indian bank column names (HDFC, SBI, ICICI, etc.) to a 5-column standard."""
    col_map = {}
    for col in df.columns:
        c = str(col).lower().strip()
        if "date" in c and "value" not in c and "Date" not in col_map.values():
            col_map[col] = "Date"
        elif any(k in c for k in ["narration", "description", "remark", "particular", "detail"]):
            col_map[col] = "Narration"
        elif any(k in c for k in ["debit", "withdrawal", "dr"]):
            col_map[col] = "Debit"
        elif any(k in c for k in ["credit", "deposit", "cr"]):
            col_map[col] = "Credit"
        elif "balance" in c:
            col_map[col] = "Balance"

    df = df.rename(columns=col_map)
    required = ["Date", "Narration", "Debit", "Credit", "Balance"]
    missing = [r for r in required if r not in df.columns]
    if missing:
        raise ValueError(f"Could not detect required columns: {missing}. Found: {list(df.columns)}")

    df = df[required].copy()
    df["Date"] = pd.to_datetime(df["Date"], format="mixed", dayfirst=False, errors="coerce")
    df = df.dropna(subset=["Date"]).reset_index(drop=True)
    df["Narration"] = df["Narration"].astype(str).str.strip()

    for col in ["Debit", "Credit", "Balance"]:
        df[col] = df[col].apply(clean_amount)

    return df


def parse_csv(file_source):
    """Reads and standardizes a CSV bank statement."""
    raw_df = pd.read_csv(file_source)
    return standardize_columns(raw_df)


def parse_pdf(pdf_file, password=None):
    """Extracts and standardizes transaction tables from digital Indian bank PDFs."""
    all_rows = []
    with pdfplumber.open(pdf_file, password=password or "") as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    if row and any(row):
                        cleaned = [cell.replace("\n", " ").strip() if cell else "" for cell in row]
                        all_rows.append(cleaned)

    if not all_rows:
        raise ValueError("No readable tables found. Ensure the PDF is a digital bank statement (not a scanned photo).")

    header_idx = None
    for i, row in enumerate(all_rows):
        row_str = " ".join(row).lower()
        if "date" in row_str and "balance" in row_str:
            header_idx = i
            break

    if header_idx is None:
        raise ValueError("Could not locate standard bank header row (Date & Balance) in PDF.")

    headers = all_rows[header_idx]
    data_rows = all_rows[header_idx + 1:]

    # Merge multi-line narrations onto their parent transaction row
    date_pattern = re.compile(r"\d{2}[-/]\d{2}[-/]\d{2,4}|\d{4}[-/]\d{2}[-/]\d{2}")
    merged_rows = []
    date_col_idx = next((i for i, h in enumerate(headers) if "date" in h.lower() and "value" not in h.lower()), 0)
    narr_col_idx = next((i for i, h in enumerate(headers) if any(k in h.lower() for k in ["narration", "description", "remark", "particular"])), 1)

    for row in data_rows:
        if len(row) < len(headers):
            continue
        if date_pattern.search(str(row[date_col_idx])):
            merged_rows.append(row[:len(headers)])
        elif merged_rows and len(row) > narr_col_idx and row[narr_col_idx]:
            merged_rows[-1][narr_col_idx] += " " + row[narr_col_idx]

    raw_df = pd.DataFrame(merged_rows, columns=headers)
    return standardize_columns(raw_df)


def load_statement(file_source, filename=None, password=None):
    """Unified entry point for CSV or PDF bank statements."""
    name = (filename or str(file_source)).lower()
    if name.endswith(".pdf"):
        return parse_pdf(file_source, password=password)
    return parse_csv(file_source)


if __name__ == "__main__":
    # Quick verification test on our 3 sample files
    for sample in ["healthy_manufacturer.csv", "seasonal_trader.csv", "distressed_retailer.csv"]:
        df = load_statement(f"sample_data/{sample}")
        print(f"✅ Parsed {sample}: {len(df)} transactions | Closing Balance: ₹{df['Balance'].iloc[-1]:,.2f}")
