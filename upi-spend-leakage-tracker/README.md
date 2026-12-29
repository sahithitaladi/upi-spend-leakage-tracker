# RupeePulse — UPI Spend-Leakage & Anomaly Intelligence
**Live Demo:** [RupeePulse on Streamlit Cloud](https://upi-spend-leakage-tracker-by-sahithi.streamlit.app/)
An interactive fintech analytics dashboard built with **Python, Streamlit, Plotly, and Scikit-learn** that audits UPI/bank statement exports (`.xlsx`, `.xls`, `.csv`) to uncover recurring subscription leakage and flag unusual debit transactions.

## Key Features
- **Automated Statement Cleaning (`src/cleaner.py`):** Parses messy UPI/bank narration strings using regex and rule-based mapping to extract clean merchant names and spending categories.
- **Recurring Subscription Audit (`src/analyzer.py`):** Detects recurring debits across 3+ months using a **5% amount tolerance** to catch silent subscription price changes and estimates annual leakage.
- **Hybrid Anomaly Detection (`src/analyzer.py`):** Combines **Isolation Forest** with **category-aware Z-scores** to flag both extreme overall outliers and unusual spikes within low-spend categories.
- **Interactive Fintech Dashboard (`app.py`):** Features a clean editorial Off-White / Charcoal / Emerald UI with custom SVG branding, sidebar month filters, interactive Plotly charts, an executive summary, and a **downloadable CSV audit report**.

## Tech Stack
- **Frontend & Deployment:** Streamlit (configured with 500 MB upload limit)
- **Data Processing:** Pandas, NumPy, OpenPyXL
- **Machine Learning:** Scikit-learn (`IsolationForest`)
- **Visualization:** Plotly Express

## Run Locally
```bash
git clone [https://github.com/sahithitaladi/upi-spend-leakage-tracker.git](https://github.com/sahithitaladi/upi-spend-leakage-tracker.git)
cd upi-spend-leakage-tracker
pip install -r requirements.txt
streamlit run app.py
