# ML lifecycle reference

## Framing checklist
1. Decision and action the prediction triggers; who consumes it; latency budget.
2. Target: exact definition, horizon, label source and its delay/noise.
3. Unit of prediction and population; exclusions.
4. Metric: primary (aligned with the decision cost), guardrails (fairness slices, latency).
5. Baseline: the simplest rule a stakeholder would use today.
6. Data availability at inference time (point-in-time correctness).

## Validation schemes
| Data | Split |
|---|---|
| temporal | train on past, validate on a later window, test on the latest; rolling backtests for forecasting |
| entity-grouped | group k-fold by customer/device to avoid memorizing entities |
| imbalanced | stratified; report PR-AUC and cost-weighted metrics, not accuracy |
| small | repeated CV with variance reported; prefer simpler models |

## Feature engineering rules
- Features must be computable at inference time with the same code path (shared library or feature
  store); no target-derived features; handle missing explicitly; document units and windows.
- Categorical: target/frequency encoding only inside CV folds; high-cardinality via hashing or
  embeddings with a reason.
- Time: lags, rolling windows, calendar features; never future windows.

## Evaluation report (required sections)
```
Data version · split scheme · baseline results · model results (mean ± std across folds)
Calibration plot/summary · slice table (segments, time periods) · error analysis (top failure modes)
Cost analysis at the operating threshold · fairness/guardrail metrics · limitations · decision
```

## MLOps minimums
- Experiment tracking (params, metrics, artifacts, data version), model registry with stages,
  reproducible training pipeline (orchestrated like any pipeline), model card.
- Serving: batch scoring job or online service with input validation, timeouts, versioned
  endpoint; shadow mode before switch; canary rollout; rollback = previous model version.
- Monitoring: input drift (distribution tests), prediction drift, outcome quality when labels
  arrive, latency/errors; retraining trigger criteria documented.
- Experiments (A/B): hypothesis, metric, MDE, sample size, duration, randomization unit, stopping
  rule, analysis script committed before launch.
