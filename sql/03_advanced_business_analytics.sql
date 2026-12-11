-- =============================================================================
-- 03_advanced_business_analytics.sql
-- MySQL 8.0+ | Senior Data Analyst Business Queries (CTEs, Window Functions)
-- Project: Multi-Channel Marketing Attribution & Budget Optimization
-- =============================================================================

USE marketing_analytics;

-- =============================================================================
-- Q1. Executive Channel Performance & Full Unit Economics (Time-Decay Basis)
-- =============================================================================
WITH spend_agg AS (
    SELECT
        channel_name,
        SUM(impressions) AS impressions,
        SUM(clicks)      AS clicks,
        ROUND(SUM(spend), 2) AS total_spend
    FROM fact_ad_spend
    GROUP BY channel_name
),
attr_agg AS (
    SELECT
        channel_name,
        ROUND(SUM(wt_time_decay), 1)                  AS attributed_leads,
        ROUND(SUM(CASE WHEN is_won = 1 THEN wt_time_decay ELSE 0 END), 1) AS attributed_wins,
        ROUND(SUM(rev_time_decay), 2)                 AS time_decay_revenue,
        ROUND(SUM(ltv_time_decay), 2)                 AS time_decay_12m_ltv
    FROM fact_attribution
    GROUP BY channel_name
)
SELECT
    s.channel_name,
    s.total_spend,
    s.impressions,
    s.clicks,
    ROUND(s.clicks / NULLIF(s.impressions, 0) * 100, 2) AS ctr_pct,
    ROUND(s.total_spend / NULLIF(s.clicks, 0), 2)       AS cpc,
    a.attributed_leads,
    a.attributed_wins,
    ROUND(s.total_spend / NULLIF(a.attributed_leads, 0), 2) AS cpl,
    ROUND(s.total_spend / NULLIF(a.attributed_wins, 0), 2)  AS cac,
    a.time_decay_revenue,
    ROUND(a.time_decay_revenue / NULLIF(s.total_spend, 0), 2) AS roas_time_decay,
    a.time_decay_12m_ltv,
    ROUND(a.time_decay_12m_ltv / NULLIF(s.total_spend, 0), 2) AS ltv_to_cac_ratio
FROM spend_agg s
JOIN attr_agg a ON s.channel_name = a.channel_name
ORDER BY roas_time_decay DESC;


-- =============================================================================
-- Q2. Multi-Touch Attribution Model Comparison (Last vs First vs Linear vs Decay)
--     Proves how naive Last-Touch undervalues top-of-funnel Meta & YouTube!
-- =============================================================================
WITH spend_ch AS (
    SELECT channel_name, ROUND(SUM(spend), 2) AS total_spend
    FROM fact_ad_spend
    GROUP BY channel_name
),
attr_ch AS (
    SELECT
        channel_name,
        ROUND(SUM(rev_last_touch), 2)  AS rev_last_touch,
        ROUND(SUM(rev_first_touch), 2) AS rev_first_touch,
        ROUND(SUM(rev_linear), 2)      AS rev_linear,
        ROUND(SUM(rev_time_decay), 2)  AS rev_time_decay
    FROM fact_attribution
    GROUP BY channel_name
)
SELECT
    s.channel_name,
    s.total_spend,
    a.rev_last_touch,
    ROUND(a.rev_last_touch  / s.total_spend, 2) AS roas_last_touch,
    a.rev_first_touch,
    ROUND(a.rev_first_touch / s.total_spend, 2) AS roas_first_touch,
    a.rev_linear,
    ROUND(a.rev_linear      / s.total_spend, 2) AS roas_linear,
    a.rev_time_decay,
    ROUND(a.rev_time_decay  / s.total_spend, 2) AS roas_time_decay,
    ROUND((a.rev_time_decay - a.rev_last_touch) / NULLIF(a.rev_last_touch, 0) * 100, 1) AS credit_shift_vs_last_pct
FROM spend_ch s
JOIN attr_ch a ON s.channel_name = a.channel_name
ORDER BY credit_shift_vs_last_pct DESC;


-- =============================================================================
-- Q3. Wasted Spend Detection (High-Spend, Sub-1.0x ROAS Campaigns)
-- =============================================================================
WITH camp_spend AS (
    SELECT
        f.campaign_id,
        c.campaign_name,
        c.channel_name,
        c.objective,
        c.funnel_stage,
        ROUND(SUM(f.spend), 2) AS total_spend,
        SUM(f.clicks)          AS total_clicks
    FROM fact_ad_spend f
    JOIN dim_campaign c ON f.campaign_id = c.campaign_id
    GROUP BY f.campaign_id, c.campaign_name, c.channel_name, c.objective, c.funnel_stage
),
camp_rev AS (
    SELECT
        campaign_id,
        ROUND(SUM(rev_time_decay), 2) AS rev_time_decay,
        ROUND(SUM(rev_last_touch), 2) AS rev_last_touch,
        ROUND(SUM(CASE WHEN is_won = 1 THEN wt_time_decay ELSE 0 END), 1) AS attr_wins
    FROM fact_attribution
    GROUP BY campaign_id
)
SELECT
    s.campaign_id,
    s.campaign_name,
    s.channel_name,
    s.funnel_stage,
    s.total_spend,
    COALESCE(r.rev_time_decay, 0) AS rev_time_decay,
    ROUND(COALESCE(r.rev_time_decay, 0) / NULLIF(s.total_spend, 0), 2) AS roas_time_decay,
    ROUND(s.total_spend / (SELECT SUM(spend) FROM fact_ad_spend) * 100, 2) AS pct_of_total_budget,
    CASE
        WHEN COALESCE(r.rev_time_decay, 0) / NULLIF(s.total_spend, 0) < 1.0 THEN 'CUT / PAUSE (Wasted Spend)'
        WHEN COALESCE(r.rev_time_decay, 0) / NULLIF(s.total_spend, 0) >= 3.5 THEN 'SCALE (High Efficiency)'
        ELSE 'OPTIMIZE / MAINTAIN'
    END AS action_recommendation
FROM camp_spend s
LEFT JOIN camp_rev r ON s.campaign_id = r.campaign_id
WHERE s.total_spend >= 10000
  AND COALESCE(r.rev_time_decay, 0) / NULLIF(s.total_spend, 0) < 1.0
ORDER BY s.total_spend DESC;


-- =============================================================================
-- Q4. Creative Fatigue Analysis (CTR Drop & CPC Inflation by Creative Age)
-- =============================================================================
SELECT
    channel_name,
    creative_age_band,
    COUNT(DISTINCT creative_id)                        AS active_creatives,
    ROUND(SUM(spend), 2)                               AS total_spend,
    ROUND(SUM(clicks) / NULLIF(SUM(impressions), 0) * 100, 2) AS avg_ctr_pct,
    ROUND(SUM(spend) / NULLIF(SUM(clicks), 0), 2)      AS avg_cpc
FROM fact_ad_spend
WHERE channel_name IN ('Meta Ads', 'YouTube Ads', 'LinkedIn Ads')
GROUP BY channel_name, creative_age_band
ORDER BY channel_name, creative_age_band;


-- =============================================================================
-- Q5. Monthly Pacing, MoM Revenue Growth & Rolling 3-Month ROAS (Window Functions)
-- =============================================================================
WITH monthly_spend AS (
    SELECT
        d.year_month,
        ROUND(SUM(f.spend), 2) AS monthly_spend
    FROM fact_ad_spend f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year_month
),
monthly_rev AS (
    SELECT
        DATE_FORMAT(created_date, '%Y-%m') AS year_month,
        COUNT(*)                           AS total_leads,
        SUM(is_won)                        AS won_deals,
        ROUND(SUM(deal_value), 2)          AS total_revenue
    FROM fact_crm_leads
    GROUP BY DATE_FORMAT(created_date, '%Y-%m')
),
combined AS (
    SELECT
        s.year_month,
        s.monthly_spend,
        r.total_leads,
        r.won_deals,
        r.total_revenue,
        ROUND(r.total_revenue / NULLIF(s.monthly_spend, 0), 2) AS mer_roas
    FROM monthly_spend s
    JOIN monthly_rev r ON s.year_month = r.year_month
)
SELECT
    year_month,
    monthly_spend,
    total_leads,
    won_deals,
    total_revenue,
    mer_roas,
    ROUND(
        (total_revenue - LAG(total_revenue) OVER (ORDER BY year_month))
        / NULLIF(LAG(total_revenue) OVER (ORDER BY year_month), 0) * 100,
        1
    ) AS mom_rev_growth_pct,
    ROUND(
        AVG(mer_roas) OVER (ORDER BY year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),
        2
    ) AS rolling_3m_roas
FROM combined
ORDER BY year_month;


-- =============================================================================
-- Q6. Full-Funnel Conversion Rates & Deal Value by Channel
-- =============================================================================
SELECT
    last_touch_channel AS channel_name,
    COUNT(*)           AS total_leads,
    SUM(is_mql)        AS mqls,
    SUM(is_sql)        AS sqls,
    SUM(is_won)        AS closed_won,
    ROUND(SUM(is_mql) / NULLIF(COUNT(*), 0) * 100, 1)      AS lead_to_mql_pct,
    ROUND(SUM(is_sql) / NULLIF(SUM(is_mql), 0) * 100, 1)   AS mql_to_sql_pct,
    ROUND(SUM(is_won) / NULLIF(SUM(is_sql), 0) * 100, 1)   AS sql_to_won_pct,
    ROUND(SUM(is_won) / NULLIF(COUNT(*), 0) * 100, 1)      AS overall_win_rate_pct,
    ROUND(SUM(deal_value) / NULLIF(SUM(is_won), 0), 2)     AS avg_deal_size,
    ROUND(AVG(sales_cycle_days), 1)                        AS avg_sales_cycle_days
FROM fact_crm_leads
GROUP BY last_touch_channel
ORDER BY avg_deal_size DESC;


-- =============================================================================
-- Q7. Assisted Conversions & Journey Role (Introducer vs. Closer Analysis)
-- =============================================================================
SELECT
    channel_name,
    SUM(CASE WHEN is_won = 1 AND touch_position = 1 AND total_touches > 1 THEN 1 ELSE 0 END) AS first_touch_assists,
    SUM(CASE WHEN is_won = 1 AND touch_position > 1 AND touch_position < total_touches THEN 1 ELSE 0 END) AS mid_funnel_assists,
    SUM(CASE WHEN is_won = 1 AND touch_position = total_touches THEN 1 ELSE 0 END) AS last_touch_closes,
    ROUND(
        SUM(CASE WHEN is_won = 1 AND touch_position < total_touches THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN is_won = 1 AND touch_position = total_touches THEN 1 ELSE 0 END), 0),
        2
    ) AS assist_to_close_ratio
FROM fact_attribution
GROUP BY channel_name
ORDER BY assist_to_close_ratio DESC;


-- =============================================================================
-- Q8. Budget Reallocation Opportunity Model (Reallocate 70% of Wasted Spend)
--     Applies a conservative 0.85x diminishing-returns factor on reallocated funds
-- =============================================================================
WITH camp_perf AS (
    SELECT
        f.campaign_id,
        c.channel_name,
        SUM(f.spend) AS spend,
        COALESCE(a.rev_td, 0) AS rev_td,
        COALESCE(a.rev_td, 0) / NULLIF(SUM(f.spend), 0) AS roas_td
    FROM fact_ad_spend f
    JOIN dim_campaign c ON f.campaign_id = c.campaign_id
    LEFT JOIN (
        SELECT campaign_id, SUM(rev_time_decay) AS rev_td
        FROM fact_attribution
        GROUP BY campaign_id
    ) a ON f.campaign_id = a.campaign_id
    GROUP BY f.campaign_id, c.channel_name
),
buckets AS (
    SELECT
        SUM(CASE WHEN roas_td < 1.0 THEN spend ELSE 0 END) AS wasted_pool_spend,
        SUM(CASE WHEN roas_td < 1.0 THEN rev_td ELSE 0 END) AS wasted_pool_rev,
        SUM(CASE WHEN roas_td >= 3.5 THEN rev_td ELSE 0 END)
            / NULLIF(SUM(CASE WHEN roas_td >= 3.5 THEN spend ELSE 0 END), 0) AS star_campaigns_avg_roas,
        SUM(spend) AS total_spend,
        SUM(rev_td) AS total_revenue
    FROM camp_perf
)
SELECT
    ROUND(total_spend, 2)                                     AS current_total_spend,
    ROUND(total_revenue, 2)                                   AS current_total_revenue,
    ROUND(total_revenue / total_spend, 2)                     AS current_blended_roas,
    ROUND(wasted_pool_spend, 2)                               AS wasted_campaign_spend,
    ROUND(wasted_pool_spend * 0.70, 2)                        AS budget_reallocated_70pct,
    ROUND(star_campaigns_avg_roas, 2)                         AS target_star_roas,
    ROUND(
        (wasted_pool_spend * 0.70) * (star_campaigns_avg_roas * 0.85)
        - (wasted_pool_rev * 0.70),
        2
    ) AS projected_net_revenue_lift,
    ROUND(
        (total_revenue + (wasted_pool_spend * 0.70) * (star_campaigns_avg_roas * 0.85) - (wasted_pool_rev * 0.70))
        / total_spend,
        2
    ) AS projected_blended_roas
FROM buckets;
