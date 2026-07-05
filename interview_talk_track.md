# Interview Talk Track

## 30-Second Version

I built a Python and SQL category strategy case study for a Coffee & Beverage portfolio. The project analyzes latest-52-week growth, brand share, promotion lift, household panel behavior, customer-SKU whitespace, and eCommerce digital shelf signals. The output is a prioritized action plan that tells the business where to push distribution, merchandising, in-stock recovery, promo quality, and digital shelf execution.

## 90-Second Version

The business question was: where should Coffee & Beverage category strategy focus to grow the category and improve customer plans?

I created a SQLite database with weekly store-SKU sales, market, retailer, product, promotion, shelf, household panel, and eCommerce search data. Then I used SQL for the core analysis: category growth, share movement, promo lift, customer opportunity scoring, and digital shelf ranking. Python runs the project end to end, exports the tables, creates the charts, and writes the executive outputs.

The biggest finding was that Coffee drove the largest dollar growth, with Coffee in Grocery up $52.7K, while Starbucks at Home had the strongest Nestle USA share gain at +1.19 points in Coffee. The most actionable insight was at the customer-SKU level: Starbucks at Home focus SKUs at Costco and Walmart showed the clearest opportunity for merchandising and in-stock recovery.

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

| priority | initiative | commercial_lever | directional_size |
| --- | --- | --- | --- |
| 1 | Win club coffee trips with Starbucks at Home focus SKUs | Merchandising test | $19.5K |
| 2 | Recover Walmart leakage from in-stock gaps | In-stock recovery | $79.8K sales base / $1.0K modeled leakage |
| 3 | Fix digital shelf rank where conversion is already strong | eCommerce search and content | Index 617 |
| 4 | Use Coffee-Mate household strength to defend creamer leadership | Assortment and shopper messaging | $4.4K |
| 5 | Defend Nescafe and Seattle's Best share without over-discounting | Share defense and promo quality | 0.32 pts at risk |
| 6 | Treat RTD Coffee as the high-growth test bed | Category vision and channel test | $39.4K |

## Honest Caveat

This is synthetic data. I would describe it as a portfolio case study designed to demonstrate how I analyze category, shopper, customer, marketplace, and digital shelf signals using SQL and Python.
