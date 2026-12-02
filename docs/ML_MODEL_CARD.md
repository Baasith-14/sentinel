# SENTINEL Machine Learning Model Card

## Model Overview

- **Model Version**: `tfidf-logreg-v1.0-synthetic-advisory`
- **Architecture**: TF-IDF Vectorizer (1–2 word n-grams, English stop words, max 1,500 features) + Class-Balanced Logistic Regression (`scikit-learn`)
- **Role in SENTINEL**: Advisory text risk signal only. Primary assessment decisions and findings come from deterministic, evidence-backed contextual rules and verification checks.

## Training Data & Provenance

- **Seed Dataset**: `v1.0-synthetic-seed` (`data_origin = SYNTHETIC_DATA`)
- **Size**: 14 initial benchmark scenarios (expandable via CSV/JSON admin dataset import)
- **Target Mapping**:
  - `0` (`LOW_TEXT_RISK_SIGNAL`): `LEGITIMATE`
  - `1` (`ELEVATED_TEXT_RISK_SIGNAL`): `SUSPICIOUS`, `CONTRADICTORY`, `IMPERSONATED`
  - Excluded from supervised fit: `INSUFFICIENT_INFO`

## Evaluation & Validation

- Stratified 75% / 25% train/test split (`random_state=42`) computed dynamically on current knowledge-base records.
- Live holdout accuracy and macro-F1 are exposed via `GET /api/v1/knowledge-base/ml-model-card` and displayed in the **About SENTINEL** UI page.

## Limitations & Ethical Boundaries

1. **Not Calibrated Real-World Probability**: Because the seed corpus consists of synthetic and reference examples rather than a random sample of real-world job postings, `advisory_score` must **not** be interpreted as a statistically calibrated probability of fraud.
2. **Negation Sensitivity**: Bag-of-ngrams TF-IDF models have weaker negation scope awareness than the primary contextual rule engine; therefore, the advisory score never overrides negated fee statements on its own.
3. **Domain Shift**: Unusual legitimate startup formats or non-English recruitment texts may yield ambiguous advisory scores.
