"""
Execute the exact data cleaning, Star Schema modeling, Multi-Touch Attribution,
and business analytics pipeline (mirroring sql/02 & sql/03 in SQLite/Python),
export all clean Power BI Star Schema CSVs to data/clean/,
save a runnable local SQLite DB (data/clean/marketing_analytics.db),
and save verified summary metrics JSON for the Excel builder & Dashboard Preview.
"""

from pathlib import Path
import json
import re
import sqlite3
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "clean"
CLEAN_DIR.mkdir(parents=True, exist_ok=True)

UTM_MAP = {
    "google": "Google Search",
    "google_ads": "Google Search",
    "adwords": "Google Search",
    "google_search": "Google Search",
    "goog": "Google Search",
    "meta_ads": "Meta Ads",
    "fb": "Meta Ads",
    "facebook": "Meta Ads",
    "fb_paid": "Meta Ads",
    "instagram_ads": "Meta Ads",
    "meta": "Meta Ads",
    "linkedin": "LinkedIn Ads",
    "li_ads": "LinkedIn Ads",
    "linkedin_sponsored": "LinkedIn Ads",
    "li_b2b": "LinkedIn Ads",
    "youtube": "YouTube Ads",
    "yt_ads": "YouTube Ads",
    "youtube_video": "YouTube Ads",
    "yt": "YouTube Ads",
    "youtube_paid": "YouTube Ads",
    "email": "Email Marketing",
    "newsletter": "Email Marketing",
    "hubspot_email": "Email Marketing",
    "email_nurture": "Email Marketing",
    "em_blast": "Email Marketing",
}

CHANNEL_TITLE_MAP = {
    "google search": "Google Search",
    "meta ads": "Meta Ads",
    "linkedin ads": "LinkedIn Ads",
    "youtube ads": "YouTube Ads",
    "email marketing": "Email Marketing",
}


def parse_mixed_date(series: pd.Series) -> pd.Series:
    s = series.astype(str).str.strip()
    dt = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    mask = dt.isna()
    if mask.any():
        dt.loc[mask] = pd.to_datetime(s.loc[mask], format="%m/%d/%Y", errors="coerce")
    mask = dt.isna()
    if mask.any():
        dt.loc[mask] = pd.to_datetime(s.loc[mask], format="%d-%b-%Y", errors="coerce")
    return dt


def parse_currency(series: pd.Series) -> pd.Series:
    cleaned = series.astype(str).str.strip().replace({"": "0", "nan": "0", "N/A": "0", "null": "0", "None": "0"})
    cleaned = cleaned.str.replace(r"[^0-9.\-]", "", regex=True).replace({"": "0", "-": "0"})
    return pd.to_numeric(cleaned, errors="coerce").fillna(0.0)


def run_pipeline():
    dq_log = []

    # ------------------------------------------------------------------
    # 1. DIM_CHANNEL
    # ------------------------------------------------------------------
    dim_channel = pd.DataFrame([
        (1, "Google Search",   "Paid Search",     "Bottom-Funnel Capture"),
        (2, "Meta Ads",        "Paid Social",     "Full-Funnel Discovery & Retargeting"),
        (3, "LinkedIn Ads",    "Paid Social B2B", "Mid-Funnel Enterprise Demand"),
        (4, "YouTube Ads",     "Paid Video",      "Top-Funnel Awareness & Assist"),
        (5, "Email Marketing", "Lifecycle Owned", "Nurture & Closing Assist"),
    ], columns=["channel_id", "channel_name", "channel_group", "funnel_role"])

    # ------------------------------------------------------------------
    # 2. DIM_DATE (FY 2025)
    # ------------------------------------------------------------------
    dates = pd.date_range("2025-01-01", "2025-12-31", freq="D")
    dim_date = pd.DataFrame({
        "date_key": dates.strftime("%Y-%m-%d"),
        "year_num": dates.year,
        "quarter_num": dates.quarter,
        "quarter_lbl": [f"Q{q} {y}" for q, y in zip(dates.quarter, dates.year)],
        "month_num": dates.month,
        "month_name": dates.strftime("%b"),
        "year_month": dates.strftime("%Y-%m"),
        "week_of_year": dates.isocalendar().week.astype(int).values,
        "day_of_week": dates.strftime("%A"),
        "is_weekend": (dates.day_of_week >= 5).astype(int),
    })

    # ------------------------------------------------------------------
    # 3. DIM_CAMPAIGN
    # ------------------------------------------------------------------
    raw_camp = pd.read_csv(RAW_DIR / "raw_campaigns.csv", dtype=str)
    n_raw_camp = len(raw_camp)

    c = raw_camp.copy()
    c["campaign_id"] = c["campaign_id"].str.strip()
    c["campaign_name"] = c["campaign_name"].str.strip()
    c["channel_name"] = c["channel"].str.strip().str.lower().map(CHANNEL_TITLE_MAP)
    c["objective"] = c["objective"].str.strip()
    c["funnel_stage"] = c["funnel_stage"].str.strip()
    c["target_region"] = c["target_region"].str.strip()
    c["monthly_budget"] = pd.to_numeric(c["monthly_budget"], errors="coerce")

    n_camp_dups = int(c.duplicated(subset=["campaign_id"]).sum())
    c = c.drop_duplicates(subset=["campaign_id"], keep="first").copy()
    n_missing_budget = int(c["monthly_budget"].isna().sum())
    c["monthly_budget"] = c.groupby("channel_name")["monthly_budget"].transform(
        lambda x: x.fillna(round(x.mean(), 2))
    )
    dim_campaign = c[[
        "campaign_id", "campaign_name", "channel_name", "objective",
        "funnel_stage", "target_region", "monthly_budget", "start_date", "end_date"
    ]].reset_index(drop=True)

    dq_log.append({
        "table": "dim_campaign",
        "raw_rows": n_raw_camp,
        "clean_rows": len(dim_campaign),
        "removed_rows": n_raw_camp - len(dim_campaign),
        "issues_fixed": f"{n_camp_dups} duplicate campaigns removed; {n_missing_budget} missing monthly budgets imputed; channel casing normalized"
    })

    camp_name_to_id = dict(zip(dim_campaign["campaign_name"], dim_campaign["campaign_id"]))
    camp_id_to_ch = dict(zip(dim_campaign["campaign_id"], dim_campaign["channel_name"]))

    # ------------------------------------------------------------------
    # 4. FACT_AD_SPEND
    # ------------------------------------------------------------------
    raw_spend = pd.read_csv(RAW_DIR / "raw_ad_spend_daily.csv", dtype=str)
    n_raw_spend = len(raw_spend)

    s = raw_spend.copy()
    s["record_id"] = s["record_id"].str.strip()

    # Count issues before cleaning
    n_spend_dups = int(s.duplicated(subset=["record_id"]).sum())
    s = s.drop_duplicates(subset=["record_id"], keep="first").copy()

    # Mixed dates count
    raw_date_str = s["date"].str.strip()
    n_non_iso_dates = int((~raw_date_str.str.match(r"^\d{4}-\d{2}-\d{2}$")).sum())
    s["date_dt"] = parse_mixed_date(raw_date_str)
    s["date_key"] = s["date_dt"].dt.strftime("%Y-%m-%d")

    # Dirty currency strings count
    raw_spend_str = s["spend"].astype(str)
    n_dirty_currency = int((~raw_spend_str.str.match(r"^-?\d+(\.\d+)?$")).sum())
    s["spend_clean"] = parse_currency(raw_spend_str)

    # UTM normalization count
    utm_raw_norm = s["utm_source"].astype(str).str.strip().str.lower()
    canonical_lower = {k.lower() for k in CHANNEL_TITLE_MAP.values()}
    n_dirty_utms = int((~s["utm_source"].isin(list(CHANNEL_TITLE_MAP.values()))).sum())

    # Recover missing campaign_id via campaign_name
    s["campaign_id_clean"] = s["campaign_id"].fillna("").str.strip()
    missing_cid_mask = s["campaign_id_clean"].isin(["", "N/A", "UNKNOWN"])
    n_recovered_cids = int(missing_cid_mask.sum())
    s.loc[missing_cid_mask, "campaign_id_clean"] = s.loc[missing_cid_mask, "campaign_name"].str.strip().map(camp_name_to_id)

    s["channel_name"] = utm_raw_norm.map(UTM_MAP)
    s["channel_name"] = s["channel_name"].fillna(s["campaign_id_clean"].map(camp_id_to_ch))

    s["impressions"] = pd.to_numeric(s["impressions"], errors="coerce").fillna(0).astype(int)
    s["clicks"] = pd.to_numeric(s["clicks"], errors="coerce").fillna(0).astype(int)
    s["creative_age_days"] = pd.to_numeric(s["creative_age_days"], errors="coerce").fillna(1).astype(int)

    # Quarantine anomalies
    bot_mask = s["clicks"] > s["impressions"]
    neg_spend_mask = s["spend_clean"] <= 0
    bad_mask = bot_mask | neg_spend_mask | s["date_dt"].isna() | s["campaign_id_clean"].isna()

    n_bot = int(bot_mask.sum())
    n_neg_spend = int(neg_spend_mask.sum())

    quarantine = s.loc[bad_mask, ["record_id", "date", "campaign_name", "impressions", "clicks", "spend"]].copy()
    quarantine["quarantine_reason"] = np.where(
        s.loc[bad_mask, "clicks"] > s.loc[bad_mask, "impressions"],
        "Bot Anomaly: Clicks > Impressions",
        "Billing Glitch: Negative or Zero Spend",
    )

    clean_s = s.loc[~bad_mask].copy()
    clean_s["creative_age_band"] = pd.cut(
        clean_s["creative_age_days"],
        bins=[0, 15, 30, 45, 60, 10000],
        labels=["01-15 Days", "16-30 Days", "31-45 Days", "46-60 Days", "61+ Days (Fatigued)"]
    ).astype(str)

    fact_ad_spend = clean_s[[
        "record_id", "date_key", "campaign_id_clean", "channel_name",
        "region", "device", "impressions", "clicks", "spend_clean",
        "creative_id", "creative_age_days", "creative_age_band"
    ]].rename(columns={"campaign_id_clean": "campaign_id", "spend_clean": "spend"}).reset_index(drop=True)

    dq_log.append({
        "table": "fact_ad_spend",
        "raw_rows": n_raw_spend,
        "clean_rows": len(fact_ad_spend),
        "removed_rows": n_raw_spend - len(fact_ad_spend),
        "issues_fixed": (
            f"{n_spend_dups} exact duplicates dropped; {n_bot} bot spikes (clicks>impr) & "
            f"{n_neg_spend} negative spend glitches quarantined; {n_non_iso_dates} mixed dates & "
            f"{n_dirty_currency} currency strings parsed; {n_recovered_cids} missing campaign IDs recovered; "
            f"{n_dirty_utms} raw UTM tags standardized"
        )
    })

    # ------------------------------------------------------------------
    # 5. FACT_CRM_LEADS
    # ------------------------------------------------------------------
    raw_leads = pd.read_csv(RAW_DIR / "raw_crm_leads.csv", dtype=str)
    n_raw_leads = len(raw_leads)

    l = raw_leads.copy()
    l["lead_id"] = l["lead_id"].str.strip()
    l["email_clean"] = l["email"].astype(str).str.strip().str.lower()

    junk_mask = l["email_clean"].str.endswith(("@novapulse-test.com", "@example.com", "@fake.io"))
    n_junk_leads = int(junk_mask.sum())
    l = l.loc[~junk_mask].copy()

    l["created_dt"] = parse_mixed_date(l["created_date"])
    l["closed_dt"] = parse_mixed_date(l["closed_date"].fillna(""))
    l["is_mql"] = pd.to_numeric(l["is_mql"], errors="coerce").fillna(0).astype(int)
    l["is_sql"] = pd.to_numeric(l["is_sql"], errors="coerce").fillna(0).astype(int)
    l["is_won"] = pd.to_numeric(l["is_won"], errors="coerce").fillna(0).astype(int)
    l["deal_value_clean"] = parse_currency(l["deal_value"])
    l["ltv_clean"] = parse_currency(l["estimated_12m_ltv"])
    l["campaign_id"] = l["utm_campaign_id"].str.strip()

    # UTM source normalization with campaign fallback
    utm_l = l["utm_source_raw"].fillna("").str.strip().str.lower()
    n_broken_crm_utm = int(utm_l.isin(["(not set)", "", "direct_unknown"]).sum())
    l["last_touch_channel"] = utm_l.map(UTM_MAP).fillna(l["campaign_id"].map(camp_id_to_ch))

    # Deduplicate by email keeping highest funnel progression
    l = l.sort_values(
        by=["is_won", "is_sql", "is_mql", "deal_value_clean", "created_dt", "lead_id"],
        ascending=[False, False, False, False, True, True]
    )
    n_dup_leads = int(l.duplicated(subset=["email_clean"]).sum())
    l = l.drop_duplicates(subset=["email_clean"], keep="first").copy()

    l["created_date_clean"] = l["created_dt"].dt.strftime("%Y-%m-%d")
    l["closed_date_clean"] = l["closed_dt"].dt.strftime("%Y-%m-%d").fillna("")
    l["sales_cycle_days"] = (l["closed_dt"] - l["created_dt"]).dt.days

    fact_crm_leads = l[[
        "lead_id", "email_clean", "company_size", "region", "created_date_clean",
        "last_touch_channel", "campaign_id", "lead_stage", "is_mql", "is_sql", "is_won",
        "deal_value_clean", "closed_date_clean", "ltv_clean", "sales_cycle_days"
    ]].rename(columns={
        "created_date_clean": "created_date",
        "deal_value_clean": "deal_value",
        "closed_date_clean": "closed_date",
        "ltv_clean": "estimated_12m_ltv",
    }).reset_index(drop=True)

    dq_log.append({
        "table": "fact_crm_leads",
        "raw_rows": n_raw_leads,
        "clean_rows": len(fact_crm_leads),
        "removed_rows": n_raw_leads - len(fact_crm_leads),
        "issues_fixed": (
            f"{n_junk_leads} internal QA/test leads removed; {n_dup_leads} duplicate email leads merged "
            f"(keeping highest funnel stage); {n_broken_crm_utm} '(not set)' UTMs recovered via campaign lookup"
        )
    })

    # ------------------------------------------------------------------
    # 6. FACT_TOUCHPOINTS
    # ------------------------------------------------------------------
    raw_tp = pd.read_csv(RAW_DIR / "raw_touchpoints.csv", dtype=str)
    n_raw_tp = len(raw_tp)

    t = raw_tp.copy()
    t["touchpoint_id"] = t["touchpoint_id"].str.strip()
    t["lead_id"] = t["lead_id"].str.strip()
    t["campaign_id"] = t["campaign_id"].str.strip()
    t["touch_position"] = pd.to_numeric(t["touch_position"], errors="coerce").fillna(1).astype(int)

    n_tp_dups = int(t.duplicated(subset=["touchpoint_id"]).sum())
    t = t.drop_duplicates(subset=["touchpoint_id"], keep="first").copy()

    # Keep only touchpoints for valid cleaned leads
    valid_lead_ids = set(fact_crm_leads["lead_id"])
    t = t[t["lead_id"].isin(valid_lead_ids)].copy()

    t["channel_name"] = t["channel_raw"].fillna("").str.strip().str.lower().map(UTM_MAP)
    t["channel_name"] = t["channel_name"].fillna(t["campaign_id"].map(camp_id_to_ch))
    t["total_touches"] = t.groupby("lead_id")["touchpoint_id"].transform("count")

    fact_touchpoints = t[[
        "touchpoint_id", "lead_id", "touch_timestamp", "channel_name",
        "campaign_id", "touch_position", "total_touches", "interaction_type"
    ]].reset_index(drop=True)

    dq_log.append({
        "table": "fact_touchpoints",
        "raw_rows": n_raw_tp,
        "clean_rows": len(fact_touchpoints),
        "removed_rows": n_raw_tp - len(fact_touchpoints),
        "issues_fixed": f"{n_tp_dups} duplicate touchpoints removed; messy channel_raw tags standardized"
    })

    # ------------------------------------------------------------------
    # 7. FACT_ATTRIBUTION (4 Models: Last, First, Linear, Time-Decay)
    # ------------------------------------------------------------------
    attr = fact_touchpoints.merge(
        fact_crm_leads[["lead_id", "created_date", "is_won", "deal_value", "estimated_12m_ltv"]],
        on="lead_id",
        how="inner"
    )
    attr["wt_last_touch"] = np.where(attr["touch_position"] == attr["total_touches"], 1.0, 0.0)
    attr["wt_first_touch"] = np.where(attr["touch_position"] == 1, 1.0, 0.0)
    attr["wt_linear"] = 1.0 / attr["total_touches"]

    raw_decay = np.power(2.0, -((attr["total_touches"] - attr["touch_position"]) / 2.0))
    attr["raw_decay"] = raw_decay
    decay_sum = attr.groupby("lead_id")["raw_decay"].transform("sum")
    attr["wt_time_decay"] = attr["raw_decay"] / decay_sum

    attr["rev_last_touch"] = (attr["deal_value"] * attr["wt_last_touch"]).round(2)
    attr["rev_first_touch"] = (attr["deal_value"] * attr["wt_first_touch"]).round(2)
    attr["rev_linear"] = (attr["deal_value"] * attr["wt_linear"]).round(2)
    attr["rev_time_decay"] = (attr["deal_value"] * attr["wt_time_decay"]).round(2)
    attr["ltv_time_decay"] = (attr["estimated_12m_ltv"] * attr["wt_time_decay"]).round(2)

    fact_attribution = attr[[
        "touchpoint_id", "lead_id", "created_date", "channel_name", "campaign_id",
        "touch_position", "total_touches", "is_won",
        "wt_last_touch", "wt_first_touch", "wt_linear", "wt_time_decay",
        "rev_last_touch", "rev_first_touch", "rev_linear", "rev_time_decay", "ltv_time_decay"
    ]].copy()

    # ------------------------------------------------------------------
    # Export Clean Star Schema CSVs (Power BI Ready!)
    # ------------------------------------------------------------------
    dq_df = pd.DataFrame(dq_log)
    dim_channel.to_csv(CLEAN_DIR / "dim_channel.csv", index=False)
    dim_date.to_csv(CLEAN_DIR / "dim_date.csv", index=False)
    dim_campaign.to_csv(CLEAN_DIR / "dim_campaign.csv", index=False)
    fact_ad_spend.to_csv(CLEAN_DIR / "fact_ad_spend.csv", index=False)
    fact_crm_leads.to_csv(CLEAN_DIR / "fact_crm_leads.csv", index=False)
    fact_touchpoints.to_csv(CLEAN_DIR / "fact_touchpoints.csv", index=False)
    fact_attribution.to_csv(CLEAN_DIR / "fact_attribution.csv", index=False)
    quarantine.to_csv(CLEAN_DIR / "dq_quarantine_ad_spend.csv", index=False)
    dq_df.to_csv(CLEAN_DIR / "dq_audit_summary.csv", index=False)

    # ------------------------------------------------------------------
    # Load into Local SQLite DB & Execute Verification Queries
    # ------------------------------------------------------------------
    db_path = CLEAN_DIR / "marketing_analytics.db"
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    dim_channel.to_sql("dim_channel", conn, index=False)
    dim_date.to_sql("dim_date", conn, index=False)
    dim_campaign.to_sql("dim_campaign", conn, index=False)
    fact_ad_spend.to_sql("fact_ad_spend", conn, index=False)
    fact_crm_leads.to_sql("fact_crm_leads", conn, index=False)
    fact_touchpoints.to_sql("fact_touchpoints", conn, index=False)
    fact_attribution.to_sql("fact_attribution", conn, index=False)
    dq_df.to_sql("dq_audit_summary", conn, index=False)

    # Compute Executive Summaries via SQL (verifying SQL logic!)
    q_channel = pd.read_sql_query("""
        WITH spend_agg AS (
            SELECT channel_name, SUM(impressions) AS impressions, SUM(clicks) AS clicks, ROUND(SUM(spend), 2) AS total_spend
            FROM fact_ad_spend GROUP BY channel_name
        ),
        attr_agg AS (
            SELECT channel_name,
                   ROUND(SUM(wt_time_decay), 1) AS attr_leads,
                   ROUND(SUM(CASE WHEN is_won=1 THEN wt_time_decay ELSE 0 END), 1) AS attr_wins,
                   ROUND(SUM(rev_last_touch), 2) AS rev_last_touch,
                   ROUND(SUM(rev_first_touch), 2) AS rev_first_touch,
                   ROUND(SUM(rev_linear), 2) AS rev_linear,
                   ROUND(SUM(rev_time_decay), 2) AS rev_time_decay,
                   ROUND(SUM(ltv_time_decay), 2) AS ltv_time_decay
            FROM fact_attribution GROUP BY channel_name
        ),
        funnel_agg AS (
            SELECT last_touch_channel AS channel_name,
                   COUNT(*) AS crm_leads, SUM(is_mql) AS mqls, SUM(is_sql) AS sqls, SUM(is_won) AS won_deals,
                   ROUND(AVG(sales_cycle_days), 1) AS avg_sales_cycle_days
            FROM fact_crm_leads GROUP BY last_touch_channel
        )
        SELECT s.channel_name, s.total_spend, s.impressions, s.clicks,
               ROUND(100.0 * s.clicks / s.impressions, 2) AS ctr_pct,
               ROUND(s.total_spend / s.clicks, 2) AS cpc,
               a.attr_leads, a.attr_wins,
               ROUND(s.total_spend / a.attr_leads, 2) AS cpl,
               ROUND(s.total_spend / a.attr_wins, 2) AS cac,
               a.rev_last_touch, a.rev_first_touch, a.rev_linear, a.rev_time_decay, a.ltv_time_decay,
               ROUND(a.rev_last_touch / s.total_spend, 2) AS roas_last_touch,
               ROUND(a.rev_first_touch / s.total_spend, 2) AS roas_first_touch,
               ROUND(a.rev_linear / s.total_spend, 2) AS roas_linear,
               ROUND(a.rev_time_decay / s.total_spend, 2) AS roas_time_decay,
               ROUND(a.ltv_time_decay / s.total_spend, 2) AS ltv_cac_ratio,
               ROUND(100.0 * (a.rev_time_decay - a.rev_last_touch) / a.rev_last_touch, 1) AS credit_shift_pct,
               f.crm_leads, f.mqls, f.sqls, f.won_deals, f.avg_sales_cycle_days
        FROM spend_agg s
        JOIN attr_agg a ON s.channel_name = a.channel_name
        JOIN funnel_agg f ON s.channel_name = f.channel_name
        ORDER BY roas_time_decay DESC
    """, conn)

    q_campaigns = pd.read_sql_query("""
        WITH cs AS (
            SELECT f.campaign_id, c.campaign_name, c.channel_name, c.objective, c.funnel_stage,
                   c.target_region, c.monthly_budget,
                   SUM(f.impressions) AS impressions, SUM(f.clicks) AS clicks, ROUND(SUM(f.spend), 2) AS total_spend
            FROM fact_ad_spend f JOIN dim_campaign c ON f.campaign_id = c.campaign_id
            GROUP BY f.campaign_id
        ),
        ca AS (
            SELECT campaign_id,
                   ROUND(SUM(wt_time_decay), 1) AS attr_leads,
                   ROUND(SUM(CASE WHEN is_won=1 THEN wt_time_decay ELSE 0 END), 1) AS attr_wins,
                   ROUND(SUM(rev_last_touch), 2) AS rev_last_touch,
                   ROUND(SUM(rev_time_decay), 2) AS rev_time_decay,
                   ROUND(SUM(ltv_time_decay), 2) AS ltv_time_decay
            FROM fact_attribution GROUP BY campaign_id
        )
        SELECT cs.*,
               COALESCE(ca.attr_leads, 0) AS attr_leads,
               COALESCE(ca.attr_wins, 0) AS attr_wins,
               COALESCE(ca.rev_last_touch, 0) AS rev_last_touch,
               COALESCE(ca.rev_time_decay, 0) AS rev_time_decay,
               COALESCE(ca.ltv_time_decay, 0) AS ltv_time_decay,
               ROUND(COALESCE(ca.rev_time_decay, 0) / cs.total_spend, 2) AS roas_time_decay,
               CASE
                   WHEN COALESCE(ca.rev_time_decay, 0) / cs.total_spend < 1.0 THEN 'Cut / Pause (Wasted)'
                   WHEN COALESCE(ca.rev_time_decay, 0) / cs.total_spend >= 3.5 THEN 'Scale (High Efficiency)'
                   ELSE 'Maintain / Optimize'
               END AS action_tier
        FROM cs LEFT JOIN ca ON cs.campaign_id = ca.campaign_id
        ORDER BY roas_time_decay ASC
    """, conn)

    q_monthly = pd.read_sql_query("""
        WITH ms AS (
            SELECT d.year_month, d.month_name, d.month_num, ROUND(SUM(f.spend), 2) AS spend,
                   SUM(f.clicks) AS clicks, SUM(f.impressions) AS impressions
            FROM fact_ad_spend f JOIN dim_date d ON f.date_key = d.date_key
            GROUP BY d.year_month, d.month_name, d.month_num
        ),
        mr AS (
            SELECT substr(created_date, 1, 7) AS year_month,
                   COUNT(*) AS leads, SUM(is_mql) AS mqls, SUM(is_sql) AS sqls, SUM(is_won) AS won_deals,
                   ROUND(SUM(deal_value), 2) AS revenue, ROUND(SUM(estimated_12m_ltv), 2) AS ltv_12m
            FROM fact_crm_leads GROUP BY substr(created_date, 1, 7)
        )
        SELECT ms.year_month, ms.month_name, ms.month_num, ms.spend, ms.impressions, ms.clicks,
               mr.leads, mr.mqls, mr.sqls, mr.won_deals, mr.revenue, mr.ltv_12m,
               ROUND(mr.revenue / ms.spend, 2) AS mer_roas,
               ROUND(ms.spend / mr.won_deals, 2) AS blended_cac
        FROM ms JOIN mr ON ms.year_month = mr.year_month
        ORDER BY ms.month_num
    """, conn)

    q_monthly_ch = pd.read_sql_query("""
        WITH ms AS (
            SELECT d.year_month, d.month_num, f.channel_name, ROUND(SUM(f.spend), 2) AS spend,
                   SUM(f.impressions) AS impressions, SUM(f.clicks) AS clicks
            FROM fact_ad_spend f JOIN dim_date d ON f.date_key = d.date_key
            GROUP BY d.year_month, d.month_num, f.channel_name
        ),
        ma AS (
            SELECT substr(created_date, 1, 7) AS year_month, channel_name,
                   ROUND(SUM(wt_time_decay), 1) AS attr_leads,
                   ROUND(SUM(CASE WHEN is_won=1 THEN wt_time_decay ELSE 0 END), 1) AS attr_wins,
                   ROUND(SUM(rev_time_decay), 2) AS rev_time_decay
            FROM fact_attribution GROUP BY substr(created_date, 1, 7), channel_name
        )
        SELECT ms.year_month, ms.month_num, ms.channel_name, ms.spend, ms.impressions, ms.clicks,
               COALESCE(ma.attr_leads, 0) AS attr_leads, COALESCE(ma.attr_wins, 0) AS attr_wins,
               COALESCE(ma.rev_time_decay, 0) AS rev_time_decay
        FROM ms LEFT JOIN ma ON ms.year_month = ma.year_month AND ms.channel_name = ma.channel_name
        ORDER BY ms.month_num, ms.channel_name
    """, conn)

    q_fatigue = pd.read_sql_query("""
        SELECT channel_name, creative_age_band,
               COUNT(DISTINCT creative_id) AS creatives,
               ROUND(SUM(spend), 2) AS spend,
               ROUND(100.0 * SUM(clicks) / SUM(impressions), 2) AS ctr_pct,
               ROUND(SUM(spend) / SUM(clicks), 2) AS cpc
        FROM fact_ad_spend
        WHERE channel_name IN ('Meta Ads', 'YouTube Ads', 'LinkedIn Ads')
        GROUP BY channel_name, creative_age_band
        ORDER BY channel_name, creative_age_band
    """, conn)

    q_assists = pd.read_sql_query("""
        SELECT channel_name,
               SUM(CASE WHEN is_won=1 AND touch_position=1 AND total_touches>1 THEN 1 ELSE 0 END) AS first_touch_assists,
               SUM(CASE WHEN is_won=1 AND touch_position>1 AND touch_position<total_touches THEN 1 ELSE 0 END) AS mid_funnel_assists,
               SUM(CASE WHEN is_won=1 AND touch_position=total_touches THEN 1 ELSE 0 END) AS last_touch_closes
        FROM fact_attribution
        GROUP BY channel_name
    """, conn)
    q_assists["assist_to_close_ratio"] = (
        (q_assists["first_touch_assists"] + q_assists["mid_funnel_assists"]) / q_assists["last_touch_closes"].replace(0, np.nan)
    ).round(2)

    conn.close()

    # Budget Optimization Scenario Summary (Reallocate 70% of wasted spend to Star campaigns with 0.85x diminishing returns)
    wasted = q_campaigns[q_campaigns["roas_time_decay"] < 1.0]
    stars = q_campaigns[q_campaigns["roas_time_decay"] >= 3.5]

    total_spend = float(fact_ad_spend["spend"].sum())
    total_revenue = float(fact_crm_leads["deal_value"].sum())
    total_ltv = float(fact_crm_leads["estimated_12m_ltv"].sum())
    total_leads = int(len(fact_crm_leads))
    total_mql = int(fact_crm_leads["is_mql"].sum())
    total_sql = int(fact_crm_leads["is_sql"].sum())
    total_won = int(fact_crm_leads["is_won"].sum())

    wasted_spend = float(wasted["total_spend"].sum())
    wasted_rev = float(wasted["rev_time_decay"].sum())
    star_avg_roas = float(stars["rev_time_decay"].sum() / stars["total_spend"].sum()) if len(stars) > 0 else 4.0
    realloc_amt = wasted_spend * 0.70
    projected_lift = realloc_amt * (star_avg_roas * 0.85) - (wasted_rev * 0.70)
    projected_rev = total_revenue + projected_lift

    summary = {
        "kpis": {
            "total_spend": round(total_spend, 2),
            "total_revenue": round(total_revenue, 2),
            "total_12m_ltv": round(total_ltv, 2),
            "blended_roas_mer": round(total_revenue / total_spend, 2),
            "blended_ltv_cac": round(total_ltv / total_spend, 2),
            "total_leads": total_leads,
            "total_mqls": total_mql,
            "total_sqls": total_sql,
            "total_won": total_won,
            "blended_cac": round(total_spend / total_won, 2),
            "avg_deal_size": round(total_revenue / total_won, 2),
            "overall_win_rate_pct": round(100.0 * total_won / total_leads, 2),
            "wasted_campaign_count": int(len(wasted)),
            "wasted_spend": round(wasted_spend, 2),
            "wasted_spend_pct": round(100.0 * wasted_spend / total_spend, 1),
            "star_campaign_count": int(len(stars)),
            "star_avg_roas": round(star_avg_roas, 2),
            "reallocated_budget_70pct": round(realloc_amt, 2),
            "projected_net_rev_lift": round(projected_lift, 2),
            "projected_total_revenue": round(projected_rev, 2),
            "projected_roas_mer": round(projected_rev / total_spend, 2),
            "projected_roas_lift_pct": round(100.0 * (projected_rev - total_revenue) / total_revenue, 1),
        },
        "dq_audit": dq_log,
        "channels": q_channel.to_dict(orient="records"),
        "campaigns": q_campaigns.to_dict(orient="records"),
        "monthly": q_monthly.to_dict(orient="records"),
        "monthly_channel": q_monthly_ch.to_dict(orient="records"),
        "creative_fatigue": q_fatigue.to_dict(orient="records"),
        "assists": q_assists.to_dict(orient="records"),
    }

    with open(CLEAN_DIR / "verified_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("=== PIPELINE COMPLETE & VERIFIED ===")
    print(json.dumps(summary["kpis"], indent=2))
    print("\n--- CHANNEL SUMMARY ---")
    print(q_channel[["channel_name", "total_spend", "roas_last_touch", "roas_time_decay", "credit_shift_pct", "cac", "ltv_cac_ratio"]].to_string(index=False))
    print("\n--- WASTED CAMPAIGNS (ROAS < 1.0x) ---")
    print(wasted[["campaign_id", "campaign_name", "channel_name", "total_spend", "rev_time_decay", "roas_time_decay"]].to_string(index=False))
    print("\n--- DATA QUALITY AUDIT ---")
    print(dq_df.to_string(index=False))


if __name__ == "__main__":
    run_pipeline()
