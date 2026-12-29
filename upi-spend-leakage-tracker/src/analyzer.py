import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest


def detect_recurring_subscriptions(df: pd.DataFrame, tolerance: float = 0.05) -> pd.DataFrame:
    """
    Okate merchant ki, +/- 5% amount tolerance tho, kanisam 3 separate months lo
    debit ayithe daani Recurring Subscription / Spend Leakage ga flag chestundi.
    """
    debits = df[df["Type"].str.lower() == "debit"].copy()
    if debits.empty:
        debits["Detected_Recurring"] = False
        return debits

    # Group by merchant and check median amount consistency
    merchant_stats = (
        debits.groupby("Clean Merchant")
        .agg(
            Months_Seen=("Month", "nunique"),
            Median_Amount=("Amount", "median"),
        )
        .reset_index()
    )

    recurring_merchants = set(
        merchant_stats[merchant_stats["Months_Seen"] >= 3]["Clean Merchant"]
    )

    debits = debits.merge(
        merchant_stats[["Clean Merchant", "Median_Amount"]],
        on="Clean Merchant",
        how="left",
    )

    within_tolerance = (
        np.abs(debits["Amount"] - debits["Median_Amount"])
        <= (debits["Median_Amount"] * tolerance)
    )
    debits["Detected_Recurring"] = (
        debits["Clean Merchant"].isin(recurring_merchants) & within_tolerance
    )
    return debits


def detect_anomalies(df: pd.DataFrame, contamination: float = 0.02) -> pd.DataFrame:
    """
    Category-aware anomaly detection:
    1. Isolation Forest global debit outliers +
    2. Category-wise Z-score (so high spend in a typically low-spend category gets flagged).
    """
    result = df.copy()
    result["Detected_Anomaly"] = False
    result["Anomaly_Reason"] = ""

    debit_mask = result["Type"].str.lower() == "debit"
    debits = result.loc[debit_mask].copy()

    if len(debits) < 10:
        return result

    # 1. Category-wise mean & std (Z-score)
    cat_stats = debits.groupby("Category")["Amount"].agg(["mean", "std"]).reset_index()
    debits = debits.merge(cat_stats, on="Category", how="left")
    debits["std"] = debits["std"].replace(0, np.nan).fillna(debits["Amount"].std() or 1.0)
    debits["Category_Z"] = (debits["Amount"] - debits["mean"]) / debits["std"]

    # 2. Isolation Forest on [Amount, Category_Z]
    features = debits[["Amount", "Category_Z"]].fillna(0)
    model = IsolationForest(contamination=contamination, random_state=42)
    iso_preds = model.fit_predict(features)

    # Combine flags & assign clear reason
    is_iso = iso_preds == -1
    is_cat_spike = debits["Category_Z"] > 2.5
    flagged = is_iso | is_cat_spike

    reasons = []
    for iso_f, z_f, z_val in zip(is_iso, is_cat_spike, debits["Category_Z"]):
        if iso_f and z_f:
            reasons.append("Extreme outlier & Category spike")
        elif z_f:
            reasons.append(f"High for category ({z_val:.1f}x std)")
        elif iso_f:
            reasons.append("Unusual transaction amount")
        else:
            reasons.append("")

    result.loc[debit_mask, "Detected_Anomaly"] = flagged.values
    result.loc[debit_mask, "Anomaly_Reason"] = reasons
    return result