"""
Generate realistic, messy multi-channel marketing & CRM datasets (~37,000+ rows)
for the Multi-Channel Marketing Attribution & Budget Optimization portfolio project.

Company Scenario: NovaPulse Digital (B2B/Growth SaaS & Marketing Solutions)
Time Period: Jan 1, 2025 - Dec 31, 2025 (Full Year)
Outputs (in data/raw/):
  - raw_campaigns.csv      (~50 rows, with 2 duplicates + whitespace/casing noise)
  - raw_ad_spend_daily.csv (~13,500+ rows, with broken UTMs, mixed dates, currency strings,
                            duplicates, bot anomalies, missing campaign IDs, creative fatigue)
  - raw_crm_leads.csv      (~6,300+ rows, with duplicate emails, test leads, mixed dates/currency)
  - raw_touchpoints.csv    (~18,000+ rows, multi-touch customer journeys with messy channel tags)
"""

from pathlib import Path
import random
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

SEED = 42
random.seed(SEED)
np.random.seed(SEED)

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. Campaign Catalog (48 unique campaigns across 5 channels)
# ---------------------------------------------------------------------------
CHANNELS = {
    "Google Search": {
        "utm_variants": ["google", "Google_Ads", "adwords", "google_search", "GOOG ", " Google"],
        "medium": "cpc",
        "base_cpc": 4.20,
        "base_ctr": 0.052,
        "daily_spend_range": (65, 190),
        "deal_size_mean": 4200,
        "deal_size_sd": 1200,
        "ltv_mult": 1.65,
    },
    "Meta Ads": {
        "utm_variants": ["meta_ads", "fb", "Facebook", "FB_Paid", "instagram_ads", " meta "],
        "medium": "paid_social",
        "base_cpc": 1.45,
        "base_ctr": 0.018,
        "daily_spend_range": (55, 165),
        "deal_size_mean": 3100,
        "deal_size_sd": 900,
        "ltv_mult": 1.55,
    },
    "LinkedIn Ads": {
        "utm_variants": ["linkedin", "LI_Ads", "LinkedIn_Sponsored", "li_b2b", " Linkedin "],
        "medium": "paid_social",
        "base_cpc": 8.90,
        "base_ctr": 0.0085,
        "daily_spend_range": (70, 185),
        "deal_size_mean": 7800,
        "deal_size_sd": 2100,
        "ltv_mult": 2.05,
    },
    "YouTube Ads": {
        "utm_variants": ["youtube", "yt_ads", "YouTube_Video", "YT", "youtube_paid "],
        "medium": "video",
        "base_cpc": 1.15,
        "base_ctr": 0.011,
        "daily_spend_range": (45, 135),
        "deal_size_mean": 3400,
        "deal_size_sd": 950,
        "ltv_mult": 1.60,
    },
    "Email Marketing": {
        "utm_variants": ["email", "Newsletter", "hubspot_email", "Email_Nurture", "em_blast "],
        "medium": "email",
        "base_cpc": 0.35,
        "base_ctr": 0.042,
        "daily_spend_range": (12, 38),
        "deal_size_mean": 4600,
        "deal_size_sd": 1300,
        "ltv_mult": 1.85,
    },
}

REGIONS = ["North America", "Europe", "APAC", "LATAM"]
REGION_WEIGHTS = [0.46, 0.27, 0.19, 0.08]
DEVICES = ["Desktop", "Mobile", "Tablet"]


def build_campaigns():
    campaign_specs = [
        # (channel, name_stem, objective, funnel_stage, quality_tier)
        # quality_tier: 'star' (high ROAS), 'solid' (healthy), 'wasted' (low ROAS / burn)
        ("Google Search", "Brand_Exact_Core", "Conversion", "Bottom", "star"),
        ("Google Search", "HighIntent_Analytics_SaaS", "Conversion", "Bottom", "star"),
        ("Google Search", "Competitor_Comparison", "Conversion", "Bottom", "solid"),
        ("Google Search", "Enterprise_BI_Solutions", "Lead Gen", "Bottom", "star"),
        ("Google Search", "NonBrand_Broad_Generic", "Traffic", "Top", "wasted"),
        ("Google Search", "Retargeting_RLSA_Demo", "Conversion", "Bottom", "star"),
        ("Google Search", "SMB_Pricing_Keywords", "Conversion", "Bottom", "solid"),
        ("Google Search", "Legacy_Broad_Match_Exp", "Traffic", "Top", "wasted"),
        ("Google Search", "APAC_Search_Expansion", "Lead Gen", "Middle", "solid"),
        ("Google Search", "Q4_Promo_Search_Exact", "Conversion", "Bottom", "star"),

        ("Meta Ads", "Lookalike_1Pct_Buyers", "Lead Gen", "Middle", "star"),
        ("Meta Ads", "Retargeting_Cart_Demo", "Conversion", "Bottom", "star"),
        ("Meta Ads", "UGC_Testimonial_Video", "Awareness", "Top", "solid"),
        ("Meta Ads", "Carousel_Feature_Launch", "Lead Gen", "Middle", "solid"),
        ("Meta Ads", "Broad_Interest_Cold_01", "Awareness", "Top", "wasted"),
        ("Meta Ads", "Broad_Interest_Cold_02", "Traffic", "Top", "wasted"),
        ("Meta Ads", "Webinar_Signup_Promo", "Lead Gen", "Middle", "solid"),
        ("Meta Ads", "LeadForm_Ebook_Download", "Lead Gen", "Top", "solid"),
        ("Meta Ads", "EU_Growth_Prospecting", "Lead Gen", "Top", "solid"),
        ("Meta Ads", "Dynamic_Product_Retarget", "Conversion", "Bottom", "star"),

        ("LinkedIn Ads", "VP_Marketing_ABM_Tier1", "Lead Gen", "Middle", "star"),
        ("LinkedIn Ads", "CFO_ROI_Whitepaper", "Lead Gen", "Top", "solid"),
        ("LinkedIn Ads", "Enterprise_CaseStudy_InMail", "Conversion", "Bottom", "star"),
        ("LinkedIn Ads", "Data_Leaders_Webinar", "Lead Gen", "Middle", "star"),
        ("LinkedIn Ads", "Broad_JobTitle_Awareness", "Awareness", "Top", "wasted"),
        ("LinkedIn Ads", "Retargeting_Website_B2B", "Conversion", "Bottom", "star"),
        ("LinkedIn Ads", "EMEA_Enterprise_ABM", "Lead Gen", "Middle", "solid"),
        ("LinkedIn Ads", "MidMarket_Demo_Carousel", "Lead Gen", "Middle", "solid"),
        ("LinkedIn Ads", "Event_Booth_Followup", "Conversion", "Bottom", "solid"),

        ("YouTube Ads", "Product_Explainer_60s", "Awareness", "Top", "solid"),
        ("YouTube Ads", "Customer_Story_Documentary", "Awareness", "Top", "solid"),
        ("YouTube Ads", "Competitor_Switch_Bumper", "Consideration", "Middle", "solid"),
        ("YouTube Ads", "Unskippable_Brand_Blast", "Awareness", "Top", "wasted"),
        ("YouTube Ads", "Podcast_Sponsor_PreRoll", "Awareness", "Top", "solid"),
        ("YouTube Ads", "Broad_Affinity_Video_Test", "Awareness", "Top", "wasted"),
        ("YouTube Ads", "Retargeting_Demo_Walkthrough", "Conversion", "Bottom", "star"),
        ("YouTube Ads", "Q4_Product_Keynote_Clips", "Consideration", "Middle", "solid"),

        ("Email Marketing", "Trial_Onboarding_Drip", "Conversion", "Bottom", "star"),
        ("Email Marketing", "MQL_Nurture_Sequence", "Lead Gen", "Middle", "star"),
        ("Email Marketing", "Monthly_Insights_Newsletter", "Retention", "Middle", "solid"),
        ("Email Marketing", "Abandoned_Demo_Recovery", "Conversion", "Bottom", "star"),
        ("Email Marketing", "Quarterly_ROI_Benchmark", "Lead Gen", "Middle", "solid"),
        ("Email Marketing", "WinBack_ClosedLost_90d", "Conversion", "Bottom", "star"),
        ("Email Marketing", "Webinar_Reminder_Series", "Conversion", "Bottom", "solid"),
        ("Email Marketing", "Annual_Upgrade_Offer", "Conversion", "Bottom", "star"),
    ]

    rows = []
    start_base = datetime(2025, 1, 1)
    for idx, (ch, stem, obj, stage, tier) in enumerate(campaign_specs, start=1):
        cid = f"CMP-{idx:03d}"
        region = random.choices(REGIONS, weights=REGION_WEIGHTS, k=1)[0]
        low, high = CHANNELS[ch]["daily_spend_range"]
        # Wasted campaigns intentionally have higher spend to create a realistic optimization story
        if tier == "wasted":
            daily_budget = round(random.uniform(high * 0.85, high * 1.25), 2)
        elif tier == "star":
            daily_budget = round(random.uniform(low * 1.0, high * 0.95), 2)
        else:
            daily_budget = round(random.uniform(low, high), 2)

        monthly_budget = round(daily_budget * 30.4, 2)
        # Some campaigns launch later or run in Q4
        if "Q4_" in stem:
            launch_offset = random.randint(255, 275)
            active_days = 365 - launch_offset
        else:
            launch_offset = random.choice([0, 0, 0, 15, 30, 45, 60])
            active_days = random.randint(240, 365 - launch_offset)

        start_dt = start_base + timedelta(days=launch_offset)
        end_dt = min(datetime(2025, 12, 31), start_dt + timedelta(days=active_days))

        rows.append({
            "campaign_id": cid,
            "campaign_name": f"{ch.split()[0]}_{stem}_2025",
            "channel_clean": ch,
            "objective": obj,
            "funnel_stage": stage,
            "target_region": region,
            "monthly_budget": monthly_budget,
            "daily_target_spend": daily_budget,
            "start_date": start_dt.strftime("%Y-%m-%d"),
            "end_date": end_dt.strftime("%Y-%m-%d"),
            "quality_tier": tier,
        })

    return pd.DataFrame(rows)


def dirty_date(dt: datetime) -> str:
    r = random.random()
    if r < 0.86:
        return dt.strftime("%Y-%m-%d")
    elif r < 0.94:
        return dt.strftime("%m/%d/%Y")
    else:
        return dt.strftime("%d-%b-%Y")


def dirty_currency(val: float) -> str:
    r = random.random()
    if r < 0.88:
        return f"{val:.2f}"
    elif r < 0.94:
        return f"${val:,.2f}"
    elif r < 0.98:
        return f"USD {val:.2f}"
    else:
        return f"  {val:.2f} "


def dirty_utm(channel: str) -> str:
    variants = CHANNELS[channel]["utm_variants"]
    # 78% standard-ish first variant, 22% messy aliases
    if random.random() < 0.72:
        return variants[0]
    return random.choice(variants[1:])


# ---------------------------------------------------------------------------
# 2. Generate Daily Ad Spend (~13,500+ raw rows)
# ---------------------------------------------------------------------------
def generate_ad_spend(campaigns_df: pd.DataFrame):
    records = []
    rec_num = 1

    # Seasonality multiplier by month (Q1 ramp, summer dip, Q4 surge)
    month_mult = {
        1: 0.90, 2: 0.92, 3: 1.00, 4: 0.98, 5: 1.02, 6: 0.96,
        7: 0.91, 8: 0.93, 9: 1.05, 10: 1.12, 11: 1.24, 12: 1.18
    }

    for _, c in campaigns_df.iterrows():
        ch = c["channel_clean"]
        cfg = CHANNELS[ch]
        start_dt = datetime.strptime(c["start_date"], "%Y-%m-%d")
        end_dt = datetime.strptime(c["end_date"], "%Y-%m-%d")
        tier = c["quality_tier"]

        # Assign creatives rotated periodically (some campaigns neglect rotation -> creative fatigue!)
        creative_idx = 1
        creative_age = 0
        rotation_cycle = 95 if (tier == "wasted" or ch in ["Meta Ads", "YouTube Ads"] and random.random() < 0.55) else 38

        cur = start_dt
        while cur <= end_dt:
            # Skip occasional paused days (~4%)
            if random.random() < 0.04:
                cur += timedelta(days=1)
                continue

            m_mult = month_mult[cur.month]
            dow_mult = 0.78 if cur.weekday() >= 5 and ch in ["LinkedIn Ads", "Google Search"] else (
                1.08 if cur.weekday() >= 5 and ch in ["Meta Ads", "YouTube Ads"] else 1.04
            )

            # Creative fatigue effect after day 45
            creative_age += 1
            if creative_age > rotation_cycle:
                creative_idx += 1
                creative_age = 1

            fatigue_ctr_mult = 1.0 if creative_age <= 45 else max(0.55, 1.0 - (creative_age - 45) * 0.009)
            fatigue_cpc_mult = 1.0 if creative_age <= 45 else min(1.45, 1.0 + (creative_age - 45) * 0.008)

            tier_cpc_mult = 0.88 if tier == "star" else (1.28 if tier == "wasted" else 1.0)
            tier_ctr_mult = 1.18 if tier == "star" else (0.72 if tier == "wasted" else 1.0)

            base_spend = c["daily_target_spend"] * m_mult * dow_mult * np.random.normal(1.0, 0.14)
            spend = max(5.0, round(base_spend, 2))

            cpc = max(0.15, cfg["base_cpc"] * fatigue_cpc_mult * tier_cpc_mult * np.random.normal(1.0, 0.12))
            clicks = max(1, int(round(spend / cpc)))

            ctr = max(0.002, cfg["base_ctr"] * fatigue_ctr_mult * tier_ctr_mult * np.random.normal(1.0, 0.12))
            impressions = max(clicks + 10, int(round(clicks / ctr)))

            device = random.choices(
                DEVICES,
                weights=[0.64, 0.31, 0.05] if ch in ["LinkedIn Ads", "Email Marketing"] else [0.38, 0.56, 0.06],
                k=1
            )[0]

            cid_out = c["campaign_id"]
            if random.random() < 0.015:
                cid_out = random.choice(["", "N/A", "UNKNOWN"])

            records.append({
                "record_id": f"ADS-{rec_num:06d}",
                "date": dirty_date(cur),
                "campaign_id": cid_out,
                "campaign_name": c["campaign_name"],
                "utm_source": dirty_utm(ch),
                "utm_medium": cfg["medium"],
                "region": c["target_region"],
                "device": device,
                "impressions": impressions,
                "clicks": clicks,
                "spend": dirty_currency(spend),
                "creative_id": f"{c['campaign_id']}-CR{creative_idx:02d}",
                "creative_age_days": creative_age,
                # helper fields stripped before raw save
                "_clean_date": cur.strftime("%Y-%m-%d"),
                "_clean_channel": ch,
                "_clean_spend": spend,
                "_clean_cid": c["campaign_id"],
                "_tier": tier,
            })
            rec_num += 1
            cur += timedelta(days=1)

    df = pd.DataFrame(records)

    # Inject bot / billing anomalies (~0.6% rows)
    anomaly_idx = np.random.choice(df.index, size=int(len(df) * 0.006), replace=False)
    for i, idx in enumerate(anomaly_idx):
        if i % 2 == 0:
            # Bot spike: clicks > impressions (impossible CTR)
            df.at[idx, "clicks"] = int(df.at[idx, "impressions"] * random.uniform(1.15, 2.4))
        else:
            # Negative spend billing credit/glitch
            neg_val = -abs(round(float(df.at[idx, "_clean_spend"]) * random.uniform(0.5, 1.2), 2))
            df.at[idx, "spend"] = f"{neg_val:.2f}"

    # Inject exact duplicate rows (~2.4% of rows)
    dup_sample = df.sample(frac=0.024, random_state=SEED).copy()
    df_with_dups = pd.concat([df, dup_sample], ignore_index=True)
    df_with_dups = df_with_dups.sample(frac=1.0, random_state=SEED).reset_index(drop=True)

    return df, df_with_dups


# ---------------------------------------------------------------------------
# 3. Generate CRM Leads & Multi-Touch Customer Journeys
# ---------------------------------------------------------------------------
def generate_crm_and_touchpoints(clean_spend_ref: pd.DataFrame, campaigns_df: pd.DataFrame):
    """
    Generate realistic CRM leads anchored to actual campaign spend & quality tiers,
    plus multi-touch customer journeys showing how upper-funnel channels (Meta, YouTube)
    assist conversions closed by Google Search & Email.
    """
    camp_lookup = campaigns_df.set_index("campaign_id").to_dict("index")

    # Group clean spend by campaign & month to generate proportional realistic leads
    clean_spend_ref["month"] = clean_spend_ref["_clean_date"].str.slice(0, 7)
    agg = (
        clean_spend_ref.groupby(["_clean_cid", "_clean_channel", "_tier", "month"], as_index=False)
        .agg(total_spend=("_clean_spend", "sum"), total_clicks=("clicks", "sum"))
    )

    # Conversion efficiency (leads per $1000 spend & win rates) by channel & tier
    leads_per_1k = {
        "Google Search": {"star": 8.6, "solid": 6.0, "wasted": 1.6},
        "Meta Ads":      {"star": 10.5, "solid": 7.5, "wasted": 2.2},
        "LinkedIn Ads":  {"star": 3.4, "solid": 2.4, "wasted": 0.7},
        "YouTube Ads":   {"star": 5.2, "solid": 3.8, "wasted": 1.1},
        "Email Marketing": {"star": 22.0, "solid": 15.0, "wasted": 4.0},
    }

    win_rates = {
        "Google Search": {"star": 0.19, "solid": 0.13, "wasted": 0.03},
        "Meta Ads":      {"star": 0.12, "solid": 0.085, "wasted": 0.025},
        "LinkedIn Ads":  {"star": 0.21, "solid": 0.145, "wasted": 0.035},
        "YouTube Ads":   {"star": 0.09, "solid": 0.06, "wasted": 0.02},
        "Email Marketing": {"star": 0.24, "solid": 0.17, "wasted": 0.05},
    }

    # Build channel-level campaign pools (star/solid campaigns drive most real multi-touch assists)
    ch_campaigns = (
        campaigns_df[campaigns_df["quality_tier"] != "wasted"]
        .groupby("channel_clean")["campaign_id"]
        .apply(list)
        .to_dict()
    )

    first_names = ["Aarav", "Priya", "Liam", "Emma", "Noah", "Olivia", "Rohan", "Ananya", "Lucas", "Sophia",
                   "Ethan", "Maya", "Daniel", "Chloe", "Vikram", "Neha", "James", "Hannah", "Arjun", "Elena"]
    last_names = ["Sharma", "Patel", "Smith", "Johnson", "Williams", "Brown", "Miller", "Gupta", "Mehta", "Davis",
                  "Wilson", "Taylor", "Anderson", "Thomas", "Moore", "Verma", "Kapoor", "Martin", "Lee", "Walker"]
    domains = ["acmecloud.io", "techscale.com", "finbridge.co", "healthsync.org", "retailpulse.com",
               "datavault.io", "brightops.net", "nexagen.ai", "cloudspire.com", "stratosb2b.com",
               "quantified.io", "veridian.co", "meridianhq.com", "elevatecorp.com", "orbitlabs.io"]
    company_sizes = ["1-50", "51-200", "201-1000", "1000+"]

    leads = []
    touchpoints = []
    lead_counter = 1
    tp_counter = 1

    for _, row in agg.iterrows():
        cid = row["_clean_cid"]
        ch = row["_clean_channel"]
        tier = row["_tier"]
        ym = row["month"]
        spend = row["total_spend"]

        expected_leads = (spend / 1000.0) * leads_per_1k[ch][tier]
        n_leads = np.random.poisson(max(0.5, expected_leads))

        y, m = map(int, ym.split("-"))
        month_start = datetime(y, m, 1)
        next_month = datetime(y + 1, 1, 1) if m == 12 else datetime(y, m + 1, 1)
        days_in_m = (next_month - month_start).days

        for _ in range(n_leads):
            lead_id = f"LD-{lead_counter:06d}"
            lead_counter += 1

            created_dt = month_start + timedelta(days=random.randint(0, days_in_m - 1))
            fn = random.choice(first_names)
            ln = random.choice(last_names)
            dom = random.choice(domains)
            email = f"{fn.lower()}.{ln.lower()}{random.randint(1, 999)}@{dom}"

            # Company size skews larger for LinkedIn
            if ch == "LinkedIn Ads":
                csize = random.choices(company_sizes, weights=[0.08, 0.27, 0.38, 0.27], k=1)[0]
            else:
                csize = random.choices(company_sizes, weights=[0.36, 0.34, 0.21, 0.09], k=1)[0]

            # Funnel progression: Lead -> MQL -> SQL -> Won / Lost
            base_win = win_rates[ch][tier]
            mql_prob = min(0.85, base_win * 3.8 + 0.14)
            sql_prob = min(0.75, base_win * 2.1 + 0.12)

            is_mql = 1 if random.random() < mql_prob else 0
            is_sql = 1 if (is_mql and random.random() < sql_prob) else 0
            # Conditional win prob given SQL so overall win rate approximates base_win
            cond_win = min(0.72, base_win / max(0.05, mql_prob * sql_prob))
            is_won = 1 if (is_sql and random.random() < cond_win) else 0

            if is_won:
                stage = "Closed Won"
            elif is_sql:
                stage = random.choice(["SQL", "Closed Lost"])
            elif is_mql:
                stage = "MQL"
            else:
                stage = "Lead"

            cfg = CHANNELS[ch]
            size_mult = {"1-50": 0.72, "51-200": 1.0, "201-1000": 1.42, "1000+": 2.15}[csize]
            if is_won:
                deal_val = round(max(650.0, np.random.normal(cfg["deal_size_mean"] * size_mult, cfg["deal_size_sd"] * 0.45)), 2)
                ltv_12m = round(deal_val * cfg["ltv_mult"] * np.random.uniform(0.92, 1.15), 2)
                closed_dt = min(datetime(2025, 12, 31), created_dt + timedelta(days=random.randint(7, 45)))
                closed_dt_str = dirty_date(closed_dt)
            else:
                deal_val = 0.0
                ltv_12m = 0.0
                closed_dt_str = ""

            # Build realistic Multi-Touch Journey (1 to 5 touches) leading up to `created_dt`
            # Crucial realistic pattern:
            # - Many Google Search & Email last-touch conversions were FIRST discovered via Meta Ads or YouTube Ads!
            # - LinkedIn leads often get nurtured via Email or Retargeted via Google Search.
            n_touches = random.choices([1, 2, 3, 4, 5], weights=[0.18, 0.28, 0.29, 0.17, 0.08], k=1)[0]

            # Last touch channel for CRM attribution:
            # If the lead came from YouTube/Meta awareness, sometimes Google Search or Email captures the final touch!
            last_ch = ch
            last_cid = cid
            if ch in ["YouTube Ads", "Meta Ads"] and n_touches >= 2 and random.random() < 0.44:
                last_ch = random.choices(["Google Search", "Email Marketing"], weights=[0.68, 0.32], k=1)[0]
                last_cid = random.choice(ch_campaigns[last_ch])

            journey_channels = []
            for pos in range(1, n_touches + 1):
                if pos == n_touches:
                    t_ch, t_cid = last_ch, last_cid
                elif pos == 1:
                    # First touch skews heavily toward discovery channels (Meta, YouTube, LinkedIn)
                    if ch in ["YouTube Ads", "Meta Ads"]:
                        t_ch, t_cid = ch, cid
                    else:
                        t_ch = random.choices(
                            ["Meta Ads", "YouTube Ads", "LinkedIn Ads", "Google Search", "Email Marketing"],
                            weights=[0.34, 0.26, 0.16, 0.19, 0.05],
                            k=1
                        )[0]
                        t_cid = cid if t_ch == ch else random.choice(ch_campaigns[t_ch])
                else:
                    # Middle touches: nurture & consideration
                    t_ch = random.choices(
                        ["Meta Ads", "Email Marketing", "LinkedIn Ads", "YouTube Ads", "Google Search"],
                        weights=[0.28, 0.27, 0.18, 0.14, 0.13],
                        k=1
                    )[0]
                    t_cid = random.choice(ch_campaigns[t_ch])
                journey_channels.append((pos, t_ch, t_cid))

            # Assign monotonically increasing timestamps ending at created_dt
            days_back = sorted([random.randint(1, 28) for _ in range(n_touches - 1)], reverse=True) + [0]
            interactions_by_pos = {
                "first": ["Ad Click", "Video View", "Social Engagement"],
                "mid": ["Whitepaper Download", "Email Click", "Webinar", "Ad Click"],
                "last": ["Demo Request", "Pricing Page Click", "Free Trial Signup"],
            }

            for (pos, t_ch, t_cid), d_back in zip(journey_channels, days_back):
                t_dt = created_dt - timedelta(days=d_back)
                t_dt = t_dt.replace(hour=random.randint(8, 21), minute=random.randint(0, 59))
                itype = (
                    random.choice(interactions_by_pos["last"]) if pos == n_touches
                    else (random.choice(interactions_by_pos["first"]) if pos == 1 else random.choice(interactions_by_pos["mid"]))
                )
                touchpoints.append({
                    "touchpoint_id": f"TP-{tp_counter:07d}",
                    "lead_id": lead_id,
                    "touch_timestamp": t_dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "channel_raw": dirty_utm(t_ch),
                    "campaign_id": t_cid,
                    "touch_position": pos,
                    "interaction_type": itype,
                })
                tp_counter += 1

            # Messy CRM fields (~5% missing/broken UTM)
            crm_utm = random.choice(["(not set)", "", "direct_unknown"]) if random.random() < 0.05 else dirty_utm(last_ch)
            deal_str = dirty_currency(deal_val) if is_won else random.choice(["0", "0.00", "", "N/A"])
            ltv_str = dirty_currency(ltv_12m) if is_won else "0.00"

            leads.append({
                "lead_id": lead_id,
                "email": email,
                "company_size": csize,
                "region": camp_lookup[cid]["target_region"],
                "created_date": dirty_date(created_dt),
                "utm_source_raw": crm_utm,
                "utm_campaign_id": last_cid,
                "lead_stage": stage,
                "is_mql": is_mql,
                "is_sql": is_sql,
                "is_won": is_won,
                "deal_value": deal_str,
                "closed_date": closed_dt_str,
                "estimated_12m_ltv": ltv_str,
            })

    leads_df = pd.DataFrame(leads)
    tp_df = pd.DataFrame(touchpoints)

    # Inject duplicate CRM leads (~4.5% rows with uppercase/mixed email & new lead_id)
    dup_leads = leads_df.sample(frac=0.045, random_state=SEED).copy()
    dup_leads["lead_id"] = [f"LD-DUP-{i:05d}" for i in range(1, len(dup_leads) + 1)]
    dup_leads["email"] = dup_leads["email"].apply(lambda e: e.upper() if random.random() < 0.5 else f" {e} ")
    dup_leads["is_won"] = 0  # duplicate form submission shouldn't double count won revenue
    dup_leads["deal_value"] = "0.00"
    dup_leads["estimated_12m_ltv"] = "0.00"
    dup_leads["lead_stage"] = "Lead"

    # Inject internal QA / junk test leads (~75 rows)
    junk_rows = []
    for i in range(1, 76):
        junk_dt = datetime(2025, random.randint(1, 12), random.randint(1, 28))
        junk_rows.append({
            "lead_id": f"LD-TST-{i:04d}",
            "email": random.choice([f"qa.test{i}@novapulse-test.com", f"testuser{i}@example.com", f"asdf{i}@fake.io"]),
            "company_size": "1-50",
            "region": "North America",
            "created_date": dirty_date(junk_dt),
            "utm_source_raw": random.choice(["google", "fb", "(not set)"]),
            "utm_campaign_id": "CMP-001",
            "lead_stage": "Lead",
            "is_mql": 0,
            "is_sql": 0,
            "is_won": 0,
            "deal_value": "0.00",
            "closed_date": "",
            "estimated_12m_ltv": "0.00",
        })
    junk_df = pd.DataFrame(junk_rows)

    leads_raw = pd.concat([leads_df, dup_leads, junk_df], ignore_index=True)
    leads_raw = leads_raw.sample(frac=1.0, random_state=SEED).reset_index(drop=True)

    # Inject duplicate touchpoints (~2.1%)
    dup_tp = tp_df.sample(frac=0.021, random_state=SEED).copy()
    tp_raw = pd.concat([tp_df, dup_tp], ignore_index=True)
    tp_raw = tp_raw.sample(frac=1.0, random_state=SEED).reset_index(drop=True)

    return leads_raw, tp_raw


def main():
    campaigns_df = build_campaigns()

    # Build messy raw_campaigns.csv (2 duplicate rows + messy casing/whitespace)
    raw_camp = campaigns_df.drop(columns=["daily_target_spend", "quality_tier"]).copy()
    raw_camp = raw_camp.rename(columns={"channel_clean": "channel"})
    # Introduce light noise in raw_campaigns
    raw_camp.loc[raw_camp.index[:5], "channel"] = raw_camp.loc[raw_camp.index[:5], "channel"].apply(lambda x: f" {x.lower()} ")
    raw_camp.loc[raw_camp.index[10:12], "monthly_budget"] = np.nan
    raw_camp = pd.concat([raw_camp, raw_camp.iloc[:2]], ignore_index=True)
    raw_camp.to_csv(RAW_DIR / "raw_campaigns.csv", index=False)

    # Generate daily ad spend
    clean_ref, raw_spend = generate_ad_spend(campaigns_df)
    raw_spend_out = raw_spend.drop(columns=["_clean_date", "_clean_channel", "_clean_spend", "_clean_cid", "_tier"])
    raw_spend_out.to_csv(RAW_DIR / "raw_ad_spend_daily.csv", index=False)

    # Generate CRM leads and multi-touch journeys
    raw_leads, raw_tp = generate_crm_and_touchpoints(clean_ref, campaigns_df)
    raw_leads.to_csv(RAW_DIR / "raw_crm_leads.csv", index=False)
    raw_tp.to_csv(RAW_DIR / "raw_touchpoints.csv", index=False)

    print("Generated raw datasets in:", RAW_DIR)
    print(f"  raw_campaigns.csv      : {len(raw_camp):,} rows")
    print(f"  raw_ad_spend_daily.csv : {len(raw_spend_out):,} rows")
    print(f"  raw_crm_leads.csv      : {len(raw_leads):,} rows")
    print(f"  raw_touchpoints.csv    : {len(raw_tp):,} rows")
    print(f"  TOTAL RAW ROWS         : {len(raw_camp)+len(raw_spend_out)+len(raw_leads)+len(raw_tp):,} rows")


if __name__ == "__main__":
    main()
