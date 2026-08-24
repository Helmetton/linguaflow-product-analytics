# First Steps

## What has already been created

- business requirements and the decisions the analysis must support;
- data contracts for all planned tables;
- a product metrics dictionary;
- the generator configuration;
- the Python user generator;
- the Python events and sessions generator;
- automated tests;
- validation of the generated user and event CSV files.

## What to understand before the next stage

Open `config/generator_config.yaml` and answer these questions:

1. How many users are generated?
2. What date range is covered?
3. What does `seed: 42` do?
4. Why is Apple Search Ads unavailable on Android?
5. Why is `campaign_id` null for organic users?

Then open `docs/data_contract.md` and identify the grain of `users`.

## Commands

After creating and activating the virtual environment:

```bash
python -m pip install -r requirements.txt
python -m pytest
python -m src.generate_users --config config/generator_config.yaml --output data/raw/users.csv
python -m src.validate_users --users data/raw/users.csv --config config/generator_config.yaml
```

## First Git commit

After configuring your Git name and email:

```bash
git init
git add .
git status
git commit -m "Initialize LinguaFlow analytics project"
```

Before committing, inspect `git status` and confirm that the generated
`data/raw/users.csv` file is not included. It is intentionally excluded through
`.gitignore`.

## Sprint 2 review

Open `docs/event_taxonomy.md` and answer these questions:

1. Why does `app_open` not count as meaningful activity?
2. What is the grain of the `events` table?
3. Why do we store both `event_timestamp_utc` and `ingested_at_utc`?
4. How can an analyst detect a duplicate event?
5. Why must `lesson_started` exist before `lesson_completed`?

Then review `docs/sprint_2_validation.md` and identify which result proves that
Android version `3.3.0` has a technical problem.

## Next learning stage

Design the subscription lifecycle and generate trials, charges, renewals,
cancellations, and refunds before building marketing and experiment tables.
