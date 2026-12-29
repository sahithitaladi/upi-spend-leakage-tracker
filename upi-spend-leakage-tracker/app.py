import os
import tempfile
import streamlit as st
import pandas as pd
import plotly.express as px

from src.cleaner import load_and_clean
from src.analyzer import detect_recurring_subscriptions, detect_anomalies

st.set_page_config(
    page_title="RupeePulse | UPI Spend Intelligence",
    page_icon="◆",
    layout="wide",
)

# Editorial fintech CSS
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }
    .brand-header {
        display: flex;
        align-items: center;
        gap: 14px;
        margin-bottom: 6px;
    }
    .brand-title {
        font-size: 2rem;
        font-weight: 700;
        color: #111827;
        letter-spacing: -0.02em;
        margin: 0;
        line-height: 1.1;
    }
    .brand-sub {
        color: #4B5563;
        font-size: 0.98rem;
        margin-bottom: 1.8rem;
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 10px;
        padding: 16px 20px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03);
    }
    div[data-testid="stMetricLabel"] {
        color: #6B7280;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    div[data-testid="stMetricValue"] {
        color: #111827;
        font-size: 1.65rem;
        font-weight: 700;
    }
    .summary-card {
        background-color: #FFFFFF;
        border-left: 4px solid #0F766E;
        border-top: 1px solid #E5E7EB;
        border-right: 1px solid #E5E7EB;
        border-bottom: 1px solid #E5E7EB;
        border-radius: 8px;
        padding: 20px 24px;
        margin-top: 12px;
    }
    .summary-card h4 {
        color: #111827;
        margin-top: 0;
        margin-bottom: 10px;
        font-weight: 700;
    }
    .summary-card p {
        color: #374151;
        margin-bottom: 6px;
        font-size: 0.96rem;
        line-height: 1.5;
    }
    .empty-state {
        background-color: #FFFFFF;
        border: 1px dashed #CBD5E1;
        border-radius: 10px;
        padding: 36px 24px;
        text-align: center;
        color: #475569;
        margin-top: 16px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Brand Logo + Header
st.markdown(
    """
    <div class="brand-header">
        <svg width="42" height="42" viewBox="0 0 42 42" fill="none" xmlns="http://www.w3.org/2000/svg">
            <rect width="42" height="42" rx="10" fill="#111827"/>
            <path d="M10 25L16.5 18.5L22 23L31 13" stroke="#14B8A6" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
            <circle cx="31" cy="13" r="3" fill="#F8FAFC"/>
        </svg>
        <h1 class="brand-title">RupeePulse</h1>
    </div>
    <p class="brand-sub">UPI &amp; Bank Statement Spend-Leakage, Subscription Audit, and Anomaly Intelligence</p>
    """,
    unsafe_allow_html=True,
)

uploaded_file = st.file_uploader(
    "Upload bank or UPI statement (XLSX, XLS, or CSV — up to 500 MB)",
    type=["xlsx", "xls", "csv"],
)

if uploaded_file is not None:
    suffix = os.path.splitext(uploaded_file.name)[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.getbuffer())
        temp_path = tmp.name

    try:
        with st.spinner("Parsing and auditing statement..."):
            raw_df = load_and_clean(temp_path)
    except KeyError as e:
        st.error(
            f"Column missing in uploaded file: {e}. Ensure your statement includes Date, Description, Amount, and Type columns."
        )
        st.stop()
    except Exception as e:
        st.error(f"Could not read the uploaded file. Details: {e}")
        st.stop()
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    if raw_df.empty:
        st.warning("No valid transactions were found after cleaning the file.")
        st.stop()

    # Sidebar Controls (Month Filter + Anomaly Sensitivity)
    st.sidebar.markdown("### Audit Controls")
    all_months = sorted(raw_df["Month"].unique())
    selected_months = st.sidebar.multiselect(
        "Filter by Month",
        options=all_months,
        default=all_months,
    )
    contamination = st.sidebar.slider(
        "Anomaly Sensitivity (%)", min_value=1, max_value=10, value=2
    ) / 100.0
    st.sidebar.caption(
        "Lower sensitivity isolates only extreme outliers. Higher values flag moderately unusual debits."
    )

    if not selected_months:
        st.warning("Select at least one month from the sidebar to view analytics.")
        st.stop()

    df = raw_df[raw_df["Month"].isin(selected_months)].copy()

    # Run Analysis
    recurring_df = detect_recurring_subscriptions(df)
    flagged_subs = recurring_df[recurring_df["Detected_Recurring"] == True]
    analyzed_df = detect_anomalies(df, contamination=contamination)
    anomalies_df = analyzed_df[analyzed_df["Detected_Anomaly"] == True]

    debits_only = df[df["Type"].str.lower() == "debit"]
    total_debit = debits_only["Amount"].sum()
    total_credit = df[df["Type"].str.lower() == "credit"]["Amount"].sum()
    total_leakage = flagged_subs["Amount"].sum()
    num_anomalies = len(anomalies_df)
    net_cashflow = total_credit - total_debit

    # KPI Row
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Spend (Debits)", f"₹{total_debit:,.2f}")
    c2.metric("Total Income (Credits)", f"₹{total_credit:,.2f}")
    c3.metric("Recurring Leakage", f"₹{total_leakage:,.2f}")
    c4.metric("Anomalies Flagged", f"{num_anomalies}")

    st.markdown("<br>", unsafe_allow_html=True)

    # Charts Row
    left, right = st.columns(2)
    palette = ["#0F766E", "#111827", "#334155", "#64748B", "#0D9488", "#94A3B8", "#B45309"]

    with left:
        st.markdown("#### Spend Distribution by Category")
        cat_sum = (
            debits_only.groupby("Category", as_index=False)["Amount"]
            .sum()
            .sort_values("Amount", ascending=False)
        )
        fig_cat = px.pie(
            cat_sum,
            names="Category",
            values="Amount",
            hole=0.52,
            color_discrete_sequence=palette,
        )
        fig_cat.update_layout(
            margin=dict(t=10, b=10, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend_title_text="",
        )
        st.plotly_chart(fig_cat, use_container_width=True)

    with right:
        st.markdown("#### Monthly Debit Trend")
        month_sum = debits_only.groupby("Month", as_index=False)["Amount"].sum()
        fig_month = px.bar(
            month_sum,
            x="Month",
            y="Amount",
            text_auto=".2s",
            color_discrete_sequence=["#0F766E"],
        )
        fig_month.update_layout(
            margin=dict(t=10, b=10, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis_title="",
            yaxis_title="Amount (₹)",
        )
        st.plotly_chart(fig_month, use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Detailed Tabs
    tab1, tab2, tab3 = st.tabs([
        "Recurring Subscriptions",
        "Flagged Anomalies",
        "Transaction Ledger",
    ])

    with tab1:
        if flagged_subs.empty:
            st.info("No recurring subscriptions detected across 3 or more months.")
        else:
            summary_subs = (
                flagged_subs.groupby(["Clean Merchant", "Amount"], as_index=False)["Month"]
                .nunique()
                .rename(columns={"Month": "Months Active"})
                .sort_values("Amount", ascending=False)
            )
            summary_subs["Estimated Annual Cost (₹)"] = (summary_subs["Amount"] * 12).round(2)
            st.dataframe(summary_subs, use_container_width=True, hide_index=True)

    with tab2:
        if anomalies_df.empty:
            st.info("No anomalies detected at the current sensitivity setting.")
        else:
            st.dataframe(
                anomalies_df[[
                    "Date", "Clean Merchant", "Category", "Amount", "Anomaly_Reason", "Description"
                ]].sort_values("Amount", ascending=False),
                use_container_width=True,
                hide_index=True,
            )

    with tab3:
        st.dataframe(df, use_container_width=True, hide_index=True)

    # Executive Summary + Download Report
    st.markdown("<br>", unsafe_allow_html=True)
    top_cat_name = cat_sum.iloc[0]["Category"] if not cat_sum.empty else "N/A"
    top_cat_amt = cat_sum.iloc[0]["Amount"] if not cat_sum.empty else 0.0
    top_cat_pct = (top_cat_amt / total_debit * 100) if total_debit > 0 else 0.0
    savings_rate = (net_cashflow / total_credit * 100) if total_credit > 0 else 0.0
    num_unique_subs = (
        flagged_subs["Clean Merchant"].nunique() if not flagged_subs.empty else 0
    )
    anomaly_total = anomalies_df["Amount"].sum() if not anomalies_df.empty else 0.0
    cashflow_status = "surplus" if net_cashflow >= 0 else "deficit"

    st.markdown(
        f"""
        <div class="summary-card">
            <h4>Executive Statement Summary</h4>
            <p><strong>Cashflow Position:</strong> Across <strong>{len(df):,}</strong> processed transactions ({len(selected_months)} month(s)), total inflows were <strong>₹{total_credit:,.2f}</strong> against outflows of <strong>₹{total_debit:,.2f}</strong>, leaving a net {cashflow_status} of <strong>₹{abs(net_cashflow):,.2f}</strong> (savings rate: <strong>{savings_rate:.1f}%</strong>).</p>
            <p><strong>Primary Spend Driver:</strong> <strong>{top_cat_name}</strong> accounted for the largest share of expenses at <strong>₹{top_cat_amt:,.2f}</strong> (<strong>{top_cat_pct:.1f}%</strong> of total debits).</p>
            <p><strong>Subscription Leakage:</strong> <strong>{num_unique_subs}</strong> recurring subscription merchant(s) were detected (within 5% amount tolerance), totaling <strong>₹{total_leakage:,.2f}</strong> during the analyzed period.</p>
            <p><strong>Anomaly Exposure:</strong> <strong>{num_anomalies}</strong> unusual debit transaction(s) amounting to <strong>₹{anomaly_total:,.2f}</strong> were flagged using category-aware Z-score and Isolation Forest scoring.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)
    # Prepare combined CSV audit export
    export_df = analyzed_df.copy()
    sub_keys = set(zip(flagged_subs["Date"], flagged_subs["Clean Merchant"], flagged_subs["Amount"]))
    export_df["Is_Recurring"] = [
        row_key in sub_keys
        for row_key in zip(export_df["Date"], export_df["Clean Merchant"], export_df["Amount"])
    ]
    csv_bytes = export_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download Full Audit Report (CSV)",
        data=csv_bytes,
        file_name="rupeepulse_audit_report.csv",
        mime="text/csv",
    )

else:
    st.markdown(
        """
        <div class="empty-state">
            <h4 style="color:#111827; margin-bottom:8px;">Ready for Statement Analysis</h4>
            <p style="margin:0;">Select or drag an exported bank or UPI statement (.xlsx, .xls, or .csv) above to generate a full spend-leakage, subscription, and anomaly report. Files are processed locally in your session.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )