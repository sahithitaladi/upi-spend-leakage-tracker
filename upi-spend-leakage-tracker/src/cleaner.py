import re
import pandas as pd

# Keyword -> (Clean Merchant Name, Category)
MERCHANT_RULES = {
    "SWIGGY": ("Swiggy", "Food & Dining"),
    "ZOMATO": ("Zomato", "Food & Dining"),
    "CHAI": ("Chai Point", "Food & Dining"),
    "UBER": ("Uber", "Travel & Commute"),
    "RAPIDO": ("Rapido", "Travel & Commute"),
    "DMART": ("DMart", "Groceries"),
    "BLINKIT": ("Blinkit", "Groceries"),
    "AMAZON": ("Amazon", "Shopping"),
    "FLIPKART": ("Flipkart", "Shopping"),
    "MYNTRA": ("Myntra", "Shopping"),
    "CROMA": ("Croma Electronics", "Shopping"),
    "APOLLO": ("Apollo Pharmacy", "Health & Wellness"),
    "BESCOM": ("Electricity Bill", "Bills & Utilities"),
    "NETFLIX": ("Netflix", "Subscriptions"),
    "SPOTIFY": ("Spotify", "Subscriptions"),
    "ICLOUD": ("Apple iCloud", "Subscriptions"),
    "APPLE": ("Apple iCloud", "Subscriptions"),
    "JIOFIBER": ("JioFiber", "Subscriptions"),
    "HOTSTAR": ("Disney+ Hotstar", "Subscriptions"),
    "YTPREMIUM": ("YouTube Premium", "Subscriptions"),
    "STIPEND": ("Monthly Stipend", "Income"),
    "CASHBACK": ("UPI Cashback", "Income"),
}


def extract_merchant_and_category(description: str):
    desc_upper = str(description).upper()
    for keyword, (merchant, category) in MERCHANT_RULES.items():
        if keyword in desc_upper:
            return merchant, category

    # Fallback: UPI/DR/123456/MERCHANT/BANK -> MERCHANT extract cheyadam
    match = re.search(r"UPI/(?:DR|CR)/\d+/([A-Z0-9\s]+)", desc_upper)
    if match:
        return match.group(1).strip().title(), "Other"
    return "Unknown", "Other"


def load_and_clean(file_path: str) -> pd.DataFrame:
    if file_path.endswith(".xlsx") or file_path.endswith(".xls"):
        with pd.ExcelFile(file_path) as xls:
            sheet_to_read = "Transactions" if "Transactions" in xls.sheet_names else 0
            df = pd.read_excel(xls, sheet_name=sheet_to_read)
    else:
        df = pd.read_csv(file_path)

    # Normalize column names safely
    df.columns = [c.strip() for c in df.columns]
    if "Amount (₹)" in df.columns:
        df = df.rename(columns={"Amount (₹)": "Amount"})

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce")
    df = df.dropna(subset=["Date", "Amount"]).copy()

    # Description nunchi Clean Merchant & Category extract cheyadam
    extracted = df["Description"].apply(extract_merchant_and_category)
    df["Clean Merchant"] = extracted.apply(lambda x: x[0])
    df["Category"] = extracted.apply(lambda x: x[1])

    df["Month"] = df["Date"].dt.to_period("M").astype(str)
    return df.sort_values("Date").reset_index(drop=True)