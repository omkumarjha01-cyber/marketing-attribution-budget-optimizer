# Power BI Desktop Build Guide (3-Page Executive Dashboard)

This guide lets you assemble the production `.pbix` file in **~20–25 minutes** using the clean Star Schema tables exported from MySQL (`data/clean/*.csv`), custom theme (`marketing_executive_theme.json`), and complete DAX library (`dax_measures.dax`).

---

## Step 1: Load Clean Star Schema Tables
Open **Power BI Desktop** → **Get Data** (either **MySQL Database** connecting to `marketing_analytics`, or **Text/CSV** pointing to `data/clean/`):

Load these **7 Star Schema tables** + 1 audit table:
1. `dim_date.csv` *(Mark as Date Table on `date_key`)*
2. `dim_channel.csv`
3. `dim_campaign.csv`
4. `fact_ad_spend.csv`
5. `fact_crm_leads.csv`
6. `fact_touchpoints.csv`
7. `fact_attribution.csv`
8. `dq_audit_summary.csv` *(Standalone table for Page 3 Data Quality panel)*

---

## Step 2: Configure Star Schema Relationships (Model View)

```mermaid
erDiagram
    dim_date ||--o{ fact_ad_spend : "date_key -> date_key"
    dim_date ||--o{ fact_crm_leads : "date_key -> created_date"
    dim_date ||--o{ fact_attribution : "date_key -> created_date"
    dim_channel ||--o{ dim_campaign : "channel_name"
    dim_channel ||--o{ fact_ad_spend : "channel_name"
    dim_channel ||--o{ fact_attribution : "channel_name"
    dim_campaign ||--o{ fact_ad_spend : "campaign_id"
    dim_campaign ||--o{ fact_crm_leads : "campaign_id"
    dim_campaign ||--o{ fact_attribution : "campaign_id"
```

> **Modeling Best Practice (Interview Talking Point!):**
> Keep all relationships **One-to-Many (`1:*`)** with **Single-direction cross-filtering** (Dimensions filter Facts — never bi-directional unless specifically justified). Create a blank `_Measures` table (Home → Enter Data) to hold all DAX measures cleanly.

---

## Step 3: Import Theme & Add DAX Measures
1. Go to **View → Themes → Browse for themes** → select `powerbi/marketing_executive_theme.json`.
2. Create a disconnected slicer table for the interactive attribution switcher (**Modeling → New Table**):
   ```dax
   AttributionModel = DATATABLE("Model", STRING, {{"Time-Decay"}, {"Last-Touch"}, {"First-Touch"}, {"Linear"}})
   ```
3. Create two **What-If Numeric Range Parameters** (**Modeling → New Parameter → Numeric range**):
   - `ReallocPct`: Min `0.0`, Max `1.0`, Increment `0.05`, Default `0.70` (Format as `%`)
   - `DiminishingFactor`: Min `0.60`, Max `1.00`, Increment `0.05`, Default `0.85` (Format as `0.00`)
4. Copy-paste the measures from `powerbi/dax_measures.dax` into your `_Measures` table.

---

## Step 4: Build the 3 Executive Dashboard Pages

### Page 1: Executive Revenue & Full-Funnel Overview
*Audience: CMO / VP of Marketing*
- **Top Slicer Bar:** `dim_date[quarter_lbl]`, `dim_channel[channel_name]`, `dim_campaign[target_region]`, `AttributionModel[Model]`
- **Row 1 — 5 KPI Cards:**
  1. `Total Ad Spend` (`$1.20M`)
  2. `Total CRM Revenue` (`$5.25M`)
  3. `Blended MER (ROAS)` (`4.38x`)
  4. `Attributed CAC` (`$1,243`)
  5. `LTV to CAC Ratio` (`8.18x`)
- **Row 2 (Left — 60% width) — Line & Clustered Column Chart:**
  - X-Axis: `dim_date[month_name]` (sorted by `month_num`)
  - Column Y-Axis: `Total Ad Spend`, `Total CRM Revenue`
  - Line Y-Axis: `Rolling 3M MER (ROAS)`
- **Row 2 (Right — 40% width) — Funnel Visual:**
  - Values: `Total Leads` (6,482) → `Total MQLs` (4,149) → `Total SQLs` (1,934) → `Closed Won Deals` (965)
- **Row 3 — Channel Unit Economics Matrix:**
  - Rows: `dim_channel[channel_name]`
  - Values: `Total Ad Spend`, `CTR %`, `Avg CPC`, `Attributed Wins (Time-Decay)`, `Attributed CAC`, `Selected Attribution ROAS`, `LTV to CAC Ratio`
  - Add conditional formatting data bars on `Selected Attribution ROAS`.

---

### Page 2: Multi-Touch Attribution & Creative Fatigue Deep Dive
*Audience: Performance Marketing & Demand Gen Leads*
- **Top Left — Clustered Bar Chart ("Last-Touch vs. Time-Decay ROAS"):**
  - Y-Axis: `dim_channel[channel_name]`
  - X-Axis: `Last-Touch ROAS`, `Time-Decay ROAS`
  - *Highlight Story:* Shows YouTube jumping `0.49x → 2.63x` and Meta jumping `1.37x → 3.28x`.
- **Top Right — Bar Chart ("Attribution Credit Shift % — TD vs LT"):**
  - Y-Axis: `dim_channel[channel_name]`
  - X-Axis: `Attribution Credit Shift % (TD vs LT)` (Green for positive shift, Red for negative shift)
- **Bottom Left — Stacked Bar Chart ("Journey Role: Assisted Wins vs. Last-Touch Closes"):**
  - Y-Axis: `dim_channel[channel_name]`
  - X-Axis: `Assisted Conversions (Won)`, `Last-Touch Closes (Won)`
- **Bottom Right — Line Chart ("Creative Fatigue Curve: CTR % by Creative Age Band"):**
  - X-Axis: `fact_ad_spend[creative_age_band]`
  - Y-Axis: `CTR %`
  - Legend: `dim_channel[channel_name]` (filtered to Meta Ads, YouTube Ads, LinkedIn Ads)

---

### Page 3: Wasted Spend Audit, Budget Simulator & Data Quality
*Audience: Marketing Ops, Finance & Analytics Leadership*
- **Top Interactive Control Strip:**
  - Slicer 1: `ReallocPct` slider (Default `70%`)
  - Slicer 2: `DiminishingFactor` slider (Default `0.85`)
  - 3 Live Output Cards: `Wasted Campaign Spend` (`$314.6K`), `Projected Net Revenue Lift` (`+$1.24M`), `Projected Optimized ROAS` (`5.41x`)
- **Middle — Scatter Plot ("Campaign Spend vs. Time-Decay ROAS Quadrant"):**
  - Values: `dim_campaign[campaign_name]`
  - X-Axis: `Total Ad Spend`
  - Y-Axis: `Time-Decay ROAS`
  - Legend: `dim_channel[channel_name]`
  - Add constant reference line at `Y = 1.0` (Break-even) and `Y = 3.5` (Scale Threshold).
- **Bottom Left — Actionable Wasted Campaigns Table:**
  - Filtered to `Time-Decay ROAS < 1.0`
  - Columns: `campaign_id`, `campaign_name`, `channel_name`, `Total Ad Spend`, `Time-Decay Revenue`, `Time-Decay ROAS`
- **Bottom Right — ELT Data Quality Audit Table (`dq_audit_summary`):**
  - Shows Raw Rows (37,314) vs. Clean Rows (36,178), Rows Removed/Quarantined (1,136), and exact cleaning rules verified.
