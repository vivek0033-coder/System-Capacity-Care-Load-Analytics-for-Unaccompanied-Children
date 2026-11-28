# System Capacity & Care Load Analytics for Unaccompanied Children

A time-series analytics project and interactive dashboard that monitors the care load of the U.S. Unaccompanied Alien Children (UAC) Program across the CBP → HHS → sponsor pipeline (January 2023 – December 2025).

**Live dashboard:** [add your Streamlit link here]

![Total system load](figures/fig1_total_load_trend.png)

## Overview

Children apprehended by U.S. Customs and Border Protection (CBP) are transferred to the Department of Health and Human Services (HHS) for care and are eventually released to vetted sponsors. Daily counts are collected at each stage, but they are rarely analysed as one pipeline. This project:

- cleans and validates the public daily dataset,
- derives care load, net intake and backlog metrics,
- identifies prolonged strain windows and periods of relief,
- computes five KPIs, and
- delivers everything through a Streamlit dashboard.

This project was completed as an internship project for Unified Mentor.

## Dataset

HHS Unaccompanied Alien Children Program daily series (published through HealthData.gov).

| Column | Type | Description |
|---|---|---|
| Date | – | Reporting date |
| Children apprehended and placed in CBP custody | Flow | Daily intake |
| Children in CBP custody | Stock | Active CBP care load |
| Children transferred out of CBP custody | Flow | Flow into HHS |
| Children in HHS Care | Stock | Active HHS care load |
| Children discharged from HHS Care | Flow | Placements with sponsors |

Period: 12 Jan 2023 – 21 Dec 2025 (720 reported days out of 1,075 calendar days).

## Project Structure

```
uac-analytics/
├── HHS_Unaccompanied_Alien_Children_Program__1_.csv   # raw data
├── clean_data.py      # cleaning, validation, derived metrics -> uac_clean.csv
├── utils.py           # aggregation, KPIs, strain-window detection
├── eda.py             # generates report figures into figures/
├── app.py             # Streamlit dashboard
├── uac_clean.csv      # processed data (generated)
├── figures/           # EDA charts and summary tables
├── requirements.txt
└── README.md
```

## How to Run

```bash
# 1. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Clean the data and build metrics
python clean_data.py

# 4. (Optional) Generate EDA figures
python eda.py

# 5. Launch the dashboard
streamlit run app.py
```

## Method Summary

1. **Cleaning:** removed 450 blank rows, parsed dates, converted HHS care to numeric, sorted chronologically, built a complete daily index.
2. **Validation:** flagged (never deleted) records where transfers exceed CBP custody (86) or discharges exceed HHS care (0).
3. **Missing days:** 355 days are unreported (mostly Fridays and Saturdays). Stock columns are interpolated; flow columns are left missing.
4. **Metrics:** total load, net daily intake, day-over-day growth, cumulative backlog, 7-day backlog indicator, 7/14-day rolling averages.
5. **Strain windows:** at least 7 consecutive days above the 90th percentile of total load.

## KPI Definitions

| KPI | Definition |
|---|---|
| Total Children Under Care | Total load (CBP custody + HHS care) on the last day of the period |
| Net Intake Pressure | Sum of net intake (transfers − discharges) over the period |
| Care Load Volatility Index | Standard deviation of total load ÷ mean of total load |
| Backlog Accumulation Rate | Mean of positive net intake per reported day |
| Discharge Offset Ratio | Discharges ÷ transfers (days where both are reported) |

The project brief did not give exact formulas, so these definitions are this project's own choices.

## Key Findings

- Total load peaked at **11,762** on 20 Dec 2023 and fell to **2,002** on 24 Aug 2025.
- Two prolonged strain windows (**108 days** in total) occurred between Aug 2023 and Jan 2024.
- Average load in 2025 was about 71% lower than in 2023.
- Almost all of the load sits in HHS care; CBP custody averaged about 169 children.
- Recorded net intake does not fully reconcile with the change in HHS care, so flow-based KPIs should be read together with the load trend.

## Limitations

- About one third of calendar days are unreported.
- No bed-capacity data, so strain is relative to the system's own history.
- Only three years of data, so seasonality cannot be established.
- The analysis describes what happened; it does not explain why or evaluate any policy.

## Author

[Vivek Sharma] – [Data Science Intern / Unified Mentor]
