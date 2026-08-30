# Sprint 7 Experiment Analysis Validation

## Summary

Sprint 7 evaluates the synthetic LinguaFlow paywall experiment and produces a product recommendation.

The sprint includes:

- dbt experiment models and tests;
- a reproducible Jupyter notebook;
- statistical tests and confidence intervals;
- a Power BI experiment dashboard;
- a rollout recommendation.

All project data is synthetic.

## Experiment definition

| Property | Definition |
| --- | --- |
| Experiment ID | `paywall_v2_q2_2026` |
| Period | April 1 to June 30, 2026 |
| Assignment unit | One user per experiment |
| Analysis | Intention-to-treat |
| Primary metric | Trial start within 7 days |
| Secondary metrics | Paid conversion and net revenue per user within 30 days |
| Guardrails | D7 retention, crash-free rate, cancellation rate, refund rate |

## Analysis grain

The user-level dataset contains one row per:

```text
experiment_id + user_id
```

Every assigned user remains in the analysis, including users who produced no conversion event.

## Data-quality validation

| Check | Result |
| --- | ---: |
| Dataset rows | 8,309 |
| Distinct users | 8,309 |
| Control users | 4,155 |
| Treatment users | 4,154 |
| Duplicate experiment-user rows | 0 |
| Missing required values | 0 |
| Columns | 14 |

The one-user difference between variants is consistent with the expected 50/50 assignment. No sample-ratio mismatch was detected.

## Statistical methods

Binary metrics were compared using differences in proportions, 95% confidence intervals, and two-sided p-values.

Revenue per assigned user was evaluated using bootstrap resampling.

A result is statistically significant when:

```text
p-value < 0.05
```

## Primary and secondary results

| Metric | Control | Treatment | Difference | 95% confidence interval | p-value | Result |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Trial start within 7 days | 21.30% | 24.89% | +3.59 pp | +1.78 to +5.40 pp | 0.000103 | Significant |
| Paid conversion within 30 days | 12.35% | 12.98% | +0.63 pp | -0.80 to +2.06 pp | 0.3887 | Inconclusive |
| Net revenue per user within 30 days | $2.44 | $2.53 | +$0.09 | -$0.33 to +$0.51 | 0.6833 | Inconclusive |

Treatment significantly increased trial starts. Paid conversion and revenue improvements were not statistically conclusive.

## Trial-to-paid diagnostic

| Control | Treatment | Difference | p-value |
| ---: | ---: | ---: | ---: |
| 57.97% | 52.13% | -5.84 pp | 0.0104 |

Treatment generated more trial users, but a smaller percentage became paid users.

This is a diagnostic metric because its denominator includes only users who started a trial after assignment.

## Guardrails

| Metric | Control | Treatment | Difference | p-value |
| --- | ---: | ---: | ---: | ---: |
| D7 retention | 11.72% | 12.47% | +0.75 pp | 0.2951 |
| Crash-free user rate | 93.89% | 93.36% | -0.53 pp | 0.3219 |
| Cancellation rate among paid users | 9.36% | 9.28% | -0.08 pp | 0.9643 |
| Refund rate among paid users | 4.68% | 3.53% | -1.15 pp | 0.3450 |

No statistically significant guardrail harm was detected. Inconclusive results do not prove that the variants are identical.

## Recommendation

```text
ITERATE — keep control as the default
```

Treatment should not be released broadly yet because:

1. Trial starts improved significantly.
2. Paid conversion did not improve significantly.
3. Revenue per user did not improve significantly.
4. Trial-to-paid conversion decreased significantly.
5. No significant guardrail harm was detected, but small risks remain possible.

The team should investigate the lower trial-to-paid conversion, improve the treatment, and run another experiment.

## Reproducible notebook

The analysis is stored in:

```text
notebooks/experiment_analysis.ipynb
```

The notebook executed from top to bottom:

| Check | Result |
| --- | ---: |
| Executed code cells | 8 |
| Execution errors | 0 |
| Dataset rows | 8,309 |
| Duplicate users | 0 |
| Missing required values | 0 |

## Power BI dashboard

The dashboard is stored in:

```text
dashboards/LinguaFlow_Experiment_Dashboard.pbix
```

It contains:

- assigned-user count;
- experiment metrics and guardrails;
- four control-versus-treatment charts;
- platform, country, and acquisition-channel filters;
- the experiment recommendation;
- a decision summary.

The dashboard values were reconciled with the notebook. All charts use the consistent order `control → treatment`.

## Main Sprint 7 files

- `models/analytics/fct_experiment_user_outcomes.sql`
- `models/analytics/mart_experiment_results.sql`
- `models/analytics/_analytics_models.yml`
- `dbt_tests/no_duplicate_experiment_user_outcomes.sql`
- `dbt_tests/no_duplicate_experiment_results.sql`
- `notebooks/experiment_analysis.ipynb`
- `dashboards/LinguaFlow_Experiment_Dashboard.pbix`
- `requirements.txt`
- `docs/sprint_7_validation.md`

## Final technical validation

| Check | Result |
| --- | ---: |
| Python tests | 42 passed |
| Project YAML files parsed | 6 |
| dbt project parse | Successful |
| Executed notebook code cells | 8 |
| Notebook execution errors | 0 |
| Export rows | 8,309 |
| Distinct exported users | 8,309 |
| Duplicate experiment-user rows | 0 |

The notebook execution produced only non-blocking local Jupyter transport warnings. The dbt parse produced a non-blocking Windows console-encoding warning caused by the Cyrillic workspace path; the parse result itself was successful.

## Limitations

- The project uses synthetic data.
- Outcomes are limited to the defined observation windows.
- No minimum detectable effect was defined.
- No formal non-inferiority margins were defined for guardrails.
- Segment filters are exploratory.
- Longer-term subscription effects are not included.

## Conclusion

Sprint 7 demonstrates a complete experiment analytics workflow: data validation, randomization checks, metric calculation, statistical testing, guardrail evaluation, visualization, and product decision-making.

Treatment improved trial starts but did not provide reliable evidence of better paid conversion or revenue. The validated decision is to keep control and iterate on treatment.
