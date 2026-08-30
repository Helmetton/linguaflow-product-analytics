# Sprint 8 Portfolio Validation

## Summary

Sprint 8 converts the completed LinguaFlow technical project into a portfolio-ready case study and interview walkthrough.

The sprint focuses on communication, architecture, navigation, reproducibility, and the ability to explain analytical decisions.

All project data and findings are synthetic.

## Portfolio gaps addressed

The repository audit identified three missing portfolio components:

1. no single end-to-end architecture overview;
2. no interview-ready narrative connecting technical work to business decisions;
3. no concise answer to the original business question near the top of the README.

Sprint 8 addresses all three gaps.

## Architecture documentation

The new architecture document is stored at:

```text
docs/architecture.md
```

It documents:

- the end-to-end Mermaid data-flow diagram;
- business-definition, generation, storage, staging, analytics, notebook, and dashboard layers;
- the grain and identifier of each raw table;
- the purpose of the staging and analytics models;
- the multi-layer quality strategy;
- reproducibility controls;
- stakeholder outputs and supported decisions.

The architecture clearly separates raw, staging, analytics, statistical-analysis, and presentation responsibilities.

## Portfolio walkthrough

The interview walkthrough is stored at:

```text
docs/portfolio_walkthrough.md
```

It includes:

- a 30-second project summary;
- a 5–7 minute interview structure;
- the business problem and stakeholder decisions;
- the data architecture and quality approach;
- important metric and denominator decisions;
- engagement, onboarding, retention, reliability, subscription, and experiment findings;
- the answer to the primary business question;
- limitations and next steps;
- common interview questions and suggested explanations;
- a transparent description of AI assistance.

## README improvements

The README now begins with:

- a portfolio-evidence overview;
- the key business conclusion;
- direct navigation to architecture, walkthrough, notebook, dashboard, requirements, metrics, and data contracts;
- an updated Sprint 8 completion status;
- a documented decision to defer the optional churn model.

The technical quick start, dbt workflow, validated product findings, and experiment findings remain available for deeper review.

## Answer to the business question

The portfolio narrative now states the evidence-based answer:

1. weak retention is the broadest constraint;
2. onboarding and activation create additional early loss;
3. acquisition quality varies by channel;
4. Android 3.3.0 requires reliability investigation;
5. the tested paywall is not a complete solution;
6. paid-user churn remains high.

The recommended priorities are retention, Android reliability, onboarding investigation, and paywall iteration.

These findings are presented as synthetic and, where applicable, descriptive rather than causal.

## Optional churn-model decision

The optional machine-learning extension is deferred.

A churn model should be added only after defining:

- the business action triggered by a prediction;
- the eligible prediction population;
- the target outcome;
- a leakage-safe prediction timestamp;
- the intervention and evaluation plan.

This prevents adding machine learning only for appearance without a defensible decision use case.

## Validation results

| Check | Result |
| --- | ---: |
| Python tests | 42 passed |
| Missing local Markdown links | 0 |
| Escaped Markdown headings or bullets | 0 |
| Git whitespace errors | 0 |
| Architecture document created | Yes |
| Interview walkthrough created | Yes |
| README portfolio navigation added | Yes |
| Synthetic-data disclosure preserved | Yes |

The final Python test command was:

```powershell
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider --basetemp .\.pytest_tmp\sprint8-final-20260830
```

Result:

```text
42 passed in 8.23s
```

## Main Sprint 8 files

- `README.md`;
- `docs/architecture.md`;
- `docs/portfolio_walkthrough.md`;
- `docs/sprint_8_validation.md`.

## Conclusion

The core LinguaFlow portfolio package is complete.

The repository now demonstrates:

- business framing;
- reproducible synthetic data generation;
- BigQuery and dbt transformation design;
- automated validation;
- product, retention, reliability, subscription, and experiment analysis;
- statistical decision-making;
- Power BI communication;
- architecture documentation;
- an interview-ready case-study narrative.

The optional churn model remains a future extension rather than a requirement for the completed core portfolio.
