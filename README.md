# Nestle Coffee & Beverage Category Strategy Project

This is a Coffee & Beverage category strategy portfolio case study for CPG commercial analytics and category management. The analysis, SQL queries, and visualizations were built using Python, SQL (SQLite), and Excel. The dataset is synthetic and is not actual Circana, retailer, Nestle, or competitor data.

**Metric review note:** The updated SQL and runner on this branch have not been used to regenerate the checked-in workbook, charts, or exports. Those artifacts may still show prior scores and claims. Rerun the project and validate the outputs before relying on them. Opportunity scores and thresholds are heuristic; promotional comparisons are observational, and household panel metrics are synthetic proxies.

## Start Here

1. `portfolio_case_study.md` - polished project narrative.
2. `executive_summary.md` - concise results summary.
3. `methodology_and_qa.md` - analysis logic, quality checks, and caveats.
4. `synthetic_data_notes.md` - how the synthetic data was designed.
5. `customer_playbook.md` - retailer-specific commercial moves.
6. `results/excel/category_strategy_stakeholder_workbook.xlsx` - manually built stakeholder Excel workbook with dashboard, linked analysis tabs, formulas, native charts, dropdowns, and data appendix.
7. `results/tables/07_prioritized_action_plan.csv` - recommended business actions.

## Visual Preview

![Latest 52 Weeks vs Prior 52 Weeks by Category and Channel](results/charts/01_category_channel_growth.png)

![Nestle USA Share Point Change by Brand](results/charts/02_nestle_brand_share_change.png)

![Top Customer-SKU Opportunity Scores](results/charts/04_customer_sku_opportunity_score.png)

## Excel Workbook

The stakeholder-ready Excel workbook is here: `results/excel/category_strategy_stakeholder_workbook.xlsx`.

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
- `results/excel/category_strategy_stakeholder_workbook.xlsx` - manually built stakeholder workbook that complements the automated SQL/Python analysis.
- `executive_summary.md` - Business summary and recommendations.
- `portfolio_case_study.md` - business case study format.
- `methodology_and_qa.md` - analysis logic, quality checks, and caveats.
- `customer_playbook.md` - customer-facing action framing.
- `synthetic_data_notes.md` - how the synthetic dataset was structured and stress-tested.

## Run It

From the project folder:

```bash
python python/run_category_strategy_project.py
```

This regenerates the SQLite-backed CSV outputs, chart PNGs, and project zip. The markdown files and Excel workbook are maintained separately as stakeholder-facing deliverables.

Dataset window: 2024-01-01 to 2026-06-29.
