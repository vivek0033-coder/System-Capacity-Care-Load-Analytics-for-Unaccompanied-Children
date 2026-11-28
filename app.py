"""Step 3: Streamlit dashboard for UAC System Capacity & Care Load Analytics."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import compute_kpis, find_strain_windows, load_data, resample_data

DATA_FILE = Path(__file__).parent / "uac_clean.csv"

st.set_page_config(page_title="UAC Care Analytics", layout="wide")
st.title("System Capacity & Care Load Analytics: Unaccompanied Children")


@st.cache_data
def get_data() -> pd.DataFrame:
    """Load the cleaned dataset once and cache it."""
    return load_data(DATA_FILE)


df = get_data()

# ---------------- Sidebar controls ----------------
st.sidebar.header("Filters")
date_range = st.sidebar.date_input(
    "Date range",
    value=(df.index.min().date(), df.index.max().date()),
    min_value=df.index.min().date(),
    max_value=df.index.max().date(),
)
granularity = st.sidebar.selectbox("Time granularity", ["Daily", "Weekly", "Monthly"])
metrics = st.sidebar.multiselect(
    "Metrics to plot",
    ["total_load", "cbp_custody", "hhs_care", "net_intake"],
    default=["total_load"],
)

# Wait until both a start and an end date are selected
if len(date_range) != 2:
    st.info("Please select both a start date and an end date.")
    st.stop()

start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
daily = df.loc[start:end]
view = resample_data(daily, granularity)

# ---------------- KPI cards ----------------
k = compute_kpis(daily)
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Under Care", f"{k['total_under_care']:,.0f}")
c2.metric("Net Intake Pressure", f"{k['net_intake_pressure']:,.0f}")
c3.metric("Load Volatility Index", f"{k['volatility_index']:.2f}")
c4.metric("Backlog Accumulation Rate", f"{k['backlog_rate']:.1f}")
c5.metric("Discharge Offset Ratio", f"{k['discharge_offset_ratio']:.2f}")

# ---------------- Tabs ----------------
tab1, tab2, tab3, tab4 = st.tabs(
    ["System Load Overview", "CBP vs HHS", "Net Intake & Backlog", "Strain Periods"]
)

with tab1:
    if metrics:
        st.plotly_chart(px.line(view, y=metrics, title="System Load Overview"),
                        width="stretch")
    else:
        st.warning("Select at least one metric in the sidebar.")

with tab2:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=view.index, y=view["cbp_custody"], name="CBP custody"))
    fig.add_trace(go.Scatter(x=view.index, y=view["hhs_care"], name="HHS care"))
    fig.update_layout(title="CBP vs HHS Care Load")
    st.plotly_chart(fig, width="stretch")

with tab3:
    st.plotly_chart(px.bar(view, y="net_intake", title="Net Intake (transfers - discharges)"),
                    width="stretch")
    st.plotly_chart(px.line(view, y="cumulative_backlog", title="Cumulative Backlog"),
                    width="stretch")

with tab4:
    q = st.slider("High-load percentile", 0.75, 0.99, 0.90, 0.01)
    min_days = st.slider("Minimum consecutive days", 3, 30, 7)
    windows, threshold = find_strain_windows(daily, q, min_days)
    st.write(f"High-load threshold: **{threshold:,.0f}** children")
    if windows.empty:
        st.info("No prolonged strain windows in the selected range.")
    else:
        st.dataframe(windows, width="stretch")