# Executive Recommendation Memo

**TO:** VP of Marketing & Growth Leadership, NovaPulse Digital  
**FROM:** Senior Marketing Data Analyst  
**DATE:** Q1 2026 Planning Cycle (FY 2025 Full-Year Audit)  
**SUBJECT:** Recovering $314.6K in Wasted Ad Spend & Transitioning to Time-Decay Multi-Touch Attribution

---

## 1. Executive Bottom Line (TL;DR)
An end-to-end audit of FY 2025 marketing performance (**$1.20M ad spend → $5.25M closed revenue, 4.38x blended MER**) uncovered **three immediate profit levers** requiring **zero incremental budget**:
1. **Reallocate 70% of wasted spend ($220.2K)** from 7 chronically unprofitable campaigns (`< 0.40x` ROAS) into proven Star campaigns (`>= 3.5x` ROAS) → **Projected +$1.24M net revenue lift (+23.7% ROAS expansion to 5.41x)** even under a conservative `0.85x` diminishing-returns haircut.
2. **Retire Last-Touch attribution** in favor of **Time-Decay Multi-Touch Attribution** so leadership stops under-investing in YouTube (`+440%` credit shift) and Meta (`+139%` credit shift), which initiate the majority of multi-touch enterprise deals.
3. **Mandate a 45-Day Creative Refresh SLA** on Meta, YouTube, and LinkedIn to eliminate `$143.6K` spent on fatigued ad sets suffering `35%–54%` CTR erosion.

---

## 2. Data Reliability Fix (Foundation First)
Before modeling ROI, our MySQL 8.0 ELT cleaning pipeline reconciled **37,314 raw records** across 5 ad platforms and CRM:
- **1,136 corrupt/duplicate records removed or quarantined:** 295 duplicate ad-spend pulls, 37 bot click anomalies (`clicks > impressions`), 36 negative spend billing glitches, 300 duplicate CRM lead emails, 75 internal QA/test leads, and 366 duplicate touchpoints.
- **Standardized upstream tracking defects:** 12,304 inconsistent UTM source variants (`fb`, `FB_Paid`, `adwords`, `GOOG`), 1,704 mixed date formats, 1,433 dirty currency strings, 169 blank `campaign_id` rows, and 314 `(not set)` CRM UTMs recovered via campaign lookup.

---

## 3. Strategic Finding #1: Why Last-Touch Attribution Is Dangerous
Comparing 4 attribution models across **17,420 verified touchpoints** revealed severe distortion under legacy Last-Touch reporting:

| Channel | Spend | Last-Touch ROAS | Time-Decay ROAS | Shift (TD vs LT) | Assist:Close Ratio | Diagnosis |
|---|---:|---:|---:|---:|---:|---|
| **YouTube Ads** | $198.0K | 0.49x | **2.63x** | **+440.1%** | **13.21x** | Top-of-funnel introducer (317 assisted wins vs 24 closes) |
| **Meta Ads** | $322.2K | 1.37x | **3.28x** | **+139.1%** | **4.96x** | Core discovery & mid-funnel driver (635 assisted wins) |
| **Google Search** | $325.4K | 5.39x | **3.91x** | -27.6% | 0.55x | High-intent demand harvester (over-credited by Last-Touch) |
| **LinkedIn Ads** | $293.3K | 5.13x | **4.12x** | -19.7% | 1.91x | High CAC ($2,160) offset by Enterprise deal size (**8.51x LTV:CAC**) |
| **Email Marketing** | $60.8K | 23.87x | **19.61x** | -17.9% | 0.94x | Highest-ROI lifecycle closer; severely under-resourced |

**Risk Prevented:** Under Last-Touch alone, YouTube (`0.49x`) would have been paused entirely — choking top-of-funnel awareness and lowering downstream Google Search branded conversion volume within 60 days.

---

## 4. Strategic Finding #2: $314.6K Wasted Spend Leakage (26.2% of Budget)
Seven broad-targeting campaigns spent **$314,555** while generating just **$48,759** in Time-Decay revenue:
- `Google_NonBrand_Broad_Generic_2025` ($57.3K spend | `0.37x` ROAS)
- `LinkedIn_Broad_JobTitle_Awareness_2025` ($48.3K spend | `0.00x` ROAS)
- `Google_Legacy_Broad_Match_Exp_2025` ($48.1K spend | `0.13x` ROAS)
- `Meta_Broad_Interest_Cold_02_2025` ($44.7K spend | `0.09x` ROAS)
- `Meta_Broad_Interest_Cold_01_2025` ($43.1K spend | `0.25x` ROAS)
- `YouTube_Broad_Affinity_Video_Test_2025` ($40.4K spend | `0.03x` ROAS)
- `YouTube_Unskippable_Brand_Blast_2025` ($32.7K spend | `0.17x` ROAS)

---

## 5. Strategic Finding #3: Creative Fatigue Tax ($143.6K Impacted)
Across paid social and video, creative performance remains stable through Day 45, then drops sharply:
- **Meta Ads:** CTR falls **40.9%** (`1.81%` → `1.07%`) and CPC rises **+40.1%** (`$1.42` → `$1.99`) after Day 60 (`$65.4K` spent on fatigued ads).
- **YouTube Ads:** CTR falls **34.7%** (`1.01%` → `0.66%`) and CPC rises **+33.1%** (`$1.18` → `$1.57`) after Day 60 (`$59.9K` spent).
- **LinkedIn Ads:** CTR drops **53.9%** (`0.89%` → `0.41%`) and CPC jumps **+66.9%** (`$8.42` → `$14.05`).

---

## 6. 30-60-90 Day Action Plan
| Horizon | Action | Owner | Target Outcome |
|---|---|---|---|
| **Days 1–30** | Pause/cap the 7 sub-1.0x campaigns by 70%; shift `$220.2K` into Star campaigns (Brand/Exact Search, Enterprise ABM LinkedIn, Lookalike/Retargeting Meta, Lifecycle Email). | Performance Marketing | **+$1.24M annualized revenue lift**, Blended MER `4.38x → 5.41x` |
| **Days 31–60** | Enforce strict UTM naming taxonomy + automated CRM deduplication rules; deploy Power BI 3-page dashboard on Time-Decay attribution as weekly source of truth. | Marketing Ops & Analytics | `< 0.5%` unattributed spend/leads; single executive source of truth |
| **Days 61–90** | Implement automated creative fatigue alerts at Day 40 and mandatory asset swap by Day 45 on Meta/YouTube/LinkedIn. | Creative & Paid Social | Recover `15%–25%` CPC efficiency on `$143.6K` fatigued spend |
