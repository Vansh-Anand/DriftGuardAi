# RCA Bootstrap Strategy

DriftGuard's Root Cause Attribution (RCA) engine utilizes a robust cold-start bootstrapping strategy to deliver immediate value without requiring initial historical data, seamlessly transitioning to a data-driven model as user experiments accumulate.

## Motivation
Machine learning models (like our XGBoost RCA engine) require historical labeled data to determine drift regressions accurately. However, on day one, the platform has zero data. We need a way to attribute drift accurately right out of the gate without random guessing, and a clear path to retraining the model on real user data over time.

## Architecture

The system transitions across three maturity states based on the `real_sample_count` tracked via database `Experiment` inserts:

### 1. SYNTHETIC_BOOTSTRAP (0-29 Samples)
Upon backend startup, `bootstrap_training_service.py` generates ~200 deterministic synthetic samples.
- **Labeling Logic:** Follows strict causal rules (e.g. `model_changed && !prompt_changed` -> `MODEL_DRIFT`).
- **Confidence Capping:** Output confidence is strictly capped at `80%` to reflect its synthetic nature.
- **Model Version:** RCA-v1.0

### 2. HYBRID (30-99 Samples)
When the system exceeds 30 real experiments, a background task automatically invokes `retrain_xgboost_with_real_data`.
- The real data is pulled from the DB, merged with the remainder of synthetic samples (up to 200 total), and the model is retrained.
- **Confidence Capping:** Capped at `90%` to reflect higher reliability but not complete maturity.
- **Model Version:** RCA-v1.1

### 3. REAL_DATA (100+ Samples)
At 100 experiments, the model completes its final automated phase shift.
- The model trains exclusively on real platform history. Synthetic data is discarded.
- **Confidence Capping:** `100%` (No arbitrary clipping).
- **Model Version:** RCA-v2.0

## Database & Traceability
To ensure historical auditability, three tracking columns were added to the `DriftResult`, `Experiment`, and `Incident` schemas:
- `training_mode`: (e.g. `SYNTHETIC_BOOTSTRAP`)
- `real_sample_count`: (e.g. `12`)
- `model_version`: (e.g. `RCA-v1.0`)

These metadata metrics are persisted alongside every trace and evaluation cycle, meaning that a user looking at an incident from six months ago can definitively prove what state the engine was in when it generated the attribution.
