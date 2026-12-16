# DeepMisconception Multimodal Dataset

A standardized, multi-modal synthetic dataset for predicting programming misconceptions and student conceptual understanding using Transformer architectures.

## Overview
- **Sessions:** 5,000 uniquely identified programming sessions (`DM_0001` to `DM_5000`)
- **Modality 1 (Code):** Student Python code submissions with real execution outcomes against micro-tests.
- **Modality 2 (Viva Q&A):** 3–5 code-grounded viva question-answer pairs per session across 6 cognitive archetypes.
- **Modality 3 (Process):** Chronological process events tracking keystrokes, edits, errors, debugging, and testing, from which **exact 24 numerical features** are derived.
- **Labels:** Ground truth classes (`Understood`: 70%, `Partial Understanding`: 20%, `Possible Misconception`: 10%) with orthogonal `evidence_status` (`Sufficient Evidence` vs `Insufficient Evidence`).
- **Data Splitting:** 70% Train, 15% Validation, 15% Test grouped strictly by `scenario_family_id` to eliminate data leakage.

## Directory Layout
- `data/`: Raw CSV files for all modalities and integrated view.
- `splits/`: Train, validation, and test partitions.
- `schemas/`: JSON schemas for all modalities.
- `scripts/`: Fully reproducible Python generation, derivation, and validation scripts.
- `reports/`: Markdown diagnostic reports (leakage audit, diversity, feature verification, quality).
- `plots/`: High-resolution figures illustrating class balance, feature distributions, and correlations.

## Scientific Integrity
All records are explicitly synthetic. No models were trained. No human annotations or test outcomes were fabricated.
