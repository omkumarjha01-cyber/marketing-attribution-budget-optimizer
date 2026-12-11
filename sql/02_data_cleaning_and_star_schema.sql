-- =============================================================================
-- 02_data_cleaning_and_star_schema.sql
-- MySQL 8.0+ | Automated Data Cleaning, Quarantine & Star Schema Modeling
-- Project: Multi-Channel Marketing Attribution & Budget Optimization
-- =============================================================================

USE marketing_analytics;

-- Drop downstream tables in dependency order
DROP TABLE IF EXISTS fact_attribution;
DROP TABLE IF EXISTS fact_touchpoints;
DROP TABLE IF EXISTS fact_crm_leads;
DROP TABLE IF EXISTS fact_ad_spend;
DROP TABLE IF EXISTS dq_quarantine_ad_spend;
DROP TABLE IF EXISTS dq_audit_summary;
DROP TABLE IF EXISTS dim_campaign;
DROP TABLE IF EXISTS dim_channel;
DROP TABLE IF EXISTS dim_date;

-- =============================================================================
-- 1. DIM_CHANNEL (Master Channel Taxonomy)
-- =============================================================================
CREATE TABLE dim_channel (
    channel_id     INT PRIMARY KEY,
    channel_name   VARCHAR(50) UNIQUE NOT NULL,
    channel_group  VARCHAR(50) NOT NULL,
    funnel_role    VARCHAR(50) NOT NULL
);

INSERT INTO dim_channel (channel_id, channel_name, channel_group, funnel_role) VALUES
(1, 'Google Search',   'Paid Search',     'Bottom-Funnel Capture'),
(2, 'Meta Ads',        'Paid Social',     'Full-Funnel Discovery & Retargeting'),
(3, 'LinkedIn Ads',    'Paid Social B2B', 'Mid-Funnel Enterprise Demand'),
(4, 'YouTube Ads',     'Paid Video',      'Top-Funnel Awareness & Assist'),
(5, 'Email Marketing', 'Lifecycle Owned', 'Nurture & Closing Assist');

-- =============================================================================
-- 2. DIM_DATE (Calendar Dimension for FY 2025)
-- =============================================================================
CREATE TABLE dim_date (
    date_key     DATE PRIMARY KEY,
    year_num     INT NOT NULL,
    quarter_num  INT NOT NULL,
    quarter_lbl  VARCHAR(10) NOT NULL,
    month_num    INT NOT NULL,
    month_name   VARCHAR(15) NOT NULL,
    year_month   VARCHAR(7) NOT NULL,
    week_of_year INT NOT NULL,
    day_of_week  VARCHAR(12) NOT NULL,
    is_weekend   TINYINT NOT NULL
);

INSERT INTO dim_date
WITH RECURSIVE cal AS (
    SELECT DATE('2025-01-01') AS dt
    UNION ALL
    SELECT DATE_ADD(dt, INTERVAL 1 DAY)
    FROM cal
    WHERE dt < DATE('2025-12-31')
)
SELECT
    dt                                       AS date_key,
    YEAR(dt)                                 AS year_num,
    QUARTER(dt)                              AS quarter_num,
    CONCAT('Q', QUARTER(dt), ' ', YEAR(dt))  AS quarter_lbl,
    MONTH(dt)                                AS month_num,
    DATE_FORMAT(dt, '%b')                    AS month_name,
    DATE_FORMAT(dt, '%Y-%m')                 AS year_month,
    WEEK(dt, 3)                              AS week_of_year,
    DAYNAME(dt)                              AS day_of_week,
    CASE WHEN DAYOFWEEK(dt) IN (1, 7) THEN 1 ELSE 0 END AS is_weekend
FROM cal;

-- =============================================================================
-- 3. DIM_CAMPAIGN (Deduplicated, Standardized Channel & Imputed Missing Budgets)
-- =============================================================================
CREATE TABLE dim_campaign (
    campaign_id     VARCHAR(30) PRIMARY KEY,
    campaign_name   VARCHAR(150) NOT NULL,
    channel_name    VARCHAR(50) NOT NULL,
    objective       VARCHAR(50) NOT NULL,
    funnel_stage    VARCHAR(30) NOT NULL,
    target_region   VARCHAR(50) NOT NULL,
    monthly_budget  DECIMAL(12,2) NOT NULL,
    start_date      DATE NOT NULL,
    end_date        DATE NOT NULL,
    FOREIGN KEY (channel_name) REFERENCES dim_channel(channel_name)
);

INSERT INTO dim_campaign
WITH dedup AS (
    SELECT
        TRIM(campaign_id)   AS campaign_id,
        TRIM(campaign_name) AS campaign_name,
        CASE LOWER(TRIM(channel))
            WHEN 'google search'   THEN 'Google Search'
            WHEN 'meta ads'        THEN 'Meta Ads'
            WHEN 'linkedin ads'    THEN 'LinkedIn Ads'
            WHEN 'youtube ads'     THEN 'YouTube Ads'
            WHEN 'email marketing' THEN 'Email Marketing'
            ELSE TRIM(channel)
        END AS channel_name,
        TRIM(objective)     AS objective,
        TRIM(funnel_stage)  AS funnel_stage,
        TRIM(target_region) AS target_region,
        CASE
            WHEN TRIM(COALESCE(monthly_budget, '')) = '' THEN NULL
            ELSE CAST(REPLACE(TRIM(monthly_budget), ',', '') AS DECIMAL(12,2))
        END AS monthly_budget_raw,
        STR_TO_DATE(TRIM(start_date), '%Y-%m-%d') AS start_date,
        STR_TO_DATE(TRIM(end_date), '%Y-%m-%d')   AS end_date,
        ROW_NUMBER() OVER (PARTITION BY TRIM(campaign_id) ORDER BY campaign_name) AS rn
    FROM raw_campaigns
),
channel_avg AS (
    SELECT channel_name, ROUND(AVG(monthly_budget_raw), 2) AS avg_budget
    FROM dedup
    WHERE rn = 1 AND monthly_budget_raw IS NOT NULL
    GROUP BY channel_name
)
SELECT
    d.campaign_id,
    d.campaign_name,
    d.channel_name,
    d.objective,
    d.funnel_stage,
    d.target_region,
    COALESCE(d.monthly_budget_raw, ca.avg_budget) AS monthly_budget,
    d.start_date,
    d.end_date
FROM dedup d
JOIN channel_avg ca ON d.channel_name = ca.channel_name
WHERE d.rn = 1;

-- =============================================================================
-- 4. FACT_AD_SPEND & DQ_QUARANTINE_AD_SPEND
--    Fixes: Exact duplicates, mixed dates, dirty currency strings,
--           inconsistent UTMs, missing campaign_id recovery via campaign_name,
--           quarantines bot spikes (clicks > impressions) & negative spend.
-- =============================================================================
CREATE TABLE dq_quarantine_ad_spend (
    record_id          VARCHAR(30),
    raw_date           VARCHAR(30),
    campaign_name      VARCHAR(150),
    impressions        INT,
    clicks             INT,
    raw_spend          VARCHAR(40),
    quarantine_reason  VARCHAR(100)
);

CREATE TABLE fact_ad_spend (
    record_id          VARCHAR(30) PRIMARY KEY,
    date_key           DATE NOT NULL,
    campaign_id        VARCHAR(30) NOT NULL,
    channel_name       VARCHAR(50) NOT NULL,
    region             VARCHAR(50) NOT NULL,
    device             VARCHAR(30) NOT NULL,
    impressions        INT NOT NULL,
    clicks             INT NOT NULL,
    spend              DECIMAL(12,2) NOT NULL,
    creative_id        VARCHAR(40) NOT NULL,
    creative_age_days  INT NOT NULL,
    creative_age_band  VARCHAR(20) NOT NULL,
    INDEX idx_spend_date (date_key),
    INDEX idx_spend_campaign (campaign_id),
    INDEX idx_spend_channel (channel_name)
);

-- Temporary cleaned view logic materialized via CTE
CREATE TEMPORARY TABLE tmp_staged_spend AS
WITH dedup_raw AS (
    SELECT
        TRIM(record_id) AS record_id,
        TRIM(date)      AS raw_date,
        TRIM(COALESCE(campaign_id, ''))   AS raw_campaign_id,
        TRIM(COALESCE(campaign_name, '')) AS campaign_name,
        LOWER(TRIM(COALESCE(utm_source, ''))) AS utm_norm,
        TRIM(region)    AS region,
        TRIM(device)    AS device,
        impressions,
        clicks,
        TRIM(COALESCE(spend, '0')) AS raw_spend,
        TRIM(creative_id) AS creative_id,
        creative_age_days,
        ROW_NUMBER() OVER (PARTITION BY TRIM(record_id) ORDER BY record_id) AS rn
    FROM raw_ad_spend_daily
),
parsed AS (
    SELECT
        r.record_id,
        r.raw_date,
        -- Parse 3 mixed date formats: YYYY-MM-DD, MM/DD/YYYY, DD-Mon-YYYY
        COALESCE(
            STR_TO_DATE(r.raw_date, '%Y-%m-%d'),
            STR_TO_DATE(r.raw_date, '%m/%d/%Y'),
            STR_TO_DATE(r.raw_date, '%d-%b-%Y')
        ) AS date_key,
        -- Recover missing/N/A campaign_id via dim_campaign lookup on campaign_name
        CASE
            WHEN r.raw_campaign_id IN ('', 'N/A', 'UNKNOWN') THEN c.campaign_id
            ELSE r.raw_campaign_id
        END AS campaign_id,
        r.campaign_name,
        -- Standardize 25+ messy UTM source variants into 5 canonical channels
        CASE
            WHEN r.utm_norm IN ('google', 'google_ads', 'adwords', 'google_search', 'goog') THEN 'Google Search'
            WHEN r.utm_norm IN ('meta_ads', 'fb', 'facebook', 'fb_paid', 'instagram_ads', 'meta') THEN 'Meta Ads'
            WHEN r.utm_norm IN ('linkedin', 'li_ads', 'linkedin_sponsored', 'li_b2b') THEN 'LinkedIn Ads'
            WHEN r.utm_norm IN ('youtube', 'yt_ads', 'youtube_video', 'yt', 'youtube_paid') THEN 'YouTube Ads'
            WHEN r.utm_norm IN ('email', 'newsletter', 'hubspot_email', 'email_nurture', 'em_blast') THEN 'Email Marketing'
            ELSE c.channel_name
        END AS channel_name,
        r.region,
        r.device,
        r.impressions,
        r.clicks,
        -- Strip $, USD, commas, spaces before casting to DECIMAL
        CAST(REGEXP_REPLACE(r.raw_spend, '[^0-9.-]', '') AS DECIMAL(12,2)) AS spend_clean,
        r.raw_spend,
        r.creative_id,
        r.creative_age_days
    FROM dedup_raw r
    LEFT JOIN dim_campaign c ON r.campaign_name = c.campaign_name
    WHERE r.rn = 1
)
SELECT * FROM parsed;

-- Quarantine anomalous bot/billing rows
INSERT INTO dq_quarantine_ad_spend
SELECT
    record_id,
    raw_date,
    campaign_name,
    impressions,
    clicks,
    raw_spend,
    CASE
        WHEN clicks > impressions THEN 'Bot Anomaly: Clicks > Impressions'
        WHEN spend_clean <= 0     THEN 'Billing Glitch: Negative or Zero Spend'
        WHEN date_key IS NULL     THEN 'Unparseable Date'
        WHEN campaign_id IS NULL  THEN 'Unmapped Campaign'
        ELSE 'Other Anomaly'
    END AS quarantine_reason
FROM tmp_staged_spend
WHERE clicks > impressions
   OR spend_clean <= 0
   OR date_key IS NULL
   OR campaign_id IS NULL;

-- Load verified clean spend rows into fact_ad_spend
INSERT INTO fact_ad_spend
SELECT
    record_id,
    date_key,
    campaign_id,
    channel_name,
    region,
    device,
    impressions,
    clicks,
    spend_clean AS spend,
    creative_id,
    creative_age_days,
    CASE
        WHEN creative_age_days <= 15 THEN '01-15 Days'
        WHEN creative_age_days <= 30 THEN '16-30 Days'
        WHEN creative_age_days <= 45 THEN '31-45 Days'
        WHEN creative_age_days <= 60 THEN '46-60 Days'
        ELSE '61+ Days (Fatigued)'
    END AS creative_age_band
FROM tmp_staged_spend
WHERE clicks <= impressions
  AND spend_clean > 0
  AND date_key IS NOT NULL
  AND campaign_id IS NOT NULL;

DROP TEMPORARY TABLE tmp_staged_spend;

-- =============================================================================
-- 5. FACT_CRM_LEADS
--    Fixes: Remove internal QA/junk test emails, deduplicate by normalized
--           email keeping highest funnel progression, clean dates & currency,
--           standardize channel with campaign fallback for (not set) UTMs.
-- =============================================================================
CREATE TABLE fact_crm_leads (
    lead_id           VARCHAR(30) PRIMARY KEY,
    email_clean       VARCHAR(150) NOT NULL,
    company_size      VARCHAR(30) NOT NULL,
    region            VARCHAR(50) NOT NULL,
    created_date      DATE NOT NULL,
    last_touch_channel VARCHAR(50) NOT NULL,
    campaign_id       VARCHAR(30) NOT NULL,
    lead_stage        VARCHAR(40) NOT NULL,
    is_mql            TINYINT NOT NULL,
    is_sql            TINYINT NOT NULL,
    is_won            TINYINT NOT NULL,
    deal_value        DECIMAL(12,2) NOT NULL,
    closed_date       DATE NULL,
    estimated_12m_ltv DECIMAL(12,2) NOT NULL,
    sales_cycle_days  INT NULL,
    INDEX idx_leads_created (created_date),
    INDEX idx_leads_channel (last_touch_channel),
    INDEX idx_leads_campaign (campaign_id)
);

INSERT INTO fact_crm_leads
WITH cleaned AS (
    SELECT
        TRIM(l.lead_id) AS lead_id,
        LOWER(TRIM(l.email)) AS email_clean,
        TRIM(l.company_size) AS company_size,
        TRIM(l.region) AS region,
        COALESCE(
            STR_TO_DATE(TRIM(l.created_date), '%Y-%m-%d'),
            STR_TO_DATE(TRIM(l.created_date), '%m/%d/%Y'),
            STR_TO_DATE(TRIM(l.created_date), '%d-%b-%Y')
        ) AS created_date,
        CASE LOWER(TRIM(COALESCE(l.utm_source_raw, '')))
            WHEN 'google'             THEN 'Google Search'
            WHEN 'google_ads'         THEN 'Google Search'
            WHEN 'adwords'            THEN 'Google Search'
            WHEN 'google_search'      THEN 'Google Search'
            WHEN 'goog'               THEN 'Google Search'
            WHEN 'meta_ads'           THEN 'Meta Ads'
            WHEN 'fb'                 THEN 'Meta Ads'
            WHEN 'facebook'           THEN 'Meta Ads'
            WHEN 'fb_paid'            THEN 'Meta Ads'
            WHEN 'instagram_ads'      THEN 'Meta Ads'
            WHEN 'meta'               THEN 'Meta Ads'
            WHEN 'linkedin'           THEN 'LinkedIn Ads'
            WHEN 'li_ads'             THEN 'LinkedIn Ads'
            WHEN 'linkedin_sponsored' THEN 'LinkedIn Ads'
            WHEN 'li_b2b'             THEN 'LinkedIn Ads'
            WHEN 'youtube'            THEN 'YouTube Ads'
            WHEN 'yt_ads'             THEN 'YouTube Ads'
            WHEN 'youtube_video'      THEN 'YouTube Ads'
            WHEN 'yt'                 THEN 'YouTube Ads'
            WHEN 'youtube_paid'       THEN 'YouTube Ads'
            WHEN 'email'              THEN 'Email Marketing'
            WHEN 'newsletter'         THEN 'Email Marketing'
            WHEN 'hubspot_email'      THEN 'Email Marketing'
            WHEN 'email_nurture'      THEN 'Email Marketing'
            WHEN 'em_blast'           THEN 'Email Marketing'
            ELSE c.channel_name
        END AS last_touch_channel,
        TRIM(l.utm_campaign_id) AS campaign_id,
        TRIM(l.lead_stage) AS lead_stage,
        l.is_mql,
        l.is_sql,
        l.is_won,
        CASE
            WHEN TRIM(COALESCE(l.deal_value, '')) IN ('', 'N/A', 'null') THEN 0.00
            ELSE CAST(REGEXP_REPLACE(TRIM(l.deal_value), '[^0-9.-]', '') AS DECIMAL(12,2))
        END AS deal_value,
        CASE
            WHEN TRIM(COALESCE(l.closed_date, '')) = '' THEN NULL
            ELSE COALESCE(
                STR_TO_DATE(TRIM(l.closed_date), '%Y-%m-%d'),
                STR_TO_DATE(TRIM(l.closed_date), '%m/%d/%Y'),
                STR_TO_DATE(TRIM(l.closed_date), '%d-%b-%Y')
            )
        END AS closed_date,
        CASE
            WHEN TRIM(COALESCE(l.estimated_12m_ltv, '')) IN ('', 'N/A', 'null') THEN 0.00
            ELSE CAST(REGEXP_REPLACE(TRIM(l.estimated_12m_ltv), '[^0-9.-]', '') AS DECIMAL(12,2))
        END AS estimated_12m_ltv
    FROM raw_crm_leads l
    LEFT JOIN dim_campaign c ON TRIM(l.utm_campaign_id) = c.campaign_id
    WHERE LOWER(TRIM(l.email)) NOT LIKE '%@novapulse-test.com'
      AND LOWER(TRIM(l.email)) NOT LIKE '%@example.com'
      AND LOWER(TRIM(l.email)) NOT LIKE '%@fake.io'
),
ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY email_clean
            ORDER BY is_won DESC, is_sql DESC, is_mql DESC, deal_value DESC, created_date ASC, lead_id ASC
        ) AS rn
    FROM cleaned
)
SELECT
    lead_id,
    email_clean,
    company_size,
    region,
    created_date,
    last_touch_channel,
    campaign_id,
    lead_stage,
    is_mql,
    is_sql,
    is_won,
    deal_value,
    closed_date,
    estimated_12m_ltv,
    CASE WHEN closed_date IS NOT NULL THEN DATEDIFF(closed_date, created_date) ELSE NULL END AS sales_cycle_days
FROM ranked
WHERE rn = 1;

-- =============================================================================
-- 6. FACT_TOUCHPOINTS (Deduplicated & Linked to Verified Clean Leads)
-- =============================================================================
CREATE TABLE fact_touchpoints (
    touchpoint_id    VARCHAR(30) PRIMARY KEY,
    lead_id          VARCHAR(30) NOT NULL,
    touch_timestamp  DATETIME NOT NULL,
    channel_name     VARCHAR(50) NOT NULL,
    campaign_id      VARCHAR(30) NOT NULL,
    touch_position   INT NOT NULL,
    total_touches    INT NOT NULL,
    interaction_type VARCHAR(60) NOT NULL,
    INDEX idx_tp_lead (lead_id),
    INDEX idx_tp_channel (channel_name),
    INDEX idx_tp_campaign (campaign_id)
);

INSERT INTO fact_touchpoints
WITH dedup_tp AS (
    SELECT
        TRIM(t.touchpoint_id) AS touchpoint_id,
        TRIM(t.lead_id)       AS lead_id,
        STR_TO_DATE(TRIM(t.touch_timestamp), '%Y-%m-%d %H:%i:%s') AS touch_timestamp,
        CASE LOWER(TRIM(COALESCE(t.channel_raw, '')))
            WHEN 'google'             THEN 'Google Search'
            WHEN 'google_ads'         THEN 'Google Search'
            WHEN 'adwords'            THEN 'Google Search'
            WHEN 'google_search'      THEN 'Google Search'
            WHEN 'goog'               THEN 'Google Search'
            WHEN 'meta_ads'           THEN 'Meta Ads'
            WHEN 'fb'                 THEN 'Meta Ads'
            WHEN 'facebook'           THEN 'Meta Ads'
            WHEN 'fb_paid'            THEN 'Meta Ads'
            WHEN 'instagram_ads'      THEN 'Meta Ads'
            WHEN 'meta'               THEN 'Meta Ads'
            WHEN 'linkedin'           THEN 'LinkedIn Ads'
            WHEN 'li_ads'             THEN 'LinkedIn Ads'
            WHEN 'linkedin_sponsored' THEN 'LinkedIn Ads'
            WHEN 'li_b2b'             THEN 'LinkedIn Ads'
            WHEN 'youtube'            THEN 'YouTube Ads'
            WHEN 'yt_ads'             THEN 'YouTube Ads'
            WHEN 'youtube_video'      THEN 'YouTube Ads'
            WHEN 'yt'                 THEN 'YouTube Ads'
            WHEN 'youtube_paid'       THEN 'YouTube Ads'
            WHEN 'email'              THEN 'Email Marketing'
            WHEN 'newsletter'         THEN 'Email Marketing'
            WHEN 'hubspot_email'      THEN 'Email Marketing'
            WHEN 'email_nurture'      THEN 'Email Marketing'
            WHEN 'em_blast'           THEN 'Email Marketing'
            ELSE c.channel_name
        END AS channel_name,
        TRIM(t.campaign_id)      AS campaign_id,
        t.touch_position,
        TRIM(t.interaction_type) AS interaction_type,
        ROW_NUMBER() OVER (PARTITION BY TRIM(t.touchpoint_id) ORDER BY t.touch_timestamp) AS rn
    FROM raw_touchpoints t
    INNER JOIN fact_crm_leads l ON TRIM(t.lead_id) = l.lead_id
    LEFT JOIN dim_campaign c ON TRIM(t.campaign_id) = c.campaign_id
)
SELECT
    touchpoint_id,
    lead_id,
    touch_timestamp,
    channel_name,
    campaign_id,
    touch_position,
    COUNT(*) OVER (PARTITION BY lead_id) AS total_touches,
    interaction_type
FROM dedup_tp
WHERE rn = 1;

-- =============================================================================
-- 7. FACT_ATTRIBUTION (4 Multi-Touch Models in Pure MySQL Window Functions!)
--    Models: Last-Touch, First-Touch, Linear, Time-Decay (half-life = 2 steps)
-- =============================================================================
CREATE TABLE fact_attribution (
    touchpoint_id       VARCHAR(30) PRIMARY KEY,
    lead_id             VARCHAR(30) NOT NULL,
    created_date        DATE NOT NULL,
    channel_name        VARCHAR(50) NOT NULL,
    campaign_id         VARCHAR(30) NOT NULL,
    touch_position      INT NOT NULL,
    total_touches       INT NOT NULL,
    is_won              TINYINT NOT NULL,
    wt_last_touch       DECIMAL(10,6) NOT NULL,
    wt_first_touch      DECIMAL(10,6) NOT NULL,
    wt_linear           DECIMAL(10,6) NOT NULL,
    wt_time_decay       DECIMAL(10,6) NOT NULL,
    rev_last_touch      DECIMAL(12,2) NOT NULL,
    rev_first_touch     DECIMAL(12,2) NOT NULL,
    rev_linear          DECIMAL(12,2) NOT NULL,
    rev_time_decay      DECIMAL(12,2) NOT NULL,
    ltv_time_decay      DECIMAL(12,2) NOT NULL,
    INDEX idx_attr_channel (channel_name),
    INDEX idx_attr_campaign (campaign_id),
    INDEX idx_attr_date (created_date)
);

INSERT INTO fact_attribution
WITH raw_weights AS (
    SELECT
        t.touchpoint_id,
        t.lead_id,
        l.created_date,
        t.channel_name,
        t.campaign_id,
        t.touch_position,
        t.total_touches,
        l.is_won,
        l.deal_value,
        l.estimated_12m_ltv,
        CASE WHEN t.touch_position = t.total_touches THEN 1.0 ELSE 0.0 END AS wt_last_touch,
        CASE WHEN t.touch_position = 1               THEN 1.0 ELSE 0.0 END AS wt_first_touch,
        1.0 / t.total_touches AS wt_linear,
        POWER(2.0, -((t.total_touches - t.touch_position) / 2.0)) AS raw_decay
    FROM fact_touchpoints t
    INNER JOIN fact_crm_leads l ON t.lead_id = l.lead_id
),
normalized AS (
    SELECT
        *,
        raw_decay / SUM(raw_decay) OVER (PARTITION BY lead_id) AS wt_time_decay
    FROM raw_weights
)
SELECT
    touchpoint_id,
    lead_id,
    created_date,
    channel_name,
    campaign_id,
    touch_position,
    total_touches,
    is_won,
    ROUND(wt_last_touch, 6),
    ROUND(wt_first_touch, 6),
    ROUND(wt_linear, 6),
    ROUND(wt_time_decay, 6),
    ROUND(deal_value * wt_last_touch, 2)        AS rev_last_touch,
    ROUND(deal_value * wt_first_touch, 2)       AS rev_first_touch,
    ROUND(deal_value * wt_linear, 2)            AS rev_linear,
    ROUND(deal_value * wt_time_decay, 2)        AS rev_time_decay,
    ROUND(estimated_12m_ltv * wt_time_decay, 2) AS ltv_time_decay
FROM normalized;

-- =============================================================================
-- 8. DATA QUALITY AUDIT SUMMARY TABLE
-- =============================================================================
CREATE TABLE dq_audit_summary AS
SELECT 'dim_campaign'     AS clean_table, (SELECT COUNT(*) FROM raw_campaigns)      AS raw_rows, COUNT(*) AS clean_rows, (SELECT COUNT(*) FROM raw_campaigns)      - COUNT(*) AS rows_removed_or_quarantined FROM dim_campaign
UNION ALL
SELECT 'fact_ad_spend'    AS clean_table, (SELECT COUNT(*) FROM raw_ad_spend_daily) AS raw_rows, COUNT(*) AS clean_rows, (SELECT COUNT(*) FROM raw_ad_spend_daily) - COUNT(*) AS rows_removed_or_quarantined FROM fact_ad_spend
UNION ALL
SELECT 'fact_crm_leads'   AS clean_table, (SELECT COUNT(*) FROM raw_crm_leads)      AS raw_rows, COUNT(*) AS clean_rows, (SELECT COUNT(*) FROM raw_crm_leads)      - COUNT(*) AS rows_removed_or_quarantined FROM fact_crm_leads
UNION ALL
SELECT 'fact_touchpoints' AS clean_table, (SELECT COUNT(*) FROM raw_touchpoints)    AS raw_rows, COUNT(*) AS clean_rows, (SELECT COUNT(*) FROM raw_touchpoints)    - COUNT(*) AS rows_removed_or_quarantined FROM fact_touchpoints;

SELECT * FROM dq_audit_summary;
