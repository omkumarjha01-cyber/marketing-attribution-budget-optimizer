-- =============================================================================
-- 01_create_schema_and_load.sql
-- MySQL 8.0+ | Raw Landing Schema & Data Ingestion Script
-- Project: Multi-Channel Marketing Attribution & Budget Optimization
-- =============================================================================

CREATE DATABASE IF NOT EXISTS marketing_analytics
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE marketing_analytics;

-- Drop raw tables if re-running pipeline
DROP TABLE IF EXISTS raw_touchpoints;
DROP TABLE IF EXISTS raw_crm_leads;
DROP TABLE IF EXISTS raw_ad_spend_daily;
DROP TABLE IF EXISTS raw_campaigns;

-- -----------------------------------------------------------------------------
-- Raw Landing Tables (ELT Best Practice: ingest raw strings first so messy
-- formats, dirty currencies, and mixed dates never fail the load job)
-- -----------------------------------------------------------------------------
CREATE TABLE raw_campaigns (
    campaign_id      VARCHAR(30),
    campaign_name    VARCHAR(150),
    channel          VARCHAR(60),
    objective        VARCHAR(50),
    funnel_stage     VARCHAR(30),
    target_region    VARCHAR(50),
    monthly_budget   VARCHAR(40),
    start_date       VARCHAR(30),
    end_date         VARCHAR(30)
);

CREATE TABLE raw_ad_spend_daily (
    record_id          VARCHAR(30),
    date               VARCHAR(30),
    campaign_id        VARCHAR(30),
    campaign_name      VARCHAR(150),
    utm_source         VARCHAR(80),
    utm_medium         VARCHAR(50),
    region             VARCHAR(50),
    device             VARCHAR(30),
    impressions        INT,
    clicks             INT,
    spend              VARCHAR(40),
    creative_id        VARCHAR(40),
    creative_age_days  INT
);

CREATE TABLE raw_crm_leads (
    lead_id            VARCHAR(30),
    email              VARCHAR(150),
    company_size       VARCHAR(30),
    region             VARCHAR(50),
    created_date       VARCHAR(30),
    utm_source_raw     VARCHAR(80),
    utm_campaign_id    VARCHAR(30),
    lead_stage         VARCHAR(40),
    is_mql             TINYINT,
    is_sql             TINYINT,
    is_won             TINYINT,
    deal_value         VARCHAR(40),
    closed_date        VARCHAR(30),
    estimated_12m_ltv  VARCHAR(40)
);

CREATE TABLE raw_touchpoints (
    touchpoint_id     VARCHAR(30),
    lead_id           VARCHAR(30),
    touch_timestamp   VARCHAR(40),
    channel_raw       VARCHAR(80),
    campaign_id       VARCHAR(30),
    touch_position    INT,
    interaction_type  VARCHAR(60)
);

-- =============================================================================
-- LOAD DATA INSTRUCTIONS (MySQL Workbench / CLI)
-- =============================================================================
-- Option A (MySQL CLI - enable local_infile first):
--   SET GLOBAL local_infile = 1;
--   Replace '/PATH/TO/PROJECT' with your local project path using forward slashes.
--
-- Option B (MySQL Workbench GUI):
--   Right-click each raw_* table -> "Table Data Import Wizard" -> select CSV in data/raw/
-- =============================================================================

/*
LOAD DATA LOCAL INFILE '/PATH/TO/PROJECT/data/raw/raw_campaigns.csv'
INTO TABLE raw_campaigns
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE '/PATH/TO/PROJECT/data/raw/raw_ad_spend_daily.csv'
INTO TABLE raw_ad_spend_daily
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE '/PATH/TO/PROJECT/data/raw/raw_crm_leads.csv'
INTO TABLE raw_crm_leads
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA LOCAL INFILE '/PATH/TO/PROJECT/data/raw/raw_touchpoints.csv'
INTO TABLE raw_touchpoints
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;
*/

-- Verify raw row counts after load:
SELECT 'raw_campaigns'      AS table_name, COUNT(*) AS raw_rows FROM raw_campaigns
UNION ALL
SELECT 'raw_ad_spend_daily' AS table_name, COUNT(*) AS raw_rows FROM raw_ad_spend_daily
UNION ALL
SELECT 'raw_crm_leads'      AS table_name, COUNT(*) AS raw_rows FROM raw_crm_leads
UNION ALL
SELECT 'raw_touchpoints'    AS table_name, COUNT(*) AS raw_rows FROM raw_touchpoints;
