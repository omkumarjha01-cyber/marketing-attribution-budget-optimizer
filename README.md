# Multi-Channel Marketing Attribution, Data Cleaning Pipeline & Budget Optimizer

![MySQL 8.0](https://img.shields.io/badge/MySQL-8.0-4479A1?style=flat-square&logo=mysql&logoColor=white)
![Excel](https://img.shields.io/badge/Excel-362_Live_Formulas-217346?style=flat-square&logo=microsoftexcel&logoColor=white)
![Power BI](https://img.shields.io/badge/Power_BI-Star_Schema_%26_DAX-F2C811?style=flat-square&logo=powerbi&logoColor=black)
![Python](https://img.shields.io/badge/Python-ETL_Verification-3776AB?style=flat-square&logo=python&logoColor=white)

> **End-to-End Marketing Analytics Portfolio Project** — Unifying **37,314 messy raw ad-platform & CRM rows** into a **MySQL 8.0 Star Schema**, a **4-Model Multi-Touch Attribution Engine**, a **7-Sheet Excel What-If Budget Simulator**, and a **3-Page Power BI Executive Dashboard**.  
> **Live Interactive Dashboard Preview:** [Launch Interactive Dashboard](https://omkumarjha01-cyber.github.io/marketing-attribution-budget-optimizer/dashboard_preview/) *(also runs offline via `dashboard_preview/index.html`)*

---

## Executive Summary & Business Impact

Marketing teams running multi-channel paid acquisition (Google Search, Meta, LinkedIn, YouTube, Email) face two costly failure modes: **(1) fragmented, dirty data across ad platforms and CRM** that corrupts KPI reporting, and **(2) Last-Touch attribution bias** that misallocates budget away from upper-funnel demand generation.

In this project, I built an end-to-end marketing analytics pipeline unifying **37,314 messy raw rows** across 4 marketing/CRM sources into a verified **MySQL 8.0 Star Schema**, an **interactive Excel Budget Reallocation Model**, and a **3-page Power BI Executive Dashboard**.

### Key Verified Findings (FY 2025 | $1.20M Annual Ad Spend)
| Business Area | Key Finding | Strategic Impact |
|---|---|---|
| **Data Quality & Cleaning** | Removed/quarantined **1,136 invalid rows** (295 duplicate spend pulls, 37 bot click spikes, 36 negative spend glitches, 300 duplicate CRM emails, 75 QA test leads) and standardized **12,304 inconsistent UTM tags**, **1,704 mixed dates**, and **1,433 dirty currency strings**. | Restored **100% referential integrity** across spend, leads, and multi-touch journeys. |
| **Multi-Touch Attribution Shift** | Naive **Last-Touch** undervalued **YouTube Ads by +440.1%** (`0.49x` → `2.63x` Time-Decay ROAS; `13.21x` Assist:Close ratio) and **Meta Ads by +139.1%** (`1.37x` → `3.28x`), while over-crediting **Google Search by 27.6%** (`5.39x` → `3.91x`). | Prevented premature cutting of top-of-funnel channels driving downstream Search conversions. |
| **Wasted Spend Identification** | Pinpointed **7 underperforming campaigns** burning **$314,555 (26.2% of total budget)** at `< 0.40x` Time-Decay ROAS (generating only `$48.8K` combined revenue). | Clear, campaign-level cut/pause roadmap across 4 ad platforms. |
| **Budget Optimization Impact** | Reallocating **70% of wasted spend ($220.2K)** into proven Star campaigns (`>= 3.5x` ROAS) with a conservative `0.85x` diminishing-returns discount projects **+$1.24M incremental revenue (+23.7% ROAS lift, from `4.38x` → `5.41x`)**. | **Zero increase** in total marketing budget required. |
| **Creative Fatigue Discovery** | Ads running **61+ days** without refresh suffered **35%–54% CTR collapse** and **+33%–67% CPC inflation** across `$143.6K` of spend on Meta, YouTube, and LinkedIn. | Recommended mandatory **45-day creative refresh SLA**. |

---

## Visual Analytics & Key Insights

### 1. Multi-Touch Attribution Impact (Last-Touch vs. Time-Decay)
![Multi-Touch Attribution Impact](docs/images/01_attribution_roas_shift.png)

### 2. FY 2025 Monthly Spend, Revenue & Blended MER Trend
![Monthly Spend vs Revenue and MER](docs/images/02_monthly_spend_revenue_mer.png)

### 3. Wasted Spend Leakage ($314.6K) & Ad Creative Fatigue Curve
![Wasted Spend and Creative Fatigue](docs/images/03_wasted_spend_and_creative_fatigue.png)

---

## Architecture & End-to-End Workflow

```mermaid
flowchart LR
    A["Raw Messy Exports (37,314 rows)<br/>Google, Meta, LinkedIn, YouTube, Email + CRM"] --> B["MySQL 8.0 ELT Layer<br/>Dedup, UTM Regex, Date/Currency Parse, Bot Quarantine"]
    B --> C["Verified Star Schema (36,178 rows)<br/>dim_date, dim_channel, dim_campaign<br/>fact_ad_spend, fact_crm_leads, fact_attribution"]
    C --> D["Excel Budget Optimizer (.xlsx)<br/>7 Sheets, 362 Live Formulas & What-If Simulator"]
    C --> E["Power BI Executive Dashboard<br/>DAX Library, Power Query M, Custom Theme, 3 Pages"]
    C --> F["Interactive HTML Preview<br/>Live Attribution Switcher & Budget Sliders"]
```

---

## Repository Structure

```text
marketing-attribution-budget-optimizer/
├── data/
│   ├── raw/                              # 4 realistic messy source exports (37,314 rows)
│   │   ├── raw_campaigns.csv
│   │   ├── raw_ad_spend_daily.csv
│   │   ├── raw_crm_leads.csv
│   │   └── raw_touchpoints.csv
│   └── clean/                            # Verified Star Schema CSVs + SQLite mirror + JSON summary
│       ├── dim_date.csv, dim_channel.csv, dim_campaign.csv
│       ├── fact_ad_spend.csv, fact_crm_leads.csv, fact_touchpoints.csv, fact_attribution.csv
│       ├── dq_quarantine_ad_spend.csv, dq_audit_summary.csv
│       └── marketing_analytics.db
├── sql/                                  # MySQL 8.0+ Production Scripts
│   ├── 01_create_schema_and_load.sql     # Raw staging DDL & LOAD DATA instructions
│   ├── 02_data_cleaning_and_star_schema.sql # Cleaning, Quarantine, Star Schema & 4-Model Attribution
│   └── 03_advanced_business_analytics.sql   # 8 Senior SQL Queries (CTEs, Window Functions)
├── excel/
│   └── Marketing_Analytics_Budget_Optimizer.xlsx  # 7-sheet dynamic Excel model (362 live formulas)
├── powerbi/
│   ├── marketing_executive_theme.json    # Importable Power BI corporate theme
│   ├── dax_measures.dax                  # Complete DAX measure library (Attribution, Time Intel, What-If)
│   ├── power_query_m_cleaning.pq         # Power Query M cleaning pipeline
│   └── POWERBI_BUILD_GUIDE.md            # Star Schema diagram & 3-page dashboard build guide
├── dashboard_preview/
│   └── index.html                        # Offline-ready interactive 3-page dashboard preview
├── docs/
│   └── EXECUTIVE_MEMO.md                 # 1-page VP of Marketing recommendation memo
└── scripts/
    ├── generate_raw_data.py              # Reproducible multi-channel dataset generator
    ├── run_etl_and_export.py             # ETL verification & clean Star Schema exporter
    ├── build_excel_workbook.py           # Formula-driven OOXML Excel builder
    └── build_dashboard_preview.py        # Interactive HTML preview generator
```

---

## Channel Unit Economics & Attribution Shift (Verified)

| Channel | Ad Spend | Last-Touch ROAS | Time-Decay ROAS | Credit Shift (TD vs LT) | Assist:Close Ratio | Attributed CAC | 12m LTV:CAC |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Email Marketing** | $60,776 | 23.87x | **19.61x** | -17.9% | 0.94x | $259 | 37.01x |
| **LinkedIn Ads** | $293,273 | 5.13x | **4.12x** | -19.7% | 1.91x | $2,160 | 8.51x |
| **Google Search** | $325,447 | 5.39x | **3.91x** | -27.6% | 0.55x | $1,230 | 6.85x |
| **Meta Ads** | $322,165 | 1.37x | **3.28x** | **+139.1%** | 4.96x | $1,372 | 5.83x |
| **YouTube Ads** | $198,000 | 0.49x | **2.63x** | **+440.1%** | **13.21x** | $2,082 | 4.88x |
| **Total / Blended** | **$1,199,662** | **4.38x** | **4.38x** | **0.0%** | — | **$1,243** | **8.18x** |

---

## How to Run & Explore

1. **Preview the Interactive Dashboard Instantly:** Double-click `dashboard_preview/index.html` in Chrome/Edge to explore all 3 pages, switch attribution models, and test the live What-If Budget Reallocation sliders.
2. **Explore the Dynamic Excel Model:** Open `excel/Marketing_Analytics_Budget_Optimizer.xlsx` and edit the yellow input cells on the `Budget_Optimizer_WhatIf` tab to simulate custom budget reallocation scenarios.
3. **Run in MySQL 8.0 (Workbench or CLI):**
   - Execute `sql/01_create_schema_and_load.sql` and load the 4 CSVs from `data/raw/`.
   - Execute `sql/02_data_cleaning_and_star_schema.sql` to clean data, quarantine anomalies, and materialize the Star Schema & 4-model `fact_attribution` table.
   - Execute `sql/03_advanced_business_analytics.sql` to run all 8 executive queries.
4. **Assemble in Power BI Desktop:** Follow `powerbi/POWERBI_BUILD_GUIDE.md` using `data/clean/*.csv`, `powerbi/marketing_executive_theme.json`, and `powerbi/dax_measures.dax`.

---

## Data Methodology Note
To protect client confidentiality (NDA compliance) while reflecting authentic B2B/growth agency complexity, the raw datasets were programmatically simulated (`scripts/generate_raw_data.py`) with realistic channel economics, Q4 seasonality, multi-touch customer journeys, creative fatigue decay curves, and real-world ad-platform & CRM data quality defects.
