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

Total Coffee & Beverage sales grew from $8.08M to $8.36M, up 3.4% versus the prior 52 weeks. Coffee created the largest dollar growth, RTD Coffee delivered the fastest growth rate, and Starbucks at Home led Nestle USA share gains.

## Category Growth

| category | latest_52_dollars | dollar_change | growth |
| --- | --- | --- | --- |
| Coffee | $4.39M | $125.8K | 2.9% |
| Creamer | $2.93M | $98.1K | 3.5% |
| RTD Coffee | $523.7K | $39.4K | 8.1% |
| Powdered Beverage | $511.0K | $10.1K | 2.0% |

## Nestle USA Share Movement

| category | brand | latest_52_dollars | share_point_change |
| --- | --- | --- | --- |
| Coffee | Starbucks at Home | $2.00M | 1.19 pts |
| RTD Coffee | Starbucks at Home | $259.6K | 1.14 pts |
| Powdered Beverage | Nesquik | $265.7K | 0.30 pts |
| Creamer | Natural Bliss | $663.2K | 0.24 pts |
| Creamer | Coffee-Mate | $1.23M | 0.08 pts |
| Coffee | Nescafe | $573.1K | -0.12 pts |
| Coffee | Seattle's Best | $269.3K | -0.20 pts |

## Promo Quality

Promotions generated strong unit lift, but they also created a consistent margin tradeoff. The recommendation is not to eliminate promotion. It is to concentrate promo support where lift, shopper response, and customer strategy justify the margin cost.

| category | brand | estimated_unit_lift_pct | margin_point_delta |
| --- | --- | --- | --- |
| Coffee | Nescafe | 193.1% | -3.56 pts |
| Creamer | Coffee-Mate | 188.8% | -3.23 pts |
| Coffee | Seattle's Best | 175.2% | -3.40 pts |
| Powdered Beverage | Nesquik | 174.4% | -3.40 pts |
| Creamer | Natural Bliss | 161.0% | -3.40 pts |
| RTD Coffee | Starbucks at Home | 157.8% | -3.39 pts |
| Coffee | Starbucks at Home | 154.8% | -3.40 pts |

## Customer-SKU White Space

The strongest opportunities are not generic category statements. They are specific customer-market-SKU actions, especially Starbucks at Home focus SKUs at Costco and Walmart.

| retailer_name | market_name | brand | product_id | recommended_lever | nestle_sku_dollars |
| --- | --- | --- | --- | --- | --- |
| Costco | New York | Starbucks at Home | P007 | Merchandising test | $19.6K |
| Costco | Los Angeles | Starbucks at Home | P007 | Merchandising test | $19.0K |
| Costco | Seattle | Starbucks at Home | P007 | Merchandising test | $17.7K |
| Costco | Chicago | Starbucks at Home | P007 | Merchandising test | $15.9K |
| Walmart | Seattle | Starbucks at Home | P007 | In-stock recovery | $14.3K |
| Costco | Boston | Starbucks at Home | P007 | Merchandising test | $16.0K |
| Costco | Minneapolis | Starbucks at Home | P007 | Merchandising test | $16.3K |
| Walmart | Los Angeles | Starbucks at Home | P007 | Merchandising test | $16.4K |

## Digital Shelf

Several focus SKUs have acceptable conversion but weak organic rank. That points to a clear eCommerce action: improve search placement, content quality, paid search efficiency, and digital shelf execution.

Digital shelf opportunity score is a prioritization index, not a dollar forecast: `(organic rank gap above target 8) x conversion rate x page views / 100`.

| brand | product_id | search_term | avg_organic_rank | avg_conversion_rate_pct | digital_shelf_opportunity_score |
| --- | --- | --- | --- | --- | --- |
| Starbucks at Home | P007 | instant coffee | 15.54 | 4.86 | 92.4 |
| Starbucks at Home | P007 | coffee pods | 16.02 | 4.52 | 88.16 |
| Starbucks at Home | P007 | ground coffee | 16.21 | 4.33 | 86.33 |
| Starbucks at Home | P006 | coffee pods | 16.25 | 4.85 | 84.44 |
| Starbucks at Home | P006 | instant coffee | 16.13 | 4.97 | 74.75 |
| Natural Bliss | P004 | coffee creamer | 16.1 | 4.64 | 67.0 |
| Nescafe | P009 | instant coffee | 15.19 | 4.92 | 61.86 |
| Starbucks at Home | P006 | ground coffee | 13.6 | 4.83 | 61.73 |

## Prioritized Commercial Action Plan

| priority | initiative | commercial_lever | directional_size | owner |
| --- | --- | --- | --- | --- |
| 1 | Win club coffee trips with Starbucks at Home focus SKUs | Merchandising test | $19.5K | Category Strategy + Sales + Revenue Management |
| 2 | Recover Walmart leakage from in-stock gaps | In-stock recovery | $79.8K sales base / $1.0K modeled leakage | Sales + Supply Chain + Category Management |
| 3 | Fix digital shelf rank where conversion is already strong | eCommerce search and content | Index 617 | eCommerce + Brand + Category Strategy |
| 4 | Use Coffee-Mate household strength to defend creamer leadership | Assortment and shopper messaging | $4.4K | Category Strategy + Brand + Shopper Insights |
| 5 | Defend Nescafe and Seattle's Best share without over-discounting | Share defense and promo quality | 0.32 pts at risk | Revenue Management + Category Strategy + Sales |
| 6 | Treat RTD Coffee as the high-growth test bed | Category vision and channel test | $39.4K | Category Strategy + Brand + Customer Teams |

## What This Demonstrates

- Translates syndicated-style data into a category-first business story.
- Connects sales, shopper, customer, marketplace, and eCommerce signals.
- Produces customer-specific recommendations instead of generic dashboard observations.
- Balances growth, share, margin, distribution, in-stock, and digital shelf tradeoffs.
- Communicates findings in a format that Sales, Brand, Revenue Management, eCommerce, and Category Management could use.
