// =============================================================================
// Power Query (M) Script — Raw Ad Spend Cleaning Pipeline
// Use this if connecting Power BI directly to data/raw/raw_ad_spend_daily.csv
// (Recommended Production Pattern: connect Power BI to clean MySQL Star Schema
//  or data/clean/*.csv so SQL handles heavy deduplication & attribution.)
// =============================================================================

let
    // 1. Load raw messy CSV
    Source = Csv.Document(
        File.Contents("C:\PATH\TO\PROJECT\data\raw\raw_ad_spend_daily.csv"),
        [Delimiter=",", Columns=13, Encoding=65001, QuoteStyle=QuoteStyle.None]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),

    // 2. Trim whitespace across key text columns
    Trimmed = Table.TransformColumns(PromotedHeaders, {
        {"record_id", Text.Trim, type text},
        {"date", Text.Trim, type text},
        {"campaign_id", Text.Trim, type text},
        {"campaign_name", Text.Trim, type text},
        {"utm_source", each Text.Lower(Text.Trim(_)), type text},
        {"spend", Text.Trim, type text}
    }),

    // 3. Remove exact duplicate export rows by record_id
    Deduplicated = Table.Distinct(Trimmed, {"record_id"}),

    // 4. Parse mixed date formats (YYYY-MM-DD, MM/DD/YYYY, DD-Mon-YYYY)
    ParsedDate = Table.AddColumn(Deduplicated, "date_key", each
        let
            d1 = try Date.FromText([date], [Format="yyyy-MM-dd", Culture="en-US"]),
            d2 = try Date.FromText([date], [Format="MM/dd/yyyy", Culture="en-US"]),
            d3 = try Date.FromText([date], [Format="dd-MMM-yyyy", Culture="en-US"])
        in
            if not d1[HasError] then d1[Value]
            else if not d2[HasError] then d2[Value]
            else if not d3[HasError] then d3[Value]
            else null,
        type date
    ),

    // 5. Clean dirty currency strings ("$1,245.50", "USD 430.00") -> Number
    CleanedSpend = Table.AddColumn(ParsedDate, "spend_clean", each
        let
            noUsd   = Text.Replace([spend], "USD", ""),
            noCurr  = Text.Replace(Text.Replace(noUsd, "$", ""), ",", ""),
            numVal  = try Number.FromText(Text.Trim(noCurr)) otherwise 0
        in
            numVal,
        type number
    ),

    // 6. Standardize 25+ messy UTM source aliases into 5 canonical channels
    StandardizedChannel = Table.AddColumn(CleanedSpend, "channel_name", each
        if List.Contains({"google", "google_ads", "adwords", "google_search", "goog"}, [utm_source]) then "Google Search"
        else if List.Contains({"meta_ads", "fb", "facebook", "fb_paid", "instagram_ads", "meta"}, [utm_source]) then "Meta Ads"
        else if List.Contains({"linkedin", "li_ads", "linkedin_sponsored", "li_b2b"}, [utm_source]) then "LinkedIn Ads"
        else if List.Contains({"youtube", "yt_ads", "youtube_video", "yt", "youtube_paid"}, [utm_source]) then "YouTube Ads"
        else if List.Contains({"email", "newsletter", "hubspot_email", "email_nurture", "em_blast"}, [utm_source]) then "Email Marketing"
        else "Unattributed",
        type text
    ),

    // 7. Convert numeric types and quarantine bot anomalies (clicks > impressions) & negative spend
    TypedCols = Table.TransformColumnTypes(StandardizedChannel, {
        {"impressions", Int64.Type},
        {"clicks", Int64.Type},
        {"creative_age_days", Int64.Type}
    }),
    FilteredValid = Table.SelectRows(TypedCols, each
        [clicks] <= [impressions] and [spend_clean] > 0 and [date_key] <> null
    ),

    // 8. Add Creative Age Band for Fatigue Analysis
    AddedAgeBand = Table.AddColumn(FilteredValid, "creative_age_band", each
        if [creative_age_days] <= 15 then "01-15 Days"
        else if [creative_age_days] <= 30 then "16-30 Days"
        else if [creative_age_days] <= 45 then "31-45 Days"
        else if [creative_age_days] <= 60 then "46-60 Days"
        else "61+ Days (Fatigued)",
        type text
    ),

    // 9. Select final Star Schema columns
    FinalCols = Table.SelectColumns(AddedAgeBand, {
        "record_id", "date_key", "campaign_id", "channel_name", "region",
        "device", "impressions", "clicks", "spend_clean", "creative_id",
        "creative_age_days", "creative_age_band"
    }),
    RenamedFinal = Table.RenameColumns(FinalCols, {{"spend_clean", "spend"}})
in
    RenamedFinal
