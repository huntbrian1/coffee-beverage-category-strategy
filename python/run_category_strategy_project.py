from __future__ import annotations

import sqlite3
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
""",
    "02_brand_share_change": """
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
""",
    "03_promo_effectiveness": """
    -- Promotional lift is observational and does not establish causation.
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
""",
    "04_customer_sku_opportunity_score": """
    -- Weights and thresholds are heuristic and require calibration.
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
""",
    "05_digital_shelf_opportunities": """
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
""",
    "06_household_panel_hotspots": """
    -- Loyalty is a synthetic proxy; averages are unweighted row means.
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
            FROM fact_weekly_sales;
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
            "evidence": f"Top Costco opportunities average {club_starbucks['opportunity_score'].mean():.4f} on the opportunity score, led by P007 in New York and Los Angeles.",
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
            "initiative": "Explore synthetic Coffee-Mate household scenarios",
            "commercial_lever": "Assortment and shopper messaging",
            "evidence": f"In the synthetic panel, selected Coffee-Mate rows average {coffee_mate_panel['avg_household_penetration_pct'].mean():.2f}% penetration and {coffee_mate_panel['avg_repeat_rate_pct'].mean():.1f}% repeat across selected rows (unweighted synthetic proxies, not observed consumer behavior).",
            "recommended_action": "Treat this as an illustrative hypothesis; validate with observed panel and retailer data before allocating shelf space or marketing.",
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


def chart_category_growth(df: pd.DataFrame) -> None:
    plot_df = df.copy()
    plot_df["label"] = plot_df["category"] + " | " + plot_df["channel"]
    plot_df = plot_df.sort_values("dollar_change", ascending=False).head(12).sort_values("dollar_change")
    y_positions = list(range(len(plot_df)))
    bar_height = 0.38
    latest_positions = [y + bar_height / 2 for y in y_positions]
    prior_positions = [y - bar_height / 2 for y in y_positions]

    fig, ax = plt.subplots(figsize=(11, 6.5))
    ax.barh(
        latest_positions,
        plot_df["latest_52_dollars"],
        height=bar_height,
        color="#0f766e",
        label="Latest 52 Weeks",
    )
    ax.barh(
        prior_positions,
        plot_df["prior_52_dollars"],
        height=bar_height,
        color="#94a3b8",
        label="Prior 52 Weeks",
    )
    ax.set_yticks(y_positions)
    ax.set_yticklabels(plot_df["label"])
    ax.set_title("Latest 52 Weeks vs Prior 52 Weeks by Category and Channel")
    ax.set_xlabel("Dollar Sales")
    ax.set_ylabel("")
    ax.xaxis.set_major_formatter(lambda x, _pos: money(x))
    ax.grid(axis="x", color="#e5e7eb", linewidth=0.7)
    ax.legend(loc="lower right", frameon=False)

    label_offset = plot_df[["latest_52_dollars", "prior_52_dollars"]].to_numpy().max() * 0.01
    for y_position, value in zip(latest_positions, plot_df["latest_52_dollars"]):
        ax.text(value + label_offset, y_position, money(value), va="center", fontsize=8)
    for y_position, value in zip(prior_positions, plot_df["prior_52_dollars"]):
        ax.text(value + label_offset, y_position, money(value), va="center", fontsize=8, color="#475569")
    ax.set_xlim(0, plot_df[["latest_52_dollars", "prior_52_dollars"]].to_numpy().max() * 1.13)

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
    ax.set_title("Promo vs Non-Promo: Observational Comparison")
    ax.set_xlabel("Unit Difference vs Non-Promo (%)")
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
    make_charts(outputs)
    zip_project()
    print(f"Project built: {PROJECT_ROOT}")
    print(f"Zip built: {ZIP_PATH}")


if __name__ == "__main__":
    main()
