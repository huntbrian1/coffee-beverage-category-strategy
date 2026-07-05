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
