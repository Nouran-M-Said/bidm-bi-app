"""Builds data/egypt_retail_sales.csv (synthetic, reproducible).
Swap it for a real Kaggle/Maven retail CSV with the same columns if you prefer."""
from pathlib import Path
import numpy as np, pandas as pd

rng = np.random.default_rng(42)
branches = {"Cairo": 1.35, "Alexandria": 1.0, "Giza": 0.95, "New Capital": 0.8, "Mansoura": 0.6}
cats = {"Electronics": (4200, .17), "Home Appliances": (3300, .22), "Fashion": (1800, .33),
        "Beauty & Care": (1300, .40), "Groceries": (900, .14)}
channels = {"In-Store": .50, "Online": .35, "Mobile App": .15}

rows = []
for d in pd.date_range("2025-01-01", "2026-06-30", freq="D"):
    season = 1 + 0.12 * np.sin((d.month - 2) / 12 * 2 * np.pi) + (0.25 if d.month in (3, 4, 11) else 0)
    growth = 1 + 0.14 * ((d - pd.Timestamp("2025-01-01")).days / 365)
    for b, bw in branches.items():
        for c, (avg, mg) in cats.items():
            ch = rng.choice(list(channels), p=list(channels.values()))
            orders = rng.poisson(3 * bw)
            if orders == 0:
                continue
            revenue = orders * avg * season * growth * rng.lognormal(0, .25)
            margin = mg + rng.normal(0, .02)
            rating = np.clip(rng.normal(4.4, .35), 1, 5)
            if b == "Giza" and c == "Electronics" and d >= pd.Timestamp("2026-01-01") and d < pd.Timestamp("2026-04-01"):
                margin -= .03; rating = np.clip(rng.normal(3.6, .4), 1, 5)
            mkt = revenue * rng.uniform(.04, .12) * (1.4 if ch != "In-Store" else .8)
            rows.append((d.date(), b, c, ch, orders, round(revenue, 2),
                         round(revenue * margin, 2), round(mkt, 2), round(rating, 2)))

df = pd.DataFrame(rows, columns=["Date", "Branch", "Category", "Channel", "Orders",
                                 "Revenue_EGP", "Profit_EGP", "Marketing_Spend_EGP", "Rating"])
out = Path(__file__).parent / "data" / "egypt_retail_sales.csv"
df.to_csv(out, index=False)
print(len(df), "rows ->", out)
