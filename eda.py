"""Step 4: Generate static EDA figures for the research paper.

Run after clean_data.py. Figures are saved in the 'figures' folder.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # save images without opening windows
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from utils import find_strain_windows, load_data

BASE_DIR = Path(__file__).parent
FIG_DIR = BASE_DIR / "figures"
FIG_DIR.mkdir(exist_ok=True)

sns.set_theme(style="whitegrid", context="notebook")
DPI = 200

df = load_data(BASE_DIR / "uac_clean.csv")
windows, threshold = find_strain_windows(df, quantile=0.90, min_days=7)


def save(fig, name):
    """Save a figure with tight layout and close it."""
    fig.tight_layout()
    fig.savefig(FIG_DIR / name, dpi=DPI)
    plt.close(fig)
    print("Saved:", name)


# ---------- Figure 1: total load trend with strain windows ----------
fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(df.index, df["total_load"], color="lightsteelblue", lw=1, label="Daily total load")
ax.plot(df.index, df["ma7"], color="tab:blue", lw=1.5, label="7-day average")
ax.plot(df.index, df["ma14"], color="tab:orange", lw=1.5, label="14-day average")
ax.axhline(threshold, color="tab:red", ls="--", lw=1,
           label=f"90th percentile ({threshold:,.0f})")
for i, w in windows.iterrows():
    ax.axvspan(pd.to_datetime(w["start"]), pd.to_datetime(w["end"]),
               color="tab:red", alpha=0.15, label="Strain window" if i == 0 else None)
ax.set_title("Total System Load (CBP + HHS) with Prolonged Strain Windows")
ax.set_xlabel("Date")
ax.set_ylabel("Children under care")
ax.legend(loc="center right")
save(fig, "fig1_total_load_trend.png")

# ---------- Figure 2: CBP vs HHS load ----------
fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
axes[0].plot(df.index, df["hhs_care"], color="tab:green")
axes[0].set_title("Children in HHS Care")
axes[0].set_ylabel("Children")
axes[1].plot(df.index, df["cbp_custody"], color="tab:purple")
axes[1].set_title("Children in CBP Custody")
axes[1].set_ylabel("Children")
axes[1].set_xlabel("Date")
save(fig, "fig2_cbp_vs_hhs.png")

# ---------- Figure 3: yearly comparison ----------
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
sns.boxplot(x=df.index.year, y=df["total_load"], ax=axes[0], color="lightsteelblue")
axes[0].set_title("Distribution of Daily Total Load by Year")
axes[0].set_xlabel("Year")
axes[0].set_ylabel("Children under care")

yearly = df.groupby(df.index.year)[["cbp_custody", "hhs_care"]].mean()
yearly.plot(kind="bar", stacked=True, ax=axes[1], color=["tab:purple", "tab:green"])
axes[1].set_title("Average Load by Year (CBP + HHS)")
axes[1].set_xlabel("Year")
axes[1].set_ylabel("Average children under care")
axes[1].tick_params(axis="x", rotation=0)
save(fig, "fig3_yearly_comparison.png")

# ---------- Figure 4: month vs year heatmap ----------
pivot = df.pivot_table(index=df.index.month, columns=df.index.year,
                       values="total_load", aggfunc="mean")
pivot.index = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
fig, ax = plt.subplots(figsize=(7, 6))
sns.heatmap(pivot, annot=True, fmt=",.0f", cmap="YlOrRd", ax=ax,
            cbar_kws={"label": "Average total load"})
ax.set_title("Average Total Load by Month and Year")
ax.set_xlabel("Year")
ax.set_ylabel("Month")
save(fig, "fig4_monthly_heatmap.png")

# ---------- Figure 5: net intake and cumulative backlog ----------
weekly_net = df["net_intake"].resample("W").mean()  # average per reported day
fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
colors = ["tab:red" if v > 0 else "tab:green" for v in weekly_net.fillna(0)]
axes[0].bar(weekly_net.index, weekly_net.values, width=5, color=colors)
axes[0].axhline(0, color="black", lw=0.8)
axes[0].set_title("Weekly Average Daily Net Intake (red = load building, green = load easing)")
axes[0].set_ylabel("Transfers - discharges")
axes[1].plot(df.index, df["cumulative_backlog"], color="tab:red")
axes[1].set_title("Cumulative Backlog (running sum of net intake)")
axes[1].set_ylabel("Children")
axes[1].set_xlabel("Date")
save(fig, "fig5_net_intake_backlog.png")

# ---------- Figure 6: flows and discharge offset ----------
monthly = df[["cbp_transferred", "hhs_discharged"]].resample("ME").mean()
fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(monthly.index, monthly["cbp_transferred"], marker="o", ms=3,
        label="Transfers into HHS (avg per reported day)")
ax.plot(monthly.index, monthly["hhs_discharged"], marker="o", ms=3,
        label="Discharges to sponsors (avg per reported day)")
ax.set_title("Monthly Inflow vs Outflow of the HHS Care System")
ax.set_xlabel("Month")
ax.set_ylabel("Children per day")
ax.legend()
save(fig, "fig6_inflow_vs_outflow.png")

# ---------- Figure 7: rolling volatility ----------
rolling_cv = df["total_load"].rolling(30).std() / df["total_load"].rolling(30).mean()
fig, ax = plt.subplots(figsize=(12, 4))
ax.plot(df.index, rolling_cv, color="tab:brown")
ax.set_title("30-Day Rolling Volatility of Total Load (std / mean)")
ax.set_xlabel("Date")
ax.set_ylabel("Coefficient of variation")
save(fig, "fig7_rolling_volatility.png")

# ---------- Figure 8: data quality ----------
fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
missing = df[df["was_missing"]]
order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
by_day = missing.index.day_name().str[:3].value_counts().reindex(order, fill_value=0)
by_day.plot(kind="bar", ax=axes[0], color="tab:gray")
axes[0].set_title("Missing Days by Weekday")
axes[0].set_xlabel("Weekday")
axes[0].set_ylabel("Number of days")
axes[0].tick_params(axis="x", rotation=0)

missing.groupby(missing.index.year).size().plot(kind="bar", ax=axes[1], color="tab:gray")
axes[1].set_title("Missing Days by Year")
axes[1].set_xlabel("Year")
axes[1].tick_params(axis="x", rotation=0)

flags = df.groupby(df.index.year)["flag_transfer"].sum()
flags.plot(kind="bar", ax=axes[2], color="tab:orange")
axes[2].set_title("Anomalies: Transfers > CBP Custody")
axes[2].set_xlabel("Year")
axes[2].tick_params(axis="x", rotation=0)
save(fig, "fig8_data_quality.png")

# ---------- Summary tables for the paper ----------
summary = df.groupby(df.index.year).agg(
    avg_total_load=("total_load", "mean"),
    max_total_load=("total_load", "max"),
    min_total_load=("total_load", "min"),
    avg_cbp_custody=("cbp_custody", "mean"),
    avg_hhs_care=("hhs_care", "mean"),
    avg_net_intake=("net_intake", "mean"),
    anomalies=("flag_transfer", "sum"),
    missing_days=("was_missing", "sum"),
).round(1)
summary.to_csv(FIG_DIR / "yearly_summary.csv")
windows.to_csv(FIG_DIR / "strain_windows.csv", index=False)
print("\nYearly summary:\n", summary.to_string())
print("\nStrain windows:\n", windows.to_string(index=False))
