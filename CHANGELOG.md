# Changelog

## 0.6.0 — Phase 08

- Corrected budget period inference, malformed price and budget clarification, and numeric caps phrased as “no more than”.
- Blocked meal changes while an allergy is unresolved and kept read-only nutrition requests from changing preferences. Added explicit handling for medical-diet requests detected by the scope guard.
- Restored recipe pagination on return from details, bounded search input, improved input border contrast and escaped Markdown in user-controlled labels and text.
- Added shopping CSV and spreadsheet-safe text fields. Plan CSV uses the same active price inputs as the planner estimate.
- Added independent application QA scenarios and verified the local release archive through isolated recovery. [Phase 08 report](docs/academic/PHASE_08_IMPLEMENTATION.md).

## 0.5.0 — Phase 07

- Added the V6 Streamlit workspace with branded navigation, AI Assistant, Explore Recipes, Meal Planner, Shopping List and Settings.
- Integrated the guarded v0.3.1 chat routes, contextual ingredient and budget prompts, full recipe details, weekly budget and confirmed meal replacement, plus CSV export.
- Added session-scoped personalization, reset, and a plan-synced checklist with manual additions and explicit unknown quantities.
- Added workspace and AppTest coverage. Updated the two initialization-screen tests for the new application.

## 0.4.0 — 2026-12-23

- Added a session-scoped chatbot service and CLI with guarded BiLSTM intent suggestions, clarifications and confirmed meal replacement.
- Added catalog recipe ranking, declared ingredient screens, serving scaling and itemized MAD estimates with known, partial and unknown cost states.
- Added seven-day meal plans, consolidated ingredient lists and explicit unfilled slots when constraints cannot be satisfied.
- Added 22 backend tests and twelve executable demonstrations. The Streamlit initialization screen and frozen AI evidence are preserved.

## Experimental Phase 05B

- Added a separately frozen 1,396-example intent corpus and 32-message challenge, TF-IDF diagnostics, three BiLSTM experiments, paired evaluation and a notebook.
- Preserved the experimental v0.3.1 weights alongside v0.3.0. On the new shared test, macro F1 rose from 0.4653 to 0.7909. Validation F1 was 0.7405 and test accuracy was 78.95%, below their targets.
- Verified the notebook evidence mode, model reload and 50 automated tests. Colab remains unverified. V0.3.0 remains the verified release.

## 0.3.0 — 2026-12-23

### Added

- Trained TensorFlow/Keras BiLSTM, verified native Keras serialization, reusable inference and a French academic notebook.
- Frozen test and separate challenge predictions, metrics, figures, architecture documentation and a model card.
- Ten regression tests for preprocessing, training, metrics, inference and model artifact integrity. The complete suite has 46 passing tests.

### Evaluation

- Validation macro F1 reached 0.3494 against an aspirational target of 0.75. On 54 synthetic held-out English messages, top-ranked test accuracy was 35.19% and macro F1 was 0.3272.
- The notebook ran locally. Google Colab execution remains unverified.

## 0.2.0 — 2026-12-23

### Added

- A 360-example English intent corpus across 12 classes, a separate 30-example challenge set and a 30-recipe original catalog.
- Reusable text and ingredient normalization, provenance checks, deterministic family-aware splitting, a frozen test set and schema validation.
- Dataset manifests, computed quality figures, an academic notebook and an offline build and verification command.
- Price and nutrition contracts that preserve unavailable measurements as unknown.

## 0.1.0 — 2026-12-23

### Added

- A themed Streamlit screen that identifies the initialization phase and reports the pending model and dataset.
- The approved modular repository layout, reproducible Windows dependency pins and 11 passing automated checks.
- Engineering, architecture, academic and data-provenance guidance, with a local Git milestone and checkpoint procedure.
