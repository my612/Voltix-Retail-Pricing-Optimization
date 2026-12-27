# Voltix Electronics — Predict-then-Optimize Retail Pricing System

End-to-end demand forecasting, causal elasticity estimation, and stochastic/MILP price optimization for **150 consumer electronics SKUs** across **6 physical stores and 1 online shop** over a 4-week planning horizon (`2–29 Dec 2024`).

---

## Executive Summary

Voltix Electronics must set a single uniform retail list price per active SKU that maximizes 4-week gross profit while satisfying four hard operational constraints:
1. **Portfolio gross-margin floor** ($\ge 18.7\%$)
2. **Portfolio volume floor** ($\ge 70\%$ of trailing 4-week unit sales)
3. **Price-move guardrails** ($\pm 10\%$ around current list price, using standard retail `...49` / `...99` endings)
4. **Inventory caps** (forecast units capped by available stock per SKU)

Rather than fitting a naive cost-plus or point-estimate optimizer (which violates joint constraints in **78% of out-of-sample scenarios** due to Jensen's inequality and demand noise), this pipeline pairs a **leakage-audited, censored-demand baseline** with **causal category elasticities** from an 8-week randomized/controlled online price experiment and calibrates constraint buffers via **2,000 Monte Carlo scenarios** solved through a **Discrete Mixed-Integer Linear Program (`scipy.optimize.milp` / HiGHS)**.

| Policy | Point-Estimate Profit | Simulated Mean Profit (2,000 Draws) | Joint Constraint Reliability `P(both_ok)` | Win Rate vs. Status Quo |
|---|---:|---:|---:|---:|
| **Keep Today's Prices (Status Quo)** | EGP 19.03M | EGP 18.75M | 53.2% | — |
| **Cost-Plus (25.6% Markup)** | EGP 18.87M | EGP 18.61M | 52.1% | — |
| **Unbuffered MILP** | EGP 20.00M | EGP 19.70M | 21.6% | — |
| **Calibrated MILP (+16% Vol, +0.5pp Margin Buffer)** | **EGP 19.27M (+0.24M)** | **EGP 18.96M (+0.21M)** | **81.0%** | **90.6%** |

![Profit vs. Reliability Frontier](Outputs/figures/reliability_frontier.png)
![Simulated Profit Distribution & Price Moves](Outputs/figures/decision_summary.png)

---

## Methodology Highlights

1. **Data Audit & Strict Temporal Fencing (`14` relational tables, `~297K` pre-cutoff sales lines):**
   - Enforced a hard `as_of = 2024-12-01` cutoff (`filter_as_of_date()`) removing 1,068 post-cutoff invoices (`2–8 Dec 2024`) from training and reserving them strictly for post-hoc Week 1 monitoring.
   - Audited stockout censoring, promotional spikes, and lagged supplier cost pass-through during the `Mar–May 2024` USD/EGP devaluation (`price < cost` weeks).
2. **Demand Baseline (`27%` lower margin-weighted WAPE: `0.630` $\to$ `0.459`):**
   - Evaluated 14 one-change-at-a-time demand hypotheses (`L0`–`L13`, including global LightGBM and regularized Poisson GLM-ML with 4 stockout-imputation schemes) across rolling 4-week backtest origins.
   - Clean-window 8-week demand filtering + predecessor SKU mapping (`...N` codes), category fallback, and year-over-year seasonality outperformed global tree/GLM baselines that overfit devaluation shocks and Black Friday tails.
3. **Causal Price Elasticity (`28%` lower hold-out Poisson deviance: `759.4` $\to$ `547.8`):**
   - Estimated category-level log-price elasticities via a **Poisson GLM** on an 8-week online price experiment (`log(store_units + 1)` offline control offset + SKU fixed effects), outperforming pooled, raw per-SKU, Empirical-Bayes shrunk, and `log1p` OLS models on held-out experiment weeks 7–8.
4. **Discrete MILP + Monte Carlo Buffer Calibration & Production Monitoring:**
   - Formulated exact price-grid selection over discrete psychological price points within $\pm 10\%$ as a binary MILP.
   - Swept volume and margin safety buffers across 2,000 correlated demand + elasticity draws to reach **$\ge 80\%$ joint reliability**, backed by an `8/8 PASS` automated test suite, PSI drift checks, shadow-price analysis, and a weekly operational runbook.

![Rolling Backtest Comparison](Outputs/figures/backtest_comparison.png)

---

## Repository Structure

| Path | Description |
|---|---|
| `Voltix_Pricing_Final.ipynb` | Executed end-to-end notebook covering problem framing, data/FX audit, rolling backtests, causal Poisson GLM, MILP + Monte Carlo frontier, sensitivity analysis, and `8/8 PASS` verification suite. |
| `Outputs/price_list_dec2024.csv` | Final recommended uniform list prices for all **150 active SKUs** (`2–29 Dec 2024`). |
| `Outputs/experiment_log.csv` | Complete 23-row one-change-at-a-time experiment log (`L0`–`L13` and `E0`–`E6`). |
| `Outputs/figures/` | Diagnostic, backtest, reliability frontier, decision summary, and sensitivity plots. |
| `External/` | Daily `USD/EGP` exchange-rate series (`usd_egp_daily.csv`) and fetcher (`scrape_usd_egp.py`). |
| `Data/Case8_Voltix/` | Raw relational CSV tables (`14` tables) consumed unmodified by the pipeline. |

---

## Reproducing From Scratch

Requires **Python 3.11+**:

```bash
python -m pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace Voltix_Pricing_Final.ipynb --ExecutePreprocessor.timeout=1200
```

Runs top-to-bottom deterministically (`SEED = 42`) without modifying any raw file in `Data/Case8_Voltix/`.
