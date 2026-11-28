"""Step 1: Clean the raw HHS UAC data, build derived metrics, save uac_clean.csv."""
from pathlib import Path

import pandas as pd

# Paths are relative to this file, so the script works from any directory
BASE_DIR = Path(__file__).parent
RAW_FILE = BASE_DIR / "HHS_Unaccompanied_Alien_Children_Program__1_.csv"
OUT_FILE = BASE_DIR / "uac_clean.csv"


def load_and_clean(path: Path) -> pd.DataFrame:
    """Load the raw CSV and return a clean, date-indexed DataFrame."""
    df = pd.read_csv(path)

    # Short, clean column names
    df.columns = ["date", "apprehended", "cbp_custody",
                  "cbp_transferred", "hhs_care", "hhs_discharged"]

    # The raw file ends with ~450 completely blank rows
    df = df.dropna(how="all").copy()

    # Dates look like "December 21, 2025"
    df["date"] = pd.to_datetime(df["date"], format="%B %d, %Y")

    # HHS care has thousand separators ("2,484"), convert to numbers
    df["hhs_care"] = pd.to_numeric(df["hhs_care"].astype(str).str.replace(",", ""))

    # Chronological order, no duplicate dates, date as index
    df = df.sort_values("date").drop_duplicates("date").set_index("date")
    return df


def validate_and_reindex(df: pd.DataFrame) -> pd.DataFrame:
    """Build a complete daily index, flag anomalies, fill stock columns."""
    # Make every calendar day an explicit row (missing days become NaN)
    full_idx = pd.date_range(df.index.min(), df.index.max(), freq="D")
    df = df.reindex(full_idx).rename_axis("date")

    # Mark days that were absent in the original data
    df["was_missing"] = df["cbp_custody"].isna()

    # Logical validation: flag, never delete (comparison with NaN is False)
    df["flag_transfer"] = df["cbp_transferred"] > df["cbp_custody"]
    df["flag_discharge"] = df["hhs_discharged"] > df["hhs_care"]

    # Stocks (daily snapshots) can be interpolated; flows are left as NaN
    stock_cols = ["cbp_custody", "hhs_care"]
    df[stock_cols] = df[stock_cols].interpolate(method="time")
    return df


def add_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Add the derived healthcare capacity metrics."""
    # Total system load = CBP custody + HHS care
    df["total_load"] = df["cbp_custody"] + df["hhs_care"]

    # Net daily intake = transfers into HHS - discharges from HHS
    df["net_intake"] = df["cbp_transferred"] - df["hhs_discharged"]

    # Day-over-day percentage change of total load
    df["growth_rate"] = df["total_load"].pct_change() * 100

    # Running total of net intake (missing days count as 0)
    df["cumulative_backlog"] = df["net_intake"].fillna(0).cumsum()

    # Backlog indicator: rolling 7-day net intake is positive
    # (min_periods=4 because Fridays/Saturdays are mostly unreported)
    df["backlog_flag"] = df["net_intake"].rolling(7, min_periods=4).sum() > 0

    # Rolling statistics for stress analysis
    df["ma7"] = df["total_load"].rolling(7).mean()
    df["ma14"] = df["total_load"].rolling(14).mean()
    df["std7"] = df["total_load"].rolling(7).std()
    return df


if __name__ == "__main__":
    data = load_and_clean(RAW_FILE)
    print("Rows after cleaning:", len(data))

    data = validate_and_reindex(data)
    print("Missing days:", int(data["was_missing"].sum()))
    print("Transfers > CBP custody:", int(data["flag_transfer"].sum()))
    print("Discharges > HHS care:", int(data["flag_discharge"].sum()))

    data = add_metrics(data)
    data.to_csv(OUT_FILE)
    print("Saved:", OUT_FILE.name, data.shape)