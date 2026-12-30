-- Nestle Coffee & Beverage Category Strategy Project
-- Run these queries against data/coffee_beverage_category_analytics.db

-- 01_category_channel_growth
WITH bounds AS (
    SELECT MAX(week_start) AS max_week FROM fact_weekly_sales
),
period_sales AS (
    SELECT
        CASE
            WHEN s.week_start > date((SELECT max_week FROM bounds), '-364 days') THEN 'latest_52'
            WHEN s.week_start > date((SELECT max_week FROM bounds), '-728 days')
             AND s.week_start <= date((SELECT max_week FROM bounds), '-364 days') THEN 'prior_52'
        END AS period,
        p.category,
        r.channel,
        SUM(s.dollar_sales) AS dollar_sales,
        SUM(s.units_sold) AS units_sold,
        SUM(s.gross_margin_dollars) AS gross_margin_dollars
    FROM fact_weekly_sales s
    JOIN dim_product p ON p.product_id = s.product_id
    JOIN dim_store st ON st.store_id = s.store_id
    JOIN dim_retailer r ON r.retailer_id = st.retailer_id
    WHERE s.week_start > date((SELECT max_week FROM bounds), '-728 days')
    GROUP BY period, p.category, r.channel
),
pivoted AS (
    SELECT
        category,
        channel,
        SUM(CASE WHEN period = 'latest_52' THEN dollar_sales ELSE 0 END) AS latest_52_dollars,
        SUM(CASE WHEN period = 'prior_52' THEN dollar_sales ELSE 0 END) AS prior_52_dollars,
        SUM(CASE WHEN period = 'latest_52' THEN units_sold ELSE 0 END) AS latest_52_units,
        SUM(CASE WHEN period = 'prior_52' THEN units_sold ELSE 0 END) AS prior_52_units,
        SUM(CASE WHEN period = 'latest_52' THEN gross_margin_dollars ELSE 0 END) AS latest_52_margin,
        SUM(CASE WHEN period = 'prior_52' THEN gross_margin_dollars ELSE 0 END) AS prior_52_margin
    FROM period_sales
    WHERE period IS NOT NULL
    GROUP BY category, channel
)
SELECT
    category,
    channel,
    ROUND(latest_52_dollars, 2) AS latest_52_dollars,
    ROUND(prior_52_dollars, 2) AS prior_52_dollars,
    ROUND(latest_52_dollars - prior_52_dollars, 2) AS dollar_change,
    ROUND((latest_52_dollars * 1.0 / NULLIF(prior_52_dollars, 0)) - 1, 4) AS dollar_growth_pct,
    latest_52_units,
    prior_52_units,
    ROUND(latest_52_margin * 1.0 / NULLIF(latest_52_dollars, 0), 4) AS latest_margin_rate,
    ROUND(prior_52_margin * 1.0 / NULLIF(prior_52_dollars, 0), 4) AS prior_margin_rate
FROM pivoted
ORDER BY dollar_change DESC;

-- 02_brand_share_change
WITH bounds AS (
    SELECT MAX(week_start) AS max_week FROM fact_weekly_sales
),
sales AS (
    SELECT
        CASE
            WHEN s.week_start > date((SELECT max_week FROM bounds), '-364 days') THEN 'latest_52'
            WHEN s.week_start > date((SELECT max_week FROM bounds), '-728 days')
             AND s.week_start <= date((SELECT max_week FROM bounds), '-364 days') THEN 'prior_52'
        END AS period,
        p.category,
        p.manufacturer,
        p.brand,
        SUM(s.dollar_sales) AS dollars
    FROM fact_weekly_sales s
    JOIN dim_product p ON p.product_id = s.product_id
    WHERE s.week_start > date((SELECT max_week FROM bounds), '-728 days')
    GROUP BY period, p.category, p.manufacturer, p.brand
),
shares AS (
    SELECT
        period,
        category,
        manufacturer,
        brand,
        dollars,
        dollars * 1.0 / NULLIF(SUM(dollars) OVER (PARTITION BY period, category), 0) AS dollar_share
    FROM sales
    WHERE period IS NOT NULL
),
pivoted AS (
    SELECT
        category,
        manufacturer,
        brand,
        SUM(CASE WHEN period = 'latest_52' THEN dollars ELSE 0 END) AS latest_52_dollars,
        SUM(CASE WHEN period = 'prior_52' THEN dollars ELSE 0 END) AS prior_52_dollars,
        SUM(CASE WHEN period = 'latest_52' THEN dollar_share ELSE 0 END) AS latest_52_share,
        SUM(CASE WHEN period = 'prior_52' THEN dollar_share ELSE 0 END) AS prior_52_share
    FROM shares
    GROUP BY category, manufacturer, brand
)
SELECT
    category,
    manufacturer,
    brand,
    ROUND(latest_52_dollars, 2) AS latest_52_dollars,
    ROUND(prior_52_dollars, 2) AS prior_52_dollars,
    ROUND(latest_52_share, 4) AS latest_52_share,
    ROUND(prior_52_share, 4) AS prior_52_share,
    ROUND((latest_52_share - prior_52_share) * 100, 2) AS share_point_change
FROM pivoted
ORDER BY share_point_change DESC;

-- 03_promo_effectiveness
-- Promo vs. non-promo comparisons are observational and do not establish causal lift.
WITH bounds AS (
    SELECT MAX(week_start) AS max_week FROM fact_weekly_sales
),
agg AS (
    SELECT
        p.category,
        p.manufacturer,
        p.brand,
        s.promo_flag,
        COUNT(*) AS store_sku_weeks,
        AVG(s.units_sold) AS avg_units,
        AVG(s.dollar_sales) AS avg_dollars,
        SUM(s.gross_margin_dollars) * 1.0 / NULLIF(SUM(s.dollar_sales), 0) AS avg_margin_rate,
        AVG(s.promo_depth) AS avg_promo_depth,
        AVG(s.feature_flag) AS feature_rate,
        AVG(s.display_flag) AS display_rate
    FROM fact_weekly_sales s
    JOIN dim_product p ON p.product_id = s.product_id
    WHERE s.week_start > date((SELECT max_week FROM bounds), '-728 days')
    GROUP BY p.category, p.manufacturer, p.brand, s.promo_flag
),
promoted AS (
    SELECT * FROM agg WHERE promo_flag = 1
),
base AS (
    SELECT * FROM agg WHERE promo_flag = 0
)
SELECT
    promoted.category,
    promoted.manufacturer,
    promoted.brand,
    promoted.store_sku_weeks AS promoted_store_sku_weeks,
    base.store_sku_weeks AS base_store_sku_weeks,
    ROUND(promoted.avg_units, 2) AS promoted_avg_units,
    ROUND(base.avg_units, 2) AS base_avg_units,
    ROUND((promoted.avg_units / NULLIF(base.avg_units, 0)) - 1, 4) AS estimated_unit_lift_pct,
    ROUND(promoted.avg_margin_rate, 4) AS promoted_margin_rate,
    ROUND(base.avg_margin_rate, 4) AS base_margin_rate,
    ROUND((promoted.avg_margin_rate - base.avg_margin_rate) * 100, 2) AS margin_point_delta,
    ROUND(promoted.avg_promo_depth, 3) AS avg_promo_depth,
    ROUND(promoted.feature_rate, 3) AS feature_rate,
    ROUND(promoted.display_rate, 3) AS display_rate
FROM promoted
JOIN base
  ON base.category = promoted.category
 AND base.manufacturer = promoted.manufacturer
 AND base.brand = promoted.brand
ORDER BY estimated_unit_lift_pct DESC;

-- 04_customer_sku_opportunity_score
WITH bounds AS (
    SELECT MAX(week_start) AS max_week FROM fact_weekly_sales
),
nestle AS (
    SELECT
        r.retailer_name,
        r.channel,
        m.region,
        m.market_name,
        p.category,
        p.brand,
        p.product_id,
        p.segment,
        SUM(s.dollar_sales) AS nestle_sku_dollars,
        SUM(s.gross_margin_dollars) AS nestle_sku_margin,
        AVG(s.acv_distribution) AS avg_distribution,
        AVG(s.in_stock_rate) AS avg_in_stock,
        SUM(s.dollar_sales) * 1.0 / NULLIF(SUM(st.acv_weight), 0) AS dollars_per_acv_weight
    FROM fact_weekly_sales s
    JOIN dim_product p ON p.product_id = s.product_id
    JOIN dim_store st ON st.store_id = s.store_id
    JOIN dim_retailer r ON r.retailer_id = st.retailer_id
    JOIN dim_market m ON m.market_id = st.market_id
    WHERE p.manufacturer = 'Nestle USA'
      AND p.is_focus_sku = 1
      AND s.week_start > date((SELECT max_week FROM bounds), '-364 days')
    GROUP BY r.retailer_name, r.channel, m.region, m.market_name, p.category, p.brand, p.product_id, p.segment
),
category_total AS (
    SELECT
        r.retailer_name,
        m.market_name,
        p.category,
        SUM(s.dollar_sales) AS category_dollars
    FROM fact_weekly_sales s
    JOIN dim_product p ON p.product_id = s.product_id
    JOIN dim_store st ON st.store_id = s.store_id
    JOIN dim_retailer r ON r.retailer_id = st.retailer_id
    JOIN dim_market m ON m.market_id = st.market_id
    WHERE s.week_start > date((SELECT max_week FROM bounds), '-364 days')
    GROUP BY r.retailer_name, m.market_name, p.category
)
SELECT
    n.retailer_name,
    n.channel,
    n.region,
    n.market_name,
    n.category,
    n.brand,
    n.product_id,
    n.segment,
    ROUND(n.nestle_sku_dollars, 2) AS nestle_sku_dollars,
    ROUND(n.nestle_sku_margin * 1.0 / NULLIF(n.nestle_sku_dollars, 0), 4) AS margin_rate,
    ROUND(n.nestle_sku_dollars * 1.0 / NULLIF(ct.category_dollars, 0), 4) AS sku_share_of_category,
    ROUND(n.avg_distribution, 3) AS avg_distribution,
    ROUND(n.avg_in_stock, 3) AS avg_in_stock,
    ROUND(n.dollars_per_acv_weight, 2) AS dollars_per_acv_weight,
    -- Score is relative to category maxima; weights and lever thresholds are illustrative, not calibrated.
    ROUND(
        (n.dollars_per_acv_weight * 1.0 / NULLIF(MAX(n.dollars_per_acv_weight) OVER (PARTITION BY n.category), 0) * (1 - n.avg_distribution) * 0.70)
        + (n.nestle_sku_dollars * 1.0 / NULLIF(MAX(n.nestle_sku_dollars) OVER (PARTITION BY n.category), 0) * (1 - n.avg_in_stock) * 0.30),
4
    ) AS opportunity_score,
    CASE
        WHEN n.avg_distribution < 0.82 THEN 'Distribution expansion'
        WHEN n.avg_in_stock < 0.945 THEN 'In-stock recovery'
        WHEN n.nestle_sku_dollars * 1.0 / NULLIF(ct.category_dollars, 0) < 0.18 THEN 'Share defense'
        ELSE 'Merchandising test'
    END AS recommended_lever
FROM nestle n
JOIN category_total ct
  ON ct.retailer_name = n.retailer_name
 AND ct.market_name = n.market_name
 AND ct.category = n.category
WHERE n.avg_distribution < 0.95
   OR n.avg_in_stock < 0.96
ORDER BY opportunity_score DESC;

-- 05_digital_shelf_opportunities
WITH bounds AS (
    SELECT MAX(week_start) AS max_week FROM fact_ecommerce_search
)
SELECT
    p.brand,
    p.product_id,
    p.segment,
    e.search_term,
    ROUND(AVG(e.organic_search_rank), 2) AS avg_organic_rank,
    ROUND(AVG(e.page_views), 0) AS avg_page_views,
    ROUND(AVG(e.conversion_rate_pct), 2) AS avg_conversion_rate_pct,
    ROUND(AVG(e.add_to_cart_rate_pct), 2) AS avg_add_to_cart_rate_pct,
    ROUND(AVG(e.paid_search_flag), 3) AS paid_search_rate,
    -- Mean of row-level heuristic scores; rank gap is not a causal estimate.
    ROUND(
        AVG(MAX(e.organic_search_rank - 8, 0) * e.conversion_rate_pct * e.page_views / 100.0),
        2
    ) AS digital_shelf_opportunity_score
FROM fact_ecommerce_search e
JOIN dim_product p ON p.product_id = e.product_id
WHERE p.manufacturer = 'Nestle USA'
  AND p.is_focus_sku = 1
  AND e.week_start > date((SELECT max_week FROM bounds), '-364 days')
GROUP BY p.brand, p.product_id, p.segment, e.search_term
ORDER BY digital_shelf_opportunity_score DESC
LIMIT 40;

-- 06_household_panel_hotspots
WITH bounds AS (
    SELECT MAX(week_start) AS max_week FROM fact_household_panel
)
-- Unweighted row means; loyalty depth is an illustrative proxy, not measured loyalty.
    SELECT
    m.region,
    m.market_name,
    h.category,
    h.brand,
    ROUND(AVG(h.household_penetration_pct), 3) AS avg_household_penetration_pct,
    ROUND(AVG(h.repeat_rate_pct), 2) AS avg_repeat_rate_pct,
    ROUND(AVG(h.units_per_buyer), 3) AS avg_units_per_buyer,
    ROUND(AVG(h.spend_per_trip), 2) AS avg_spend_per_trip,
    ROUND(AVG(h.household_penetration_pct) * AVG(h.repeat_rate_pct) / 100, 3) AS loyalty_depth_index
FROM fact_household_panel h
JOIN dim_market m ON m.market_id = h.market_id
WHERE h.week_start > date((SELECT max_week FROM bounds), '-364 days')
  AND h.brand IN ('Coffee-Mate', 'Natural Bliss', 'Starbucks at Home', 'Nescafe', 'Seattle''s Best', 'Nesquik')
GROUP BY m.region, m.market_name, h.category, h.brand
ORDER BY loyalty_depth_index DESC
LIMIT 50;
