# Methodology And QA

## Analysis Window

- Dataset start: 2024-01-01
- Dataset end: 2026-06-29
- Latest 52 weeks: 2025-07-07 to 2026-06-29
- Prior 52 weeks: 2024-07-08 to 2025-06-30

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

| artifact | rows |
| --- | --- |
| category_channel_growth_rows | 20 |
| brand_share_rows | 17 |
| promo_effectiveness_rows | 17 |
| customer_sku_opportunity_rows | 1150 |
| digital_shelf_rows | 36 |
| household_panel_hotspot_rows | 50 |
| action_plan_rows | 6 |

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
