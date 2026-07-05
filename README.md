# Nestle Coffee & Beverage Category Strategy Project

This is a Coffee & Beverage category strategy portfolio case study for CPG commercial analytics and category management. It uses only Python and SQL: SQLite for analysis queries, and Python for running the project, exporting tables, and creating charts.

The data is synthetic and shareable. It is not actual Circana, retailer, Nestle, or competitor data.

## Start Here

1. `portfolio_case_study.md` - polished project narrative.
2. `executive_summary.md` - concise results summary.
3. `methodology_and_qa.md` - analysis logic, quality checks, and caveats.
4. `synthetic_data_notes.md` - how the synthetic data was designed.
5. `customer_playbook.md` - retailer-specific commercial moves.
6. `stakeholder_recommendations.md` - stakeholder next-step recommendations.
7. `results/excel/category_strategy_stakeholder_workbook.xlsx` - manually built stakeholder Excel workbook with dashboard, linked analysis tabs, formulas, native charts, dropdowns, and data appendix.
8. `results/tables/07_prioritized_action_plan.csv` - recommended business actions.
9. `results/excel/category_strategy_action_plan.xlsx` - smaller manually maintained Excel action-plan artifact.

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
- `methodology_and_qa.md` - analysis logic, quality checks, and caveats.
- `stakeholder_recommendations.md` - stakeholder recommendations and first actions.
- `customer_playbook.md` - customer-facing action framing.
- `synthetic_data_notes.md` - how the synthetic dataset was structured and stress-tested.

## Run It

From the project folder:

```bash
python python/run_category_strategy_project.py
```

This regenerates the SQLite-backed CSV outputs, chart PNGs, markdown readouts, and project zip. It does not create, modify, or overwrite the Excel workbooks in `results/excel/`; those files are standalone stakeholder deliverables.

Dataset window: 2024-01-01 to 2026-06-29.
