from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

st.set_page_config(page_title="Egypt Retail Executive BI", page_icon="📊", layout="wide")

MARGIN_TARGET = 22.0     # %
CSAT_TARGET = 4.0        # /5


# ---------- Data (relative path + cache) ----------
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(Path(__file__).parent / "data" / "egypt_retail_sales.csv", parse_dates=["Date"])
    df["YearMonth"] = df["Date"].dt.to_period("M").astype(str)
    return df


def kpis(d: pd.DataFrame) -> dict:
    rev, prof = d["Revenue_EGP"].sum(), d["Profit_EGP"].sum()
    return {
        "rev": rev, "prof": prof,
        "margin": prof / rev * 100 if rev else 0.0,
        "rating": d["Rating"].mean() if len(d) else 0.0,
        "orders": d["Orders"].sum(),
    }


def pct(now, before):
    return None if not before else f"{(now - before) / before * 100:+.1f}% vs prev. period"


df = load_data()

# ---------- Sidebar filters (OLAP slice / dice) ----------
st.sidebar.header("🎛️ Filters")
branches = st.sidebar.multiselect("Branch", sorted(df["Branch"].unique()), default=sorted(df["Branch"].unique()))
cats = st.sidebar.multiselect("Category", sorted(df["Category"].unique()), default=sorted(df["Category"].unique()))
chans = st.sidebar.multiselect("Channel", sorted(df["Channel"].unique()), default=sorted(df["Channel"].unique()))
dmin, dmax = df["Date"].min().date(), df["Date"].max().date()
date_range = st.sidebar.date_input("Date range", (dmin, dmax), min_value=dmin, max_value=dmax)

st.title("📊 Egypt Retail — Executive BI Dashboard")
st.caption("OLAP-style slicing & drilling over 2025–2026 retail sales")

if not isinstance(date_range, tuple) or len(date_range) != 2:
    st.info("Pick both a start and an end date.")
    st.stop()
start, end = map(pd.Timestamp, date_range)

dims = df["Branch"].isin(branches) & df["Category"].isin(cats) & df["Channel"].isin(chans)
filtered = df[dims & df["Date"].between(start, end)]

# Empty-state guard
if filtered.empty:
    st.warning("No data matches the current filters. Widen your selection.")
    st.stop()

# Previous period of equal length, same dimension filters -> deltas
span = end - start + pd.Timedelta(days=1)
prev = df[dims & df["Date"].between(start - span, start - pd.Timedelta(days=1))]
cur, old = kpis(filtered), kpis(prev)

# ---------- KPI cards ----------
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Revenue", f"EGP {cur['rev']/1e6:.2f}M", pct(cur["rev"], old["rev"]))
c2.metric("Net Profit", f"EGP {cur['prof']/1e6:.2f}M", pct(cur["prof"], old["prof"]))
c3.metric("Profit Margin", f"{cur['margin']:.1f}%", f"{cur['margin'] - MARGIN_TARGET:+.1f} pts vs {MARGIN_TARGET:.0f}% target")
c4.metric("Avg Rating", f"{cur['rating']:.2f} / 5", f"{cur['rating'] - CSAT_TARGET:+.2f} vs {CSAT_TARGET} target")
c5.metric("Orders", f"{cur['orders']:,}", pct(cur["orders"], old["orders"]))

# ---------- Automated insights ----------
by_branch = filtered.groupby("Branch").agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"),
                                           Rating=("Rating", "mean"))
by_branch["Margin"] = by_branch["Profit"] / by_branch["Revenue"] * 100
top = by_branch["Revenue"].idxmax()
st.success(f"🏆 Top performer: **{top}** with EGP {by_branch['Revenue'].max()/1e6:.2f}M "
           f"({by_branch['Revenue'].max()/by_branch['Revenue'].sum()*100:.1f}% of revenue).")

pair = filtered.groupby(["Branch", "Category"]).agg(Rating=("Rating", "mean"), Rev=("Revenue_EGP", "sum"),
                                                    Prof=("Profit_EGP", "sum"))
pair["Margin"] = pair["Prof"] / pair["Rev"] * 100
weak = pair[pair["Rating"] < CSAT_TARGET]
if not weak.empty:
    (b, c), r = weak["Rating"].idxmin(), weak["Rating"].min()
    st.warning(f"⚠️ Action needed: **{b} — {c}** rating is {r:.2f}/5 at {pair.loc[(b, c), 'Margin']:.1f}% margin. "
               "Investigate fulfilment & product quality.")
else:
    st.success("✅ All branch/category pairs meet the customer satisfaction target.")
if cur["margin"] < MARGIN_TARGET:
    st.error(f"🔻 Overall margin {cur['margin']:.1f}% is below the {MARGIN_TARGET:.0f}% target.")

# ---------- Visuals ----------
tab1, tab2, tab3 = st.tabs(["📈 Trend & Comparison", "🎯 ROI & Drill-down", "🏆 Scorecard & Raw Data"])

with tab1:
    monthly = filtered.groupby("YearMonth", as_index=False).agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
    monthly["Margin_Pct"] = monthly["Profit"] / monthly["Revenue"] * 100
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=monthly["YearMonth"], y=monthly["Revenue"], name="Revenue (EGP)", marker_color="#3B82F6"), secondary_y=False)
    fig.add_trace(go.Scatter(x=monthly["YearMonth"], y=monthly["Margin_Pct"], name="Margin %", mode="lines+markers",
                             line=dict(color="#10B981", width=3)), secondary_y=True)
    fig.update_layout(title="Monthly Revenue vs Profit Margin %", hovermode="x unified", template="plotly_dark")
    fig.update_yaxes(title_text="Revenue (EGP)", secondary_y=False)
    fig.update_yaxes(title_text="Margin %", secondary_y=True)
    st.plotly_chart(fig, use_container_width=True)

    cat = filtered.groupby("Category", as_index=False).agg(Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
    cat["Margin"] = cat["Profit"] / cat["Revenue"] * 100
    fig = px.bar(cat.sort_values("Revenue"), x="Revenue", y="Category", orientation="h", color="Margin",
                 color_continuous_scale="Tealgrn", text_auto=".3s", template="plotly_dark",
                 title="Revenue by Category (colour = margin %)")
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    # Aggregate to Branch x Category x Month so the scatter stays readable
    sc = filtered.groupby(["Branch", "Category", "YearMonth"], as_index=False).agg(
        Marketing=("Marketing_Spend_EGP", "sum"), Revenue=("Revenue_EGP", "sum"), Profit=("Profit_EGP", "sum"))
    sc = sc[sc["Profit"] > 0]
    try:
        fig = px.scatter(sc, x="Marketing", y="Revenue", size="Profit", color="Category", hover_name="Branch",
                         trendline="ols", trendline_scope="overall", template="plotly_dark",
                         title="Marketing Spend vs Revenue (bubble = profit)")
    except Exception:  # statsmodels missing / too few points
        fig = px.scatter(sc, x="Marketing", y="Revenue", size="Profit", color="Category", hover_name="Branch",
                         template="plotly_dark", title="Marketing Spend vs Revenue (bubble = profit)")
    st.plotly_chart(fig, use_container_width=True)
    roas = filtered["Revenue_EGP"].sum() / max(filtered["Marketing_Spend_EGP"].sum(), 1)
    st.caption(f"Blended ROAS: **{roas:.1f}x** revenue per EGP of marketing spend.")

    fig = px.sunburst(filtered, path=["Branch", "Category", "Channel"], values="Revenue_EGP",
                      template="plotly_dark", title="Drill-down: Branch → Category → Channel (click to zoom)")
    st.plotly_chart(fig, use_container_width=True)

with tab3:
    pm = filtered.pivot_table(index="Branch", columns="YearMonth", values="Revenue_EGP", aggfunc="sum").fillna(0)
    score = by_branch.copy()
    score["Revenue"] = score["Revenue"] / 1e6
    score["Monthly_Trend"] = [pm.loc[b].tail(6).tolist() for b in score.index]
    score = score.reset_index()[["Branch", "Revenue", "Margin", "Rating", "Monthly_Trend"]]
    st.dataframe(
        score, use_container_width=True, hide_index=True,
        column_config={
            "Revenue": st.column_config.ProgressColumn("Revenue (EGP M)", format="%.1f", min_value=0,
                                                       max_value=float(score["Revenue"].max())),
            "Margin": st.column_config.NumberColumn("Margin %", format="%.1f%%"),
            "Rating": st.column_config.NumberColumn("CSAT", format="⭐ %.2f"),
            "Monthly_Trend": st.column_config.LineChartColumn("6-Mo Trend"),
        },
    )
    st.subheader("Filtered transactions")
    st.dataframe(filtered.drop(columns="YearMonth"), use_container_width=True, hide_index=True)
    st.download_button("⬇️ Download filtered CSV", filtered.drop(columns="YearMonth").to_csv(index=False).encode("utf-8"),
                       file_name="filtered_sales.csv", mime="text/csv")
