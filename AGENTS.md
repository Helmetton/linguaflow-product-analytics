# Instructions for AI coding agents

## Project goal

Build a reproducible product analytics portfolio project for the fictional LinguaFlow mobile subscription app.

## Source-of-truth files

- Business plan: `PROJECT_PLAN.md`
- Data definitions: `docs/data_contract.md`
- Metric definitions: `docs/metrics_dictionary.md`
- Generator parameters: `config/generator_config.yaml`

## Engineering rules

- Use English for documentation, code comments, identifiers, dashboard labels,
  commit messages, and user-facing project content.
- Do not present synthetic data as real company data.
- Do not change a table's grain without updating the data contract.
- Keep all timestamps in UTC.
- Make generation deterministic through an explicit random seed.
- Prefer small, testable functions over one large generator function.
- Generated raw files must not be committed to Git.
- Add or update tests with every material generator change.
- Do not silently redefine business metrics.

## Completion criteria

Before marking a task complete:

1. run `python -m pytest`;
2. run the relevant generator command;
3. report row counts and validation results;
4. review the diff for unintended schema or metric changes;
5. update documentation when behaviour changes.
