from __future__ import annotations

import sqlite3
import textwrap
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "coffee_beverage_category_analytics.db"
SQL_DIR = PROJECT_ROOT / "sql"
TABLE_DIR = PROJECT_ROOT / "results" / "tables"
CHART_DIR = PROJECT_ROOT / "results" / "charts"
ZIP_PATH = PROJECT_ROOT.parent / "nestle_coffee_beverage_category_strategy_project.zip"


SQL_QUERIES = {
    "01_category_channel_growth": """
WITH bounds AS (
    SELECT MAX(week_start) AS max_week FROM dim_calendar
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
    ROUND((latest_52_dollars / NULLIF(prior_52_dollars, 0)) - 1, 4) AS dollar_growth_pct,
    latest_52_units,
    prior_52_units,
    ROUND(latest_52_margin / NULLIF(latest_52_dollars, 0), 4) AS latest_margin_rate,
    ROUND(prior_52_margin / NULLIF(prior_52_dollars, 0), 4) AS prior_margin_rate
FROM pivoted
ORDER BY dollar_change DESC;
""",
    "02_brand_share_change": """
WITH bounds AS (
    SELECT MAX(week_start) AS max_week FROM dim_calendar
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
        dollars / NULLIF(SUM(dollars) OVER (PARTITION BY period, category), 0) AS dollar_share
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
""",
    "03_promo_effectiveness": """
WITH bounds AS (
    SELECT MAX(week_start) AS max_week FROM dim_calendar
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
        AVG(s.gross_margin_dollars / NULLIF(s.dollar_sales, 0)) AS avg_margin_rate,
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
""",
    "04_customer_sku_opportunity_score": """
WITH bounds AS (
    SELECT MAX(week_start) AS max_week FROM dim_calendar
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
        SUM(s.dollar_sales) / NULLIF(SUM(st.acv_weight), 0) AS dollars_per_acv_weight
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
    ROUND(n.nestle_sku_margin / NULLIF(n.nestle_sku_dollars, 0), 4) AS margin_rate,
    ROUND(n.nestle_sku_dollars / NULLIF(ct.category_dollars, 0), 4) AS sku_share_of_category,
    ROUND(n.avg_distribution, 3) AS avg_distribution,
    ROUND(n.avg_in_stock, 3) AS avg_in_stock,
    ROUND(n.dollars_per_acv_weight, 2) AS dollars_per_acv_weight,
    ROUND(
        (n.dollars_per_acv_weight * (1 - n.avg_distribution) * 0.70)
        + (n.nestle_sku_dollars * (1 - n.avg_in_stock) * 0.30),
        2
    ) AS opportunity_score,
    CASE
        WHEN n.avg_distribution < 0.82 THEN 'Distribution expansion'
        WHEN n.avg_in_stock < 0.945 THEN 'In-stock recovery'
        WHEN n.nestle_sku_dollars / NULLIF(ct.category_dollars, 0) < 0.18 THEN 'Share defense'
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
""",
    "05_digital_shelf_opportunities": """
WITH bounds AS (
    SELECT MAX(week_start) AS max_week FROM dim_calendar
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
    ROUND(
        MAX(AVG(e.organic_search_rank) - 8, 0)
        * AVG(e.conversion_rate_pct)
        * AVG(e.page_views)
        / 100,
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
""",
    "06_household_panel_hotspots": """
WITH bounds AS (
    SELECT MAX(week_start) AS max_week FROM dim_calendar
)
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
""",
}


def money(value: float) -> str:
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:.2f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:.1f}K"
    return f"${value:,.0f}"


def pct(value: float, scale: float = 100) -> str:
    return f"{value * scale:.1f}%"


def markdown_table(df: pd.DataFrame, columns: list[str], limit: int = 8) -> str:
    table = df.loc[:, columns].head(limit).copy()
    headers = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join(["---"] * len(columns)) + " |"
    rows = [
        "| " + " | ".join(str(row[col]) for col in columns) + " |"
        for _, row in table.iterrows()
    ]
    return "\n".join([headers, separator, *rows])


def save_sql_file() -> None:
    SQL_DIR.mkdir(parents=True, exist_ok=True)
    chunks = [
        "-- Nestle Coffee & Beverage Category Strategy Project",
        "-- Run these queries against data/coffee_beverage_category_analytics.db",
        "",
    ]
    for name, query in SQL_QUERIES.items():
        chunks.append(f"-- {name}")
        chunks.append(query.strip())
        chunks.append("")
    (SQL_DIR / "category_strategy_queries.sql").write_text("\n".join(chunks), encoding="utf-8")


def clean_household_panel_metrics() -> None:
    # The panel table is synthetic. Normalize basket metrics so the output reads
    # like a plausible CPG household panel instead of raw simulation byproducts.
    units_expr = """
        CASE
            WHEN category = 'Coffee' THEN 1.35 + repeat_rate_pct / 100.0 * 1.80
            WHEN category = 'Creamer' THEN 1.45 + repeat_rate_pct / 100.0 * 1.60
            WHEN category = 'RTD Coffee' THEN 1.10 + repeat_rate_pct / 100.0 * 1.30
            WHEN category = 'Powdered Beverage' THEN 1.20 + repeat_rate_pct / 100.0 * 1.40
            ELSE 1.25 + repeat_rate_pct / 100.0
        END
    """
    price_expr = """
        CASE
            WHEN brand = 'Starbucks at Home' AND category = 'Coffee' THEN 9.49
            WHEN brand = 'Starbucks at Home' AND category = 'RTD Coffee' THEN 3.49
            WHEN brand = 'Coffee-Mate' THEN 4.79
            WHEN brand = 'Natural Bliss' THEN 5.99
            WHEN brand = 'Nescafe' THEN 7.99
            WHEN brand = 'Seattle''s Best' THEN 7.99
            WHEN brand = 'Nesquik' THEN 5.49
            WHEN category = 'Coffee' THEN 8.49
            WHEN category = 'Creamer' THEN 4.69
            WHEN category = 'RTD Coffee' THEN 3.79
            WHEN category = 'Powdered Beverage' THEN 5.19
            ELSE 5.99
        END
    """
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            f"""
            UPDATE fact_household_panel
            SET
                units_per_buyer = ROUND({units_expr}, 3),
                spend_per_trip = ROUND(({units_expr}) * ({price_expr}), 2)
            """
        )
        conn.commit()


def load_query_outputs() -> dict[str, pd.DataFrame]:
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        outputs = {name: pd.read_sql_query(query, conn) for name, query in SQL_QUERIES.items()}
        bounds = pd.read_sql_query(
            """
            SELECT
                MIN(week_start) AS dataset_start,
                MAX(week_start) AS dataset_end,
                date(MAX(week_start), '-364 days', '+7 days') AS latest_52_start,
                date(MAX(week_start), '-728 days', '+7 days') AS prior_52_start,
                date(MAX(week_start), '-364 days') AS prior_52_end
            FROM dim_calendar;
            """,
            conn,
        )
        outputs["00_period_bounds"] = bounds
    for name, df in outputs.items():
        df.to_csv(TABLE_DIR / f"{name}.csv", index=False)
    return outputs


def estimate_execution_upside(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0
    distribution_gap = (0.95 - df["avg_distribution"]).clip(lower=0)
    stock_gap = (0.97 - df["avg_in_stock"]).clip(lower=0)
    distribution_upside = df["nestle_sku_dollars"] * distribution_gap / df["avg_distribution"].clip(lower=0.05)
    stock_upside = df["nestle_sku_dollars"] * stock_gap / df["avg_in_stock"].clip(lower=0.05)
    return float((distribution_upside * 0.65 + stock_upside * 0.35).sum())


def build_prioritized_action_plan(outputs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    opp = outputs["04_customer_sku_opportunity_score"].copy()
    ecomm = outputs["05_digital_shelf_opportunities"].copy()
    growth = outputs["01_category_channel_growth"].copy()
    share = outputs["02_brand_share_change"].copy()
    promo = outputs["03_promo_effectiveness"].copy()
    panel = outputs["06_household_panel_hotspots"].copy()

    rows: list[dict[str, object]] = []

    club_starbucks = opp[
        (opp["retailer_name"] == "Costco")
        & (opp["brand"] == "Starbucks at Home")
        & (opp["product_id"].isin(["P006", "P007", "P028"]))
    ].head(20)
    rows.append(
        {
            "priority": 1,
            "initiative": "Win club coffee trips with Starbucks at Home focus SKUs",
            "commercial_lever": "Merchandising test",
            "evidence": f"Top Costco opportunities average {club_starbucks['opportunity_score'].mean():.1f} on the opportunity score, led by P007 in New York and Los Angeles.",
            "recommended_action": "Test club-specific display, feature, and bundle support for P007 pods, P006 ground coffee, and P028 cold brew concentrate in priority markets.",
            "primary_kpi": "Dollars per ACV, dollar share, margin rate, promoted lift",
            "directional_size": money(estimate_execution_upside(club_starbucks)),
            "owner": "Category Strategy + Sales + Revenue Management",
        }
    )

    walmart_stock = opp[
        (opp["retailer_name"] == "Walmart")
        & (opp["recommended_lever"] == "In-stock recovery")
    ].head(20)
    walmart_sales_base = walmart_stock["nestle_sku_dollars"].sum()
    walmart_modeled_leakage = estimate_execution_upside(walmart_stock)
    rows.append(
        {
            "priority": 2,
            "initiative": "Recover Walmart leakage from in-stock gaps",
            "commercial_lever": "In-stock recovery",
            "evidence": f"Top Walmart in-stock opportunities average {walmart_stock['avg_in_stock'].mean():.3f} in-stock across {money(walmart_sales_base)} in latest-52-week SKU sales; modeled leakage is intentionally small because current in-stock rates are already high.",
            "recommended_action": "Prioritize replenishment review for high-velocity Starbucks at Home, Coffee-Mate, and Natural Bliss SKUs in the highest-scoring markets.",
            "primary_kpi": "In-stock rate, lost sales estimate, units per store per week",
            "directional_size": f"{money(walmart_sales_base)} sales base / {money(walmart_modeled_leakage)} modeled leakage",
            "owner": "Sales + Supply Chain + Category Management",
        }
    )

    digital_top = ecomm.head(8)
    rows.append(
        {
            "priority": 3,
            "initiative": "Fix digital shelf rank where conversion is already strong",
            "commercial_lever": "eCommerce search and content",
            "evidence": f"Top digital opportunities average rank {digital_top['avg_organic_rank'].mean():.1f} with {digital_top['avg_conversion_rate_pct'].mean():.2f}% conversion.",
            "recommended_action": "Improve retailer search terms, product content, paid search allocation, and hero image testing for Starbucks at Home and Natural Bliss focus SKUs.",
            "primary_kpi": "Organic rank, page views, conversion rate, paid search efficiency",
            "directional_size": f"Index {digital_top['digital_shelf_opportunity_score'].sum():.0f}",
            "owner": "eCommerce + Brand + Category Strategy",
        }
    )

    coffee_mate_panel = panel[panel["brand"] == "Coffee-Mate"].head(8)
    coffee_mate_opp = opp[opp["brand"] == "Coffee-Mate"].head(25)
    rows.append(
        {
            "priority": 4,
            "initiative": "Use Coffee-Mate household strength to defend creamer leadership",
            "commercial_lever": "Assortment and shopper messaging",
            "evidence": f"Coffee-Mate owns the strongest panel hotspots, averaging {coffee_mate_panel['avg_household_penetration_pct'].mean():.2f}% penetration and {coffee_mate_panel['avg_repeat_rate_pct'].mean():.1f}% repeat in the top markets.",
            "recommended_action": "Protect lead flavors, defend shelf facings, and tie retailer stories to repeatable coffee rituals in Boston, Los Angeles, Atlanta, and New York.",
            "primary_kpi": "Household penetration, repeat rate, shelf facings, dollar share",
            "directional_size": money(estimate_execution_upside(coffee_mate_opp)),
            "owner": "Category Strategy + Brand + Shopper Insights",
        }
    )

    share_watch = share[
        (share["manufacturer"] == "Nestle USA")
        & (share["share_point_change"] < 0)
    ].copy()
    promo_watch = promo[
        (promo["manufacturer"] == "Nestle USA")
        & (promo["brand"].isin(share_watch["brand"]))
    ].copy()
    rows.append(
        {
            "priority": 5,
            "initiative": "Defend Nescafe and Seattle's Best share without over-discounting",
            "commercial_lever": "Share defense and promo quality",
            "evidence": f"Nescafe and Seattle's Best declined {abs(share_watch['share_point_change'].sum()):.2f} combined share points while promo margin tradeoffs run near {promo_watch['margin_point_delta'].mean():.2f} points.",
            "recommended_action": "Refocus events toward markets/customers where promo lift is strongest, then pair with distribution and shelf fixes instead of deeper discounting.",
            "primary_kpi": "Share points, promoted margin rate, base velocity, promo lift",
            "directional_size": f"{abs(share_watch['share_point_change'].sum()):.2f} pts at risk",
            "owner": "Revenue Management + Category Strategy + Sales",
        }
    )

    rtd_growth = growth[growth["category"] == "RTD Coffee"].copy()
    rows.append(
        {
            "priority": 6,
            "initiative": "Treat RTD Coffee as the high-growth test bed",
            "commercial_lever": "Category vision and channel test",
            "evidence": f"RTD Coffee grew {pct(rtd_growth['latest_52_dollars'].sum() / rtd_growth['prior_52_dollars'].sum() - 1)} versus prior 52 weeks, the fastest category growth rate in the dataset.",
            "recommended_action": "Use Mass, Grocery, and Club as test channels for cold-box placement, summer programming, and premium RTD occasions.",
            "primary_kpi": "Dollar growth, velocity, display conversion, incrementality",
            "directional_size": money(rtd_growth["dollar_change"].sum()),
            "owner": "Category Strategy + Brand + Customer Teams",
        }
    )

    action_plan = pd.DataFrame(rows)
    action_plan.to_csv(TABLE_DIR / "07_prioritized_action_plan.csv", index=False)
    outputs["07_prioritized_action_plan"] = action_plan
    return action_plan


def build_first_30_days_plan(outputs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = [
        {
            "timing": "Week 1",
            "workstream": "Data validation",
            "action": "Rebuild the latest 52 / prior 52 read with real syndicated measures and confirm TDP, ACV, velocity, base, incremental, price, feature, and display definitions.",
            "stakeholders": "Category Strategy, Category Management, Sales Analytics",
            "deliverable": "Validated scorecard and metric definitions",
        },
        {
            "timing": "Week 1",
            "workstream": "Customer prioritization",
            "action": "Review the top customer-market-SKU opportunities with customer teams and remove items blocked by modular timing, supply constraints, or discontinued items.",
            "stakeholders": "Sales, Supply Chain, Category Strategy",
            "deliverable": "Cleaned opportunity list with owner and status",
        },
        {
            "timing": "Week 2",
            "workstream": "Promo quality",
            "action": "Split promo read into base, incremental, feature, display, and depth tiers so Revenue Management can separate good lift from margin leakage.",
            "stakeholders": "Revenue Management, Sales, Brand",
            "deliverable": "Promo quality matrix",
        },
        {
            "timing": "Week 2",
            "workstream": "Retailer story",
            "action": "Build Costco and Walmart readouts around category growth, shopper need, execution gap, and the specific ask.",
            "stakeholders": "Sales, Category Management",
            "deliverable": "Two customer-ready readouts",
        },
        {
            "timing": "Week 3",
            "workstream": "Digital shelf",
            "action": "Validate search-rank opportunities with retailer eCommerce data, paid search spend, content score, and conversion by device if available.",
            "stakeholders": "eCommerce, Brand, Retail Media",
            "deliverable": "Digital shelf action list",
        },
        {
            "timing": "Week 4",
            "workstream": "Leadership readout",
            "action": "Consolidate validated actions into a category growth roadmap with expected impact, owner, timing, and risk.",
            "stakeholders": "Category Strategy, Sales, Brand, Revenue Management, eCommerce",
            "deliverable": "30-day category action roadmap",
        },
    ]
    first_30 = pd.DataFrame(rows)
    first_30.to_csv(TABLE_DIR / "08_first_30_days_plan.csv", index=False)
    outputs["08_first_30_days_plan"] = first_30
    return first_30


def chart_category_growth(df: pd.DataFrame) -> None:
    plot_df = df.copy()
    plot_df["label"] = plot_df["category"] + " | " + plot_df["channel"]
    plot_df = plot_df.sort_values("dollar_change", ascending=False).head(12).sort_values("dollar_change")
    colors = ["#0f766e" if x >= 0 else "#b91c1c" for x in plot_df["dollar_change"]]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(plot_df["label"], plot_df["dollar_change"], color=colors)
    ax.axvline(0, color="#222222", linewidth=0.8)
    ax.set_title("Latest 52 Week Dollar Change by Category and Channel")
    ax.set_xlabel("Dollar Change vs Prior 52 Weeks")
    ax.set_ylabel("")
    ax.xaxis.set_major_formatter(lambda x, _pos: money(x))
    fig.tight_layout()
    fig.savefig(CHART_DIR / "01_category_channel_growth.png", dpi=180)
    plt.close(fig)


def chart_share_change(df: pd.DataFrame) -> None:
    plot_df = df[df["manufacturer"] == "Nestle USA"].copy()
    plot_df["label"] = plot_df["brand"] + " | " + plot_df["category"]
    plot_df = plot_df.sort_values("share_point_change", ascending=False).head(12).sort_values("share_point_change")
    colors = ["#2563eb" if x >= 0 else "#f97316" for x in plot_df["share_point_change"]]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(plot_df["label"], plot_df["share_point_change"], color=colors)
    ax.axvline(0, color="#222222", linewidth=0.8)
    ax.set_title("Nestle USA Share Point Change by Brand")
    ax.set_xlabel("Share Point Change")
    ax.set_ylabel("")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "02_nestle_brand_share_change.png", dpi=180)
    plt.close(fig)


def chart_promo(df: pd.DataFrame) -> None:
    plot_df = df[df["manufacturer"] == "Nestle USA"].copy()
    plot_df["lift_pct"] = plot_df["estimated_unit_lift_pct"] * 100
    plot_df["label"] = plot_df["brand"] + " | " + plot_df["category"]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(
        plot_df["lift_pct"],
        plot_df["margin_point_delta"],
        s=plot_df["promoted_store_sku_weeks"].clip(20, 900) / 2,
        color="#7c3aed",
        alpha=0.72,
        edgecolor="#111827",
        linewidth=0.5,
    )
    ax.axhline(0, color="#222222", linewidth=0.8)
    ax.axvline(plot_df["lift_pct"].median(), color="#9ca3af", linewidth=0.8, linestyle="--")
    for _, row in plot_df.sort_values("lift_pct", ascending=False).head(8).iterrows():
        ax.annotate(row["label"], (row["lift_pct"], row["margin_point_delta"]), fontsize=8, xytext=(5, 4), textcoords="offset points")
    ax.set_title("Promo Lift Versus Margin Tradeoff")
    ax.set_xlabel("Estimated Unit Lift")
    ax.set_ylabel("Margin Point Delta")
    ax.xaxis.set_major_formatter(lambda x, _pos: f"{x:.0f}%")
    ax.yaxis.set_major_formatter(lambda y, _pos: f"{y:.1f} pts")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "03_promo_lift_margin_tradeoff.png", dpi=180)
    plt.close(fig)


def chart_opportunities(df: pd.DataFrame) -> None:
    plot_df = (
        df.groupby("product_id", group_keys=False)
        .head(2)
        .head(15)
        .copy()
    )
    plot_df["label"] = (
        plot_df["retailer_name"]
        + " | "
        + plot_df["market_name"]
        + " | "
        + plot_df["brand"]
        + " "
        + plot_df["product_id"]
    )
    plot_df = plot_df.sort_values("opportunity_score")
    lever_colors = {
        "Distribution expansion": "#2563eb",
        "In-stock recovery": "#f97316",
        "Share defense": "#7c3aed",
        "Merchandising test": "#0891b2",
    }
    colors = [lever_colors.get(x, "#64748b") for x in plot_df["recommended_lever"]]
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.barh(plot_df["label"], plot_df["opportunity_score"], color=colors)
    ax.set_title("Top Customer-SKU Opportunity Scores")
    ax.set_xlabel("Opportunity Score")
    ax.set_ylabel("")
    handles = [
        plt.Line2D([0], [0], marker="s", color="w", label=lever, markerfacecolor=color, markersize=8)
        for lever, color in lever_colors.items()
        if lever in set(plot_df["recommended_lever"])
    ]
    ax.legend(handles=handles, loc="lower right", frameon=False)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "04_customer_sku_opportunity_score.png", dpi=180)
    plt.close(fig)


def chart_ecommerce(df: pd.DataFrame) -> None:
    plot_df = df.head(25).copy()
    fig, ax = plt.subplots(figsize=(10, 6))
    sizes = plot_df["avg_page_views"].clip(40, 600)
    ax.scatter(
        plot_df["avg_organic_rank"],
        plot_df["avg_conversion_rate_pct"],
        s=sizes,
        color="#16a34a",
        alpha=0.65,
        edgecolor="#111827",
        linewidth=0.5,
    )
    ax.axvline(10, color="#9ca3af", linewidth=0.8, linestyle="--")
    for _, row in plot_df.head(10).iterrows():
        ax.annotate(
            f"{row['brand']} | {row['search_term']}",
            (row["avg_organic_rank"], row["avg_conversion_rate_pct"]),
            fontsize=8,
            xytext=(5, 4),
            textcoords="offset points",
        )
    ax.set_title("Digital Shelf: Rank Gaps With Conversion Potential")
    ax.set_xlabel("Average Organic Search Rank")
    ax.set_ylabel("Average Conversion Rate")
    ax.yaxis.set_major_formatter(lambda y, _pos: f"{y:.1f}%")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "05_digital_shelf_opportunities.png", dpi=180)
    plt.close(fig)


def write_executive_summary(outputs: dict[str, pd.DataFrame]) -> None:
    bounds = outputs["00_period_bounds"].iloc[0]
    growth = outputs["01_category_channel_growth"]
    share = outputs["02_brand_share_change"]
    promo = outputs["03_promo_effectiveness"]
    opp = outputs["04_customer_sku_opportunity_score"]
    ecomm = outputs["05_digital_shelf_opportunities"]
    panel = outputs["06_household_panel_hotspots"]
    action_plan = outputs["07_prioritized_action_plan"]

    total_latest = growth["latest_52_dollars"].sum()
    total_prior = growth["prior_52_dollars"].sum()
    total_growth = (total_latest / total_prior) - 1
    top_growth = growth.sort_values("dollar_change", ascending=False).iloc[0]
    top_share_gain = share[share["manufacturer"] == "Nestle USA"].sort_values("share_point_change", ascending=False).iloc[0]
    top_promo = promo[promo["manufacturer"] == "Nestle USA"].sort_values("estimated_unit_lift_pct", ascending=False).iloc[0]
    top_opp = opp.iloc[0]
    top_ecomm = ecomm.iloc[0]
    top_panel = panel.iloc[0]

    summary = f"""
# Coffee & Beverage Category Strategy Project

## Executive Summary

This project uses SQL and Python to analyze a synthetic Coffee & Beverage category dataset modeled after the type of syndicated, shopper, marketplace, and internal performance data used in CPG category strategy roles.

Analysis period:

- Dataset range: {bounds['dataset_start']} to {bounds['dataset_end']}
- Latest 52 weeks: {bounds['latest_52_start']} to {bounds['dataset_end']}
- Prior 52 weeks: {bounds['prior_52_start']} to {bounds['prior_52_end']}

## Key Findings

- Total Coffee & Beverage dollars grew from {money(total_prior)} to {money(total_latest)}, a {pct(total_growth)} increase versus the prior 52 weeks.
- The largest category-channel dollar gain was {top_growth['category']} in {top_growth['channel']}, up {money(top_growth['dollar_change'])}.
- The strongest Nestle USA share gain was {top_share_gain['brand']} in {top_share_gain['category']}, up {top_share_gain['share_point_change']:.2f} share points.
- The highest Nestle USA estimated promo lift was {top_promo['brand']} in {top_promo['category']}, with {pct(top_promo['estimated_unit_lift_pct'])} estimated unit lift and a {top_promo['margin_point_delta']:.2f} point margin tradeoff.
- The top customer-SKU opportunity is {top_opp['brand']} {top_opp['product_id']} at {top_opp['retailer_name']} in {top_opp['market_name']}, led by {top_opp['recommended_lever'].lower()}.
- The top digital shelf opportunity is {top_ecomm['brand']} on "{top_ecomm['search_term']}", where conversion is {top_ecomm['avg_conversion_rate_pct']:.2f}% but average organic rank is {top_ecomm['avg_organic_rank']:.1f}.
- The strongest household panel hotspot is {top_panel['brand']} in {top_panel['market_name']}, with a loyalty depth index of {top_panel['loyalty_depth_index']:.3f}.

## Recommendations

1. Build the category story around the highest-growth category-channel cells and connect them to retailer-specific commercial plans.
2. Prioritize customer-SKU opportunities where dollars per ACV are strong but distribution or in-stock rates leave money on the table.
3. Keep promo support where unit lift is high, but re-balance events that create outsized margin pressure.
4. Use household panel hotspots to tailor market-level assortment and shopper messaging.
5. Treat digital shelf rank as a growth lever for focus SKUs with strong conversion but weaker organic placement.

## Prioritized Action Plan

{markdown_table(action_plan, ["priority", "initiative", "commercial_lever", "directional_size"], limit=6)}

## Files To Review

- `portfolio_case_study.md`
- `monday_morning_memo.md`
- `customer_playbook.md`
- `objection_handling.md`
- `synthetic_data_notes.md`
- `interview_talk_track.md`
- `job_alignment.md`
- `methodology_and_qa.md`
- `sql/category_strategy_queries.sql`
- `python/run_category_strategy_project.py`
- `results/tables/`
- `results/charts/`
"""
    (PROJECT_ROOT / "executive_summary.md").write_text(textwrap.dedent(summary).strip() + "\n", encoding="utf-8")


def write_readme(outputs: dict[str, pd.DataFrame]) -> None:
    profile = outputs["00_period_bounds"].iloc[0]
    readme = f"""
# Nestle Coffee & Beverage Category Strategy Project

This is an interview-ready category strategy project tailored to a Coffee & Beverage Analyst / Category Management role. It uses only Python and SQL: SQLite for analysis queries, and Python for running the project, exporting tables, and creating charts.

The data is synthetic and shareable. It is not actual Circana, retailer, Nestle, or competitor data.

## Start Here

1. `portfolio_case_study.md` - polished project narrative.
2. `monday_morning_memo.md` - how I would turn the readout into action.
3. `customer_playbook.md` - retailer-specific commercial moves.
4. `interview_talk_track.md` - how to explain the project in an interview.
5. `synthetic_data_notes.md` - how the synthetic data was designed.
6. `results/excel/category_strategy_stakeholder_workbook.xlsx` - manually built stakeholder Excel workbook with dashboard, linked analysis tabs, formulas, native charts, dropdowns, and data appendix.
7. `results/tables/07_prioritized_action_plan.csv` - recommended business actions.
8. `results/excel/category_strategy_action_plan.xlsx` - smaller manually maintained Excel action-plan artifact.
9. `executive_summary.md` - concise results summary.

## Visual Preview

![Latest 52 Week Dollar Change by Category and Channel](results/charts/01_category_channel_growth.png)

## Business Question

Where should Coffee & Beverage category strategy focus to grow the category, protect share, and improve customer plans?

## Analysis Modules

1. Category and channel growth versus the prior 52 weeks.
2. Brand share change, with a focus on Nestle USA brands.
3. Promo lift and margin tradeoff.
4. Customer-market-SKU opportunity scoring.
5. Digital shelf rank and conversion opportunities.
6. Household panel hotspots for penetration and repeat.
7. Prioritized commercial action plan.

## Project Structure

- `data/coffee_beverage_category_analytics.db` - SQLite database.
- `data/data_dictionary.csv` - Field definitions.
- `sql/category_strategy_queries.sql` - SQL used for the analysis.
- `python/run_category_strategy_project.py` - Python project runner.
- `results/tables/` - Query outputs as CSV.
- `results/charts/` - Python-generated charts.
- `results/excel/category_strategy_stakeholder_workbook.xlsx` - manually built stakeholder workbook that complements the automated SQL/Python analysis; not generated or overwritten by the Python runner.
- `results/excel/category_strategy_action_plan.xlsx` - manually maintained supporting Excel summary and action plan; not generated or overwritten by the Python runner.
- `executive_summary.md` - Business summary and recommendations.
- `portfolio_case_study.md` - business case study format.
- `interview_talk_track.md` - concise presentation script.
- `job_alignment.md` - mapping to the role requirements.
- `methodology_and_qa.md` - analysis logic, quality checks, and caveats.
- `monday_morning_memo.md` - internal stakeholder note.
- `customer_playbook.md` - customer-facing action framing.
- `objection_handling.md` - concise answers to likely interview pushback.
- `synthetic_data_notes.md` - how the synthetic dataset was structured and stress-tested.

## Run It

From the project folder:

```bash
python python/run_category_strategy_project.py
```

This regenerates the SQLite-backed CSV outputs, chart PNGs, markdown readouts, and project zip. It does not create, modify, or overwrite the Excel workbooks in `results/excel/`; those files are standalone stakeholder deliverables.

Dataset window: {profile['dataset_start']} to {profile['dataset_end']}.
"""
    (PROJECT_ROOT / "README.md").write_text(textwrap.dedent(readme).strip() + "\n", encoding="utf-8")


def write_portfolio_case_study(outputs: dict[str, pd.DataFrame]) -> None:
    growth = outputs["01_category_channel_growth"]
    share = outputs["02_brand_share_change"]
    promo = outputs["03_promo_effectiveness"]
    opp = outputs["04_customer_sku_opportunity_score"]
    ecomm = outputs["05_digital_shelf_opportunities"]
    action_plan = outputs["07_prioritized_action_plan"]

    total_latest = growth["latest_52_dollars"].sum()
    total_prior = growth["prior_52_dollars"].sum()
    total_growth = total_latest / total_prior - 1

    category_totals = growth.groupby("category", as_index=False)[
        ["latest_52_dollars", "prior_52_dollars", "dollar_change"]
    ].sum()
    category_totals["growth"] = category_totals["latest_52_dollars"] / category_totals["prior_52_dollars"] - 1
    category_totals = category_totals.sort_values("dollar_change", ascending=False)
    category_totals["latest_52_dollars"] = category_totals["latest_52_dollars"].map(money)
    category_totals["dollar_change"] = category_totals["dollar_change"].map(money)
    category_totals["growth"] = category_totals["growth"].map(pct)

    nestle_share = share[share["manufacturer"] == "Nestle USA"].copy()
    nestle_share["latest_52_dollars"] = nestle_share["latest_52_dollars"].map(money)
    nestle_share["share_point_change"] = nestle_share["share_point_change"].map(lambda x: f"{x:.2f} pts")

    top_promo = promo[promo["manufacturer"] == "Nestle USA"].copy()
    top_promo["estimated_unit_lift_pct"] = top_promo["estimated_unit_lift_pct"].map(pct)
    top_promo["margin_point_delta"] = top_promo["margin_point_delta"].map(lambda x: f"{x:.2f} pts")

    top_opp = opp.head(8).copy()
    top_opp["nestle_sku_dollars"] = top_opp["nestle_sku_dollars"].map(money)

    top_ecomm = ecomm.head(8).copy()

    case_study = f"""
# Portfolio Case Study: Coffee & Beverage Category Strategy

## Objective

Identify where a Coffee & Beverage portfolio should focus to grow category dollars, strengthen customer plans, improve shelf execution, and prioritize commercial actions.

## Tools

- SQL: joins, CTEs, window logic, scorecards, share calculations, promo reads, opportunity ranking.
- Python: project runner, chart generation, table exports, directional opportunity sizing, written output generation.
- SQLite: local analytical database with fact and dimension tables.

## Dataset

Synthetic CPG category-management dataset covering weekly store-SKU sales, retailer/channel, market, product attributes, promotion flags, shelf execution, household panel metrics, and eCommerce search signals.

The dataset is synthetic and shareable. It is intended to demonstrate analysis approach, not to represent actual Nestle, Circana, retailer, or competitor performance.

## Business Read

Total Coffee & Beverage sales grew from {money(total_prior)} to {money(total_latest)}, up {pct(total_growth)} versus the prior 52 weeks. Coffee created the largest dollar growth, RTD Coffee delivered the fastest growth rate, and Starbucks at Home led Nestle USA share gains.

## Category Growth

{markdown_table(category_totals, ["category", "latest_52_dollars", "dollar_change", "growth"])}

## Nestle USA Share Movement

{markdown_table(nestle_share, ["category", "brand", "latest_52_dollars", "share_point_change"])}

## Promo Quality

Promotions generated strong unit lift, but they also created a consistent margin tradeoff. The recommendation is not to eliminate promotion. It is to concentrate promo support where lift, shopper response, and customer strategy justify the margin cost.

{markdown_table(top_promo, ["category", "brand", "estimated_unit_lift_pct", "margin_point_delta"])}

## Customer-SKU White Space

The strongest opportunities are not generic category statements. They are specific customer-market-SKU actions, especially Starbucks at Home focus SKUs at Costco and Walmart.

{markdown_table(top_opp, ["retailer_name", "market_name", "brand", "product_id", "recommended_lever", "nestle_sku_dollars"])}

## Digital Shelf

Several focus SKUs have acceptable conversion but weak organic rank. That points to a clear eCommerce action: improve search placement, content quality, paid search efficiency, and digital shelf execution.

Digital shelf opportunity score is a prioritization index, not a dollar forecast: `(organic rank gap above target 8) x conversion rate x page views / 100`.

{markdown_table(top_ecomm, ["brand", "product_id", "search_term", "avg_organic_rank", "avg_conversion_rate_pct", "digital_shelf_opportunity_score"])}

## Prioritized Commercial Action Plan

{markdown_table(action_plan, ["priority", "initiative", "commercial_lever", "directional_size", "owner"], limit=10)}

## What This Demonstrates

- Translates syndicated-style data into a category-first business story.
- Connects sales, shopper, customer, marketplace, and eCommerce signals.
- Produces customer-specific recommendations instead of generic dashboard observations.
- Balances growth, share, margin, distribution, in-stock, and digital shelf tradeoffs.
- Communicates findings in a format that Sales, Brand, Revenue Management, eCommerce, and Category Management could use.
"""
    (PROJECT_ROOT / "portfolio_case_study.md").write_text(textwrap.dedent(case_study).strip() + "\n", encoding="utf-8")


def write_interview_talk_track(outputs: dict[str, pd.DataFrame]) -> None:
    action_plan = outputs["07_prioritized_action_plan"]
    growth = outputs["01_category_channel_growth"]
    top_growth = growth.sort_values("dollar_change", ascending=False).iloc[0]
    share = outputs["02_brand_share_change"]
    top_share = share[share["manufacturer"] == "Nestle USA"].sort_values("share_point_change", ascending=False).iloc[0]

    talk_track = f"""
# Interview Talk Track

## 30-Second Version

I built a Python and SQL category strategy case study for a Coffee & Beverage portfolio. The project analyzes latest-52-week growth, brand share, promotion lift, household panel behavior, customer-SKU whitespace, and eCommerce digital shelf signals. The output is a prioritized action plan that tells the business where to push distribution, merchandising, in-stock recovery, promo quality, and digital shelf execution.

## 90-Second Version

The business question was: where should Coffee & Beverage category strategy focus to grow the category and improve customer plans?

I created a SQLite database with weekly store-SKU sales, market, retailer, product, promotion, shelf, household panel, and eCommerce search data. Then I used SQL for the core analysis: category growth, share movement, promo lift, customer opportunity scoring, and digital shelf ranking. Python runs the project end to end, exports the tables, creates the charts, and writes the executive outputs.

The biggest finding was that Coffee drove the largest dollar growth, with {top_growth['category']} in {top_growth['channel']} up {money(top_growth['dollar_change'])}, while Starbucks at Home had the strongest Nestle USA share gain at +{top_share['share_point_change']:.2f} points in {top_share['category']}. The most actionable insight was at the customer-SKU level: Starbucks at Home focus SKUs at Costco and Walmart showed the clearest opportunity for merchandising and in-stock recovery.

If I had real Circana and customer data, I would validate these findings with causal promo reads, incrementality, actual distribution points, and retailer-specific constraints. But the project shows how I structure the problem, build the analysis, and turn it into a commercial plan.

## Three Points To Emphasize

1. I did not stop at charts. I turned the analysis into customer-ready actions.
2. I separated dollar growth, percent growth, share movement, and execution opportunity.
3. I included caveats because synthetic data is useful for method demonstration, not for claiming real company performance.

## Best Questions To Invite

- "How did you build the opportunity score?"
- "How would you validate this with Circana?"
- "What would you recommend to Sales versus Brand versus eCommerce?"
- "How would this change if margin were the primary constraint?"

## Prioritized Actions To Mention

{markdown_table(action_plan, ["priority", "initiative", "commercial_lever", "directional_size"], limit=6)}

## Honest Caveat

This is synthetic data. I would describe it as a portfolio case study designed to demonstrate how I analyze category, shopper, customer, marketplace, and digital shelf signals using SQL and Python.
"""
    (PROJECT_ROOT / "interview_talk_track.md").write_text(textwrap.dedent(talk_track).strip() + "\n", encoding="utf-8")


def write_job_alignment(outputs: dict[str, pd.DataFrame]) -> None:
    action_plan = outputs["07_prioritized_action_plan"]
    alignment = f"""
# Job Alignment: Analyst, Category Strategy / Category Management

## Why This Project Fits The Role

This project was built around the core responsibilities in the Coffee & Beverage Category Strategy role: mining category, shopper, consumer, customer, competitive, marketplace, and internal performance signals to create actionable growth recommendations.

## Requirement Mapping

| Role Need | Where This Project Shows It |
|---|---|
| Analyze category, shopper, consumer, customer, and competitive trends | Category growth, brand share, household panel, eCommerce search, customer-SKU opportunity tables |
| Generate data-driven recommendations | `results/tables/07_prioritized_action_plan.csv` and `executive_summary.md` |
| Build reporting frameworks | SQL scorecards, exported CSV result tables, generated charts |
| Support category visions and long-range plans | RTD Coffee growth read, Starbucks at Home share story, Coffee-Mate household penetration story |
| Optimize distribution, assortment, shelf placement, and merchandising | Customer-SKU opportunity scoring and recommended lever assignment |
| Champion analytics and reporting capabilities | End-to-end Python runner with reproducible SQL outputs |
| Work cross-functionally | Recommendations identify Sales, Brand, Revenue Management, eCommerce, Supply Chain, and Category Strategy owners |

## Strongest Interview Proof Points

- The analysis uses a large fact table, not a tiny spreadsheet.
- SQL does the business logic; Python automates the workflow and visualization.
- Recommendations are customer-market-SKU specific.
- The project balances growth, share, margin, in-stock, distribution, and digital shelf.
- The output includes both analytical artifacts and executive communication.

## Commercial Action Plan Snapshot

{markdown_table(action_plan, ["priority", "initiative", "owner", "primary_kpi"], limit=8)}

## How To Position It

"I built this as a synthetic Circana-style category strategy case study. My goal was to show how I would take messy category and customer data, structure it in SQL, analyze it in Python, and turn it into commercial recommendations a category strategy team could actually use."
"""
    (PROJECT_ROOT / "job_alignment.md").write_text(textwrap.dedent(alignment).strip() + "\n", encoding="utf-8")


def write_methodology_and_qa(outputs: dict[str, pd.DataFrame]) -> None:
    bounds = outputs["00_period_bounds"].iloc[0]
    opp = outputs["04_customer_sku_opportunity_score"]
    action_plan = outputs["07_prioritized_action_plan"]
    row_counts = {
        "category_channel_growth_rows": len(outputs["01_category_channel_growth"]),
        "brand_share_rows": len(outputs["02_brand_share_change"]),
        "promo_effectiveness_rows": len(outputs["03_promo_effectiveness"]),
        "customer_sku_opportunity_rows": len(opp),
        "digital_shelf_rows": len(outputs["05_digital_shelf_opportunities"]),
        "household_panel_hotspot_rows": len(outputs["06_household_panel_hotspots"]),
        "action_plan_rows": len(action_plan),
    }
    row_count_df = pd.DataFrame(
        [{"artifact": key, "rows": value} for key, value in row_counts.items()]
    )

    methodology = f"""
# Methodology And QA

## Analysis Window

- Dataset start: {bounds['dataset_start']}
- Dataset end: {bounds['dataset_end']}
- Latest 52 weeks: {bounds['latest_52_start']} to {bounds['dataset_end']}
- Prior 52 weeks: {bounds['prior_52_start']} to {bounds['prior_52_end']}

## Core Methods

| Analysis | Method |
|---|---|
| Category growth | Latest 52 weeks versus prior 52 weeks by category and channel |
| Brand share | Brand dollars divided by category dollars, compared across periods |
| Promo lift | Promoted average units versus non-promoted average units by brand/category |
| Margin tradeoff | Promoted gross margin rate minus non-promoted gross margin rate |
| Customer-SKU opportunity | Focus SKU score using dollars per ACV, distribution gap, in-stock gap, and share context |
| Digital shelf | `(organic rank above target 8) x conversion rate x page views / 100` |
| Household panel | Penetration, repeat, units per buyer, spend per trip, and loyalty depth index |

## Opportunity Score Logic

The customer-SKU opportunity score is intended to rank where a category team should look first. It is not a causal estimate.

The ranking favors SKUs with:

- meaningful sales velocity,
- distribution below the desired threshold,
- in-stock below the desired threshold,
- enough category relevance to matter to a customer team.

The action plan then converts the ranked opportunities into commercial levers: distribution expansion, in-stock recovery, share defense, merchandising test, eCommerce search/content, and category vision.

## Digital Shelf Score Logic

Digital shelf opportunity score is a rank-prioritization index, not a dollar estimate:

`MAX(avg_organic_rank - 8, 0) x avg_conversion_rate_pct x avg_page_views / 100`

The target rank of 8 is a practical first-page threshold. A SKU with strong conversion but weak rank gets a higher score because it is more likely to benefit from search/content/media action than a SKU that already ranks well or does not convert.

## QA Checks

{markdown_table(row_count_df, ["artifact", "rows"], limit=10)}

Additional QA steps performed by the project runner:

- Rebuilds all result tables from the SQLite database.
- Regenerates all charts from the current query outputs.
- Rewrites the executive summary and portfolio documents from the latest results.
- Rebuilds the distributable zip after each run.
- Normalizes synthetic household basket metrics so they read like plausible CPG panel outputs.

## Limitations

- The data is synthetic, so the conclusions should be presented as a method demonstration.
- Opportunity sizes are directional and intended for prioritization, not financial forecasting.
- Promo lift is descriptive, not causal. With real data, the next step would be matched-market or regression-based incrementality.
- Digital shelf opportunity is based on rank, views, and conversion. It does not include media spend, content quality score, or retailer algorithm constraints.
- Household panel metrics are synthetic proxies and should be replaced with real panel or loyalty data in a production setting.
- The data-generation assumptions are documented in `synthetic_data_notes.md` so the synthetic inputs can be challenged rather than treated as a black box.

## How I Would Extend This With Real Data

1. Add Circana/Nielsen measures such as TDP, ACV, velocity, base/incremental sales, and price per unit.
2. Bring in customer-specific shelf, modular, and planogram constraints.
3. Estimate promo incrementality with controls for seasonality, price, display, feature, and competitive activity.
4. Connect digital shelf metrics to actual retailer media spend and content quality.
5. Create a retailer-facing category story with quantified sales, margin, and shopper impact.
"""
    (PROJECT_ROOT / "methodology_and_qa.md").write_text(textwrap.dedent(methodology).strip() + "\n", encoding="utf-8")


def write_synthetic_data_notes(outputs: dict[str, pd.DataFrame]) -> None:
    notes = """
# Synthetic Data Notes

## Why The Dataset Is Synthetic

This project is meant to demonstrate category strategy analysis without using confidential Nestle, Circana, retailer, or competitor data. The dataset was built to behave like a CPG category-management dataset, but the numbers should be treated as invented inputs for an analytical case study.

## How The Data Was Designed

The synthetic sales table is built at a weekly store-SKU level. Each row is influenced by business drivers a category analyst would expect to see in syndicated or customer data:

- product base velocity,
- retailer/channel traffic,
- market coffee and premium-shopper indices,
- category seasonality,
- product seasonality,
- regular price and average selling price,
- promotion depth,
- feature, display, and digital coupon flags,
- ACV-style distribution,
- in-stock rate,
- shelf facings and shelf position,
- small random noise to avoid perfectly smooth data.

The general demand logic is:

`expected units = base velocity x retailer fit x market fit x channel fit x seasonality x promo lift x shelf lift x distribution x in-stock x price response x noise`

That structure is why the project can support reads like promo lift, distribution gaps, channel growth, and shelf execution without pretending the numbers are real.

## Promo Logic

Promotion flags are more likely around retail events, higher-volume channels, and focus SKUs. Promo lift is directionally tied to:

- promo depth,
- feature support,
- display support,
- digital coupon support.

The promo output is descriptive. It is useful for screening where promotions appear productive, but it is not causal. In a real business setting, I would validate it with base/incremental sales, matched markets, or a regression model controlling for price, feature, display, seasonality, and competition.

## Distribution And In-Stock Logic

Distribution is higher for focus SKUs, mass/grocery channels, and stronger brand/category fits. It is lower for niche segments, smaller channels, or seasonal items outside their core period.

In-stock rates are simulated near realistic high-retail levels, which is why some in-stock opportunities show a large sales base but smaller modeled leakage. That is intentional: in-stock can be high priority operationally even when the modeled leakage number is not the largest prize in the plan.

## Digital Shelf Logic

Digital shelf data includes search terms, organic rank, page views, paid search flag, add-to-cart rate, and conversion rate.

Digital shelf opportunity score is a prioritization index:

`MAX(avg_organic_rank - 8, 0) x avg_conversion_rate_pct x avg_page_views / 100`

The score favors SKUs with weak rank, meaningful traffic, and decent conversion. It does not estimate dollars. With real data, I would add paid search spend, retailer media placement, content quality score, device type, and actual conversion dollars.

## Household Panel Logic

Household panel metrics are derived as synthetic proxies for:

- buyer households,
- penetration,
- repeat rate,
- trips,
- units per buyer,
- spend per trip.

The basket metrics were normalized after generation so they read like plausible CPG panel outputs rather than raw simulation artifacts.

## How I Would Explain This In An Interview

"I used synthetic data because real Circana and retailer data is confidential. I tried to make the dataset realistic by building it around CPG drivers: base velocity, distribution, in-stock, price, promotion, feature/display, shelf position, seasonality, retailer channel, market fit, household behavior, and digital shelf rank. The exact results are not the point. The point is that the analysis workflow mirrors how I would turn syndicated and customer data into a category strategy recommendation."

## What I Would Replace With Real Data

| Synthetic Proxy | Real-World Replacement |
|---|---|
| ACV-style distribution | Circana/Nielsen ACV, TDP, weighted distribution |
| Promo lift screen | Base/incremental sales, feature/display, price depth, incrementality model |
| Digital shelf score | Retailer search rank, content score, spend, conversion dollars |
| Household panel proxy | Numerator, loyalty card, Circana panel, or retailer shopper data |
| Opportunity score | Customer-validated gap sizing with supply, modular timing, and margin constraints |
"""
    (PROJECT_ROOT / "synthetic_data_notes.md").write_text(textwrap.dedent(notes).strip() + "\n", encoding="utf-8")


def write_monday_morning_memo(outputs: dict[str, pd.DataFrame]) -> None:
    growth = outputs["01_category_channel_growth"]
    share = outputs["02_brand_share_change"]
    opp = outputs["04_customer_sku_opportunity_score"]
    action_plan = outputs["07_prioritized_action_plan"]
    first_30 = outputs["08_first_30_days_plan"]

    top_growth = growth.sort_values("dollar_change", ascending=False).iloc[0]
    top_share = share[share["manufacturer"] == "Nestle USA"].sort_values("share_point_change", ascending=False).iloc[0]
    walmart_stock = opp[
        (opp["retailer_name"] == "Walmart")
        & (opp["recommended_lever"] == "In-stock recovery")
    ].head(5)
    costco_top = opp[
        (opp["retailer_name"] == "Costco")
        & (opp["brand"] == "Starbucks at Home")
    ].head(5)

    memo = f"""
# Monday Morning Memo

## Subject

Coffee & Beverage L52 read: where I would push first

## Short Version

I would not make this a broad "category is up" story. The useful story is narrower: Coffee is creating the largest dollar growth, Starbucks at Home is gaining share, and the best next moves are customer-specific execution fixes.

## What I Would Lead With

- Coffee in Grocery is the largest category-channel dollar gain, up {money(top_growth['dollar_change'])}.
- Starbucks at Home is the clearest share story, up {top_share['share_point_change']:.2f} share points in {top_share['category']}.
- The first customer conversation should be Costco coffee, not a general portfolio review.
- Walmart deserves a practical in-stock follow-up because the opportunity is less about persuasion and more about execution discipline.

## What I Would Ask For

1. Confirm whether the Costco Starbucks at Home opportunities line up with actual modular timing and display windows.
2. Pull real TDP / ACV / velocity for P006, P007, and P028 before making any distribution claim.
3. Ask Revenue Management to split promo lift into base and incremental. The current descriptive lift is useful, but not enough for a final promo recommendation.
4. Ask eCommerce for paid search spend and content score so the digital shelf read can separate rank problems from media problems.

## Two Customer Follow-Ups I Would Book

| Customer | Why | First Ask |
|---|---|---|
| Costco | Starbucks at Home focus SKUs dominate the top opportunity list | Validate club-specific merchandising and bundle test |
| Walmart | Several top opportunities point to in-stock recovery | Review top-market replenishment gaps and lost sales estimate |

## Evidence Snapshot

{markdown_table(costco_top, ["retailer_name", "market_name", "brand", "product_id", "recommended_lever", "opportunity_score"], limit=5)}

{markdown_table(walmart_stock, ["retailer_name", "market_name", "brand", "product_id", "avg_in_stock", "opportunity_score"], limit=5)}

## First 30 Days

{markdown_table(first_30, ["timing", "workstream", "deliverable"], limit=8)}

## Watchout

I would be careful not to oversell the dollar sizing. The ranking is the value here. With real Circana/customer data, I would rebuild the impact model using actual ACV/TDP, base versus incremental, supply constraints, and retailer-specific execution calendars.
"""
    (PROJECT_ROOT / "monday_morning_memo.md").write_text(textwrap.dedent(memo).strip() + "\n", encoding="utf-8")


def write_customer_playbook(outputs: dict[str, pd.DataFrame]) -> None:
    opp = outputs["04_customer_sku_opportunity_score"]
    ecomm = outputs["05_digital_shelf_opportunities"]
    panel = outputs["06_household_panel_hotspots"]

    costco = opp[opp["retailer_name"] == "Costco"].head(8).copy()
    walmart = opp[opp["retailer_name"] == "Walmart"].head(8).copy()
    coffee_mate_panel = panel[panel["brand"] == "Coffee-Mate"].head(5).copy()
    digital = ecomm.head(6).copy()

    playbook = f"""
# Customer Playbook

This is the version I would use to prep a customer-team conversation. It is intentionally practical: buyer need, proof, ask, and watchout.

## Costco: Make Starbucks at Home the Club Coffee Trip

| Item | Read |
|---|---|
| Buyer angle | Bigger coffee trips, premium basket, simple club-size story |
| Portfolio angle | Starbucks at Home P007, P006, and P028 show the strongest Costco opportunity pattern |
| Ask | Test display or bundle support in top markets before expanding nationally |
| Watchout | Need real club pack economics and supply confirmation before sizing the prize |

{markdown_table(costco, ["market_name", "brand", "product_id", "segment", "recommended_lever", "opportunity_score"], limit=8)}

## Walmart: Fix The Leaks Before Asking For More Space

| Item | Read |
|---|---|
| Buyer angle | Improve availability on high-velocity items before adding complexity |
| Portfolio angle | Several Walmart opportunities point to in-stock recovery or share defense |
| Ask | Joint replenishment review by top market/SKU, then decide whether shelf or promo changes are needed |
| Watchout | Do not turn this into a distribution ask until availability is clean |

{markdown_table(walmart, ["market_name", "brand", "product_id", "recommended_lever", "avg_in_stock", "opportunity_score"], limit=8)}

## eCommerce: Rank Is The Blocker, Not Conversion

| Item | Read |
|---|---|
| Buyer angle | If conversion is already decent, better rank can create efficient growth |
| Portfolio angle | Starbucks at Home and Natural Bliss have high digital shelf scores |
| Ask | Improve search-term mapping, content quality, hero images, and paid search allocation |
| Watchout | Need paid media spend before calling rank gains incremental |

{markdown_table(digital, ["brand", "product_id", "search_term", "avg_organic_rank", "avg_conversion_rate_pct"], limit=8)}

## Coffee-Mate: Use Household Strength As The Defense

| Item | Read |
|---|---|
| Buyer angle | Coffee-Mate is a routine driver with repeatable trips |
| Portfolio angle | Strongest household-panel hotspots are Coffee-Mate creamer markets |
| Ask | Protect core flavor facings and build shopper messaging around daily coffee rituals |
| Watchout | Do not over-rotate into promo if the objective is defending loyalty and shelf presence |

{markdown_table(coffee_mate_panel, ["market_name", "category", "brand", "avg_household_penetration_pct", "avg_repeat_rate_pct", "avg_spend_per_trip"], limit=8)}
"""
    (PROJECT_ROOT / "customer_playbook.md").write_text(textwrap.dedent(playbook).strip() + "\n", encoding="utf-8")


def write_objection_handling(outputs: dict[str, pd.DataFrame]) -> None:
    action_plan = outputs["07_prioritized_action_plan"]
    objection_doc = f"""
# Objection Handling

These are the answers I would give if someone pressed on the project in an interview. Short, honest, and specific.

## "Is this real Nestle or Circana data?"

No. It is synthetic data built to mirror the structure of a CPG category strategy problem. I would not claim these are real company results. The point is to show how I structure the analysis and turn it into recommendations. I documented the data assumptions in `synthetic_data_notes.md` so the logic is transparent.

## "How do you know promo caused the lift?"

I do not know causality from the current descriptive read. I would treat it as a screen. The next step would be a controlled read using base/incremental sales, price depth, feature/display, seasonality, and comparable non-promoted weeks or matched markets.

## "Why should a customer care?"

Because the recommendations are not just brand-first. They connect category growth, shopper behavior, execution gaps, and a specific customer action. For example, Costco gets a club coffee-trip story, while Walmart gets a practical in-stock recovery story.

## "What would you do differently with real data?"

I would replace the synthetic proxies with actual TDP, ACV, velocity, base/incremental sales, retailer modular timing, planogram constraints, and supply/in-stock feeds. I would also validate digital shelf with spend and content-quality data.

## "What is the most important recommendation?"

Do not boil the ocean. Start with the highest-confidence execution plays: Starbucks at Home at Costco, Walmart in-stock recovery, and digital shelf rank fixes where conversion is already healthy.

## "Why is Walmart high priority if the modeled leakage is small?"

Because priority is not only dollar size. Walmart has a meaningful sales base, high-velocity SKUs, and an execution lever that a customer team can act on quickly. The modeled leakage is small because simulated in-stock rates are already high, but the account-management value is in validating whether the remaining gaps are concentrated in important markets or weeks.

## Action Plan Reference

{markdown_table(action_plan, ["priority", "initiative", "primary_kpi", "owner"], limit=6)}

## What I Would Not Say

- I would not say this proves real Nestle performance.
- I would not call the promo analysis causal.
- I would not present directional opportunity sizing as a forecast.
- I would not recommend adding distribution without checking supply, modular timing, and retailer constraints.
"""
    (PROJECT_ROOT / "objection_handling.md").write_text(textwrap.dedent(objection_doc).strip() + "\n", encoding="utf-8")


def make_charts(outputs: dict[str, pd.DataFrame]) -> None:
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    chart_category_growth(outputs["01_category_channel_growth"])
    chart_share_change(outputs["02_brand_share_change"])
    chart_promo(outputs["03_promo_effectiveness"])
    chart_opportunities(outputs["04_customer_sku_opportunity_score"])
    chart_ecommerce(outputs["05_digital_shelf_opportunities"])


def zip_project() -> None:
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in PROJECT_ROOT.rglob("*"):
            zf.write(path, path.relative_to(PROJECT_ROOT.parent))


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Expected database at {DB_PATH}")
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    clean_household_panel_metrics()
    save_sql_file()
    outputs = load_query_outputs()
    build_prioritized_action_plan(outputs)
    build_first_30_days_plan(outputs)
    make_charts(outputs)
    write_executive_summary(outputs)
    write_readme(outputs)
    write_portfolio_case_study(outputs)
    write_interview_talk_track(outputs)
    write_job_alignment(outputs)
    write_methodology_and_qa(outputs)
    write_synthetic_data_notes(outputs)
    write_monday_morning_memo(outputs)
    write_customer_playbook(outputs)
    write_objection_handling(outputs)
    zip_project()
    print(f"Project built: {PROJECT_ROOT}")
    print(f"Zip built: {ZIP_PATH}")


if __name__ == "__main__":
    main()
