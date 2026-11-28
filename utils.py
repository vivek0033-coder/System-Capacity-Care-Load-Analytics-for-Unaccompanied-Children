"""Helper functions used by the Streamlit dashboard."""
import pandas as pd

# Flows are summed over a period, stocks are averaged
FLOW_COLS = ["apprehended", "cbp_transferred", "hhs_discharged", "net_intake"]
STOCK_COLS = ["cbp_custody", "hhs_care", "total_load"]


def load_data(path: str) -> pd.DataFrame:
    """Load the processed dataset with a datetime index."""
    return pd.read_csv(path, parse_dates=["date"], index_col="date")


def resample_data(d: pd.DataFrame, granularity: str) -> pd.DataFrame:
    """Aggregate to Daily / Weekly / Monthly (sum for flows, mean for stocks)."""
    if granularity == "Daily":
        return d
    rule = {"Weekly": "W", "Monthly": "ME"}[granularity]

    agg = {c: "mean" for c in STOCK_COLS}
    agg.update({c: (lambda s: s.sum(min_count=1)) for c in FLOW_COLS})
    agg["cumulative_backlog"] = "last"
    return d.resample(rule).agg(agg)


def compute_kpis(d: pd.DataFrame) -> dict:
    """Compute the five project KPIs on daily data."""
    # Use only days where both flows were reported, so the ratio is fair
    both = d["cbp_transferred"].notna() & d["hhs_discharged"].notna()
    transfers = d.loc[both, "cbp_transferred"].sum()
    discharges = d.loc[both, "hhs_discharged"].sum()

    return {
        # Latest system-wide responsibility
        "total_under_care": d["total_load"].iloc[-1],
        # Inflow minus outflow over the selected period
        "net_intake_pressure": d["net_intake"].sum(),
        # Coefficient of variation of total load
        "volatility_index": d["total_load"].std() / d["total_load"].mean(),
        # Average positive net intake per reported day
        "backlog_rate": d["net_intake"].clip(lower=0).mean(),
        # Discharges / transfers (below 1 means load is building up)
        "discharge_offset_ratio": discharges / transfers if transfers else float("nan"),
    }


def find_strain_windows(d: pd.DataFrame, quantile: float = 0.90, min_days: int = 7):
    """Find runs of consecutive high-load days (above the given quantile)."""
    threshold = d["total_load"].quantile(quantile)
    high = d["total_load"] > threshold

    # Give every run of identical True/False values its own id
    run_id = (high != high.shift()).cumsum()

    rows = []
    for _, grp in d[high].groupby(run_id[high]):
        if len(grp) >= min_days:
            rows.append({
                "start": grp.index.min().date(),
                "end": grp.index.max().date(),
                "days": len(grp),
                "peak_load": int(grp["total_load"].max()),
            })
    cols = ["start", "end", "days", "peak_load"]
    return pd.DataFrame(rows, columns=cols), threshold