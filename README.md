# Voltix Electronics: Retail Pricing Optimization

End-to-end demand forecasting, causal price elasticity modeling, and MILP price optimization for 150 electronics SKUs across 6 physical stores and 1 online shop in Egypt (4-week planning window: Dec 2 to Dec 29, 2024).

## Problem

Set one uniform retail list price per active product across all stores and the online shop to maximize 4-week gross profit under four hard constraints:
- Portfolio gross margin at least 18.7%
- Portfolio unit volume at least 70% of the last 4 weeks
- Price changes capped within +/- 10% of current prices (using standard `.49` / `.99` retail endings)
- Forecast sales capped by available inventory per SKU

Optimizing directly on point forecasts looks great on paper (EGP 20.00M), but fails the margin or volume floor in 78% of simulated demand scenarios because of demand noise and stockout caps. To fix that, we calibrated safety buffers across 2,000 Monte Carlo draws before solving the discrete MILP (`scipy.optimize.milp`).

## Results

| Policy | Model Profit | Sim. Mean Profit (2,000 Draws) | Joint Floor Reliability | Win Rate vs. Status Quo |
|---|---:|---:|---:|---:|
| Keep Today's Prices (Status Quo) | EGP 19.03M | EGP 18.75M | 53.2% | N/A |
| Cost-Plus (25.6% Markup) | EGP 18.87M | EGP 18.61M | 52.1% | N/A |
| Unbuffered MILP | EGP 20.00M | EGP 19.70M | 21.6% | N/A |
| **Buffered MILP (+16% Vol, +0.5pp Margin)** | **EGP 19.27M (+0.24M)** | **EGP 18.96M (+0.21M)** | **81.0%** | **90.6%** |

![Profit vs. Reliability Frontier](Outputs/figures/reliability_frontier.png)
![Simulated Profit Distribution & Price Moves](Outputs/figures/decision_summary.png)

## How It Works

1. **Data audit and leakage cutoff (`14` tables, `297K` sales lines):**
   The decision date is Dec 1, 2024, while the database dump ran through Dec 8. All post-cutoff rows (1,068 invoices) are stripped on load and only used once at the very end as a Week 1 check. We also audited stockout censoring, promo spikes, and lagged supplier cost updates during the Mar-May 2024 USD/EGP devaluation (`price < cost` weeks).
2. **Demand baseline (`27%` lower margin-weighted WAPE, `0.630` to `0.459`):**
   Tested 14 one-change-at-a-time runs (`L0` to `L13`) on rolling 4-week backtests, including global LightGBM and regularized Poisson GLM models with 4 stockout-imputation methods. Filtering to an 8-week clean in-stock window with predecessor SKU mapping, category fallbacks, and YoY seasonality beat the global ML models, which overfit the 2024 FX shock and Black Friday spikes.
3. **Causal price elasticities (`28%` lower hold-out deviance, `759.4` to `547.8`):**
   Fit a category-level Poisson GLM on an 8-week online price experiment using `log(store_units + 1)` as an offline control offset plus SKU fixed effects. Tested against pooled, per-SKU, Empirical-Bayes shrunk, and `log1p` OLS alternatives on held-out weeks 7 and 8.
4. **Discrete MILP and stress testing:**
   Built a discrete grid of allowed retail prices per SKU, swept volume and margin buffers over 2,000 correlated demand and elasticity draws to clear 80% reliability on both floors, and verified everything with an 8/8 automated test suite, PSI drift checks, and sensitivity sweeps.

![Rolling Backtest Comparison](Outputs/figures/backtest_comparison.png)

## Repo Layout

- `Voltix_Pricing_Final.ipynb`: Full executed notebook (data audit, backtests, Poisson GLM, MILP + Monte Carlo frontier, sensitivity analysis, and 8/8 test suite).
- `Outputs/price_list_dec2024.csv`: Final recommended list prices for all 150 active SKUs.
- `Outputs/experiment_log.csv`: 23-row one-change-at-a-time experiment log (`L0` to `L13`, `E0` to `E6`).
- `Outputs/figures/`: Diagnostic, backtest, frontier, decision, and sensitivity plots.
- `External/`: Daily USD/EGP series (`usd_egp_daily.csv`) and scraper (`scrape_usd_egp.py`).
- `Data/Case8_Voltix/`: Raw CSV tables used unmodified by the notebook.

## Running It

Requires Python 3.11+:

```bash
python -m pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace Voltix_Pricing_Final.ipynb --ExecutePreprocessor.timeout=1200
```

Runs top to bottom deterministically (`SEED = 42`) without modifying any raw CSVs.
