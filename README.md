# 📊 Egypt Retail — Executive BI Dashboard

Interactive OLAP-style BI dashboard (Streamlit + Plotly) for BIDM Section 5 – Assignment 3.

🔗 **Live app:** https://bidm-bi-app-tgoivipmlakawi3hsyk7ta.streamlit.app/

🖼️ **Screenshot:** 
![Trend and comparison](assets/image.png)
![alt text](assets/image1.png)
![alt text](assets/image2.png)
## Features
- 4 sidebar filters (Branch, Category, Channel, Date range) = OLAP slice / dice, with empty-state handling
- 5 KPI cards with period-over-period deltas and target variance
- Plotly visuals: dual-axis trend, ranked category bar, bubble scatter + OLS trendline, sunburst drill-down
- Branch scorecard with progress bars and sparklines
- Automated insight callouts (top performer, low-rating alert, margin-vs-target)
- Filtered CSV download
- `@st.cache_data`, relative paths only, dark theme in `.streamlit/config.toml`

## Run locally
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Data
`data/egypt_retail_sales.csv` — 12.6k daily Branch × Category rows (Jan 2025 – Jun 2026).
Generated reproducibly by `generate_data.py` (seed 42). Columns: Date, Branch, Category, Channel,
Orders, Revenue_EGP, Profit_EGP, Marketing_Spend_EGP, Rating.

## Business recommendations
1. **Fix Giza Electronics quality (Q1 2026).** Ratings fell to ~3.6/5 with margin compression — audit fulfilment, warranty handling and returns before it spreads.
2. **Shift growth toward high-margin categories.** Beauty & Care (~40%) and Fashion (~33%) earn far more per EGP than Electronics (~17%) and Groceries (~14%); prioritise promotion and shelf space accordingly.
3. **Re-balance marketing by channel.** In-Store returns ~15.6 EGP per EGP of spend vs ~9 for Online and Mobile App — cap spend on digital channels until their conversion improves.

## Deploy
Push to GitHub → share.streamlit.io → Create app → repo, branch `main`, file `app.py`.
