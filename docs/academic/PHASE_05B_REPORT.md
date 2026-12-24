# MEALORA AI — PHASE 05B REPORT

## Outcome

**Technical verification passed. V0.3.1 remains experimental.** On the same newly reserved test, the BiLSTM improved from 47/95 to 75/95 correct and from 0.4653 to 0.7909 macro F1. Validation macro F1 stayed below 0.75 and test accuracy was one correct prediction short of 80%. Routing on unsupported and out-of-domain challenge cases regressed. No v0.3.1 release tag or ZIP was created. V0.3.0 remains the verified release and default inference model.

| Quality target | Result | Gate |
| --- | --- | --- |
| Validation macro F1 ≥ 0.75 | 0.740474 | Missed |
| New test macro F1 ≥ 0.75 | 0.790908 | Met |
| New test accuracy ≥ 80% | 75/95, 78.95% | Missed |
| Reliable selective routing | Higher coverage and accuracy among test acceptances, with 8 incorrect accepts and 3 confidently misrouted challenge requests | Mixed |
| Regression checks | 50 tests passed | Met |

## Diagnosis and classical comparison

The Phase 05 selected model memorized more than it generalized to the original validation split. Restored training accuracy was 75.00% versus 40.74% validation accuracy, a 34.26-point gap. Its 868-entry vocabulary encoded all 2,187 training tokens, but 136/461 validation tokens (29.50%) were unknown. Training and validation maxima of 18 and 15 tokens fit the 24-token buffer. The label mapping, prior padding-invariance test, probability checks and model reload gave no evidence of an implementation defect. Weekly plans, ingredient-led recipes, generic recommendations and budget requests share terms. Inspection of the validation errors supports overlap as a problem alongside the group and wording differences. The evidence does not isolate the contribution of each cause.

A word unigram/bigram TF-IDF logistic classifier with regularization equivalent to C=4 reached 33/54 (61.11%) accuracy and 0.553545 macro F1 on the original validation split. With expanded training it reached 84/96 (87.50%) and 0.872690 macro F1 on the new validation split, ahead of the BiLSTM. It was used for diagnosis and was neither sent to held-out scoring nor substituted for the required neural model. [Baseline diagnostics](../../evaluation/metrics/v0.3.1/diagnostics.json), [Expanded validation diagnostics](../../evaluation/metrics/v0.3.1/validation_diagnostics.json).

## Dataset, annotation and leakage controls

Phase 05B keeps the 12-class taxonomy. The 1,396 labeled examples comprise 1,205 training (252 inherited Phase 04 training plus 953 new synthetic examples), 96 validation and 95 test. A separate 32-message challenge contains 16 classification, 6 clarification, 5 unsupported and 5 out-of-domain cases. The new authored files are original AI-assisted project text with no external corpus or real user conversations, intended for local academic use. The challenge and validation/test scenarios were written separately from the train-only phrase families, without independent human authorship. Secondary restrictions stay in the text. A request for a new weekly calendar belongs to weekly planning, a change to a named plan belongs to adjustment, and a grocery list remains shopping even when it references a plan. Diet patterns and exclusions are distinguished by standing preferences versus named ingredients to omit.

All variants of each of 120 new training frames share a group ID and stay in training. Independently written validation and test scenarios have their own IDs. Partitions were preassigned by family, so no random split seed was used. The lexical audit verified zero known sample, group, template, normalized-text and detected cross-split near-duplicate overlap. It screened newly authored text against the original corpus at character-trigram Dice 0.84, quarantined 7 train and 1 test examples, and found 248 within-family near pairs that remained grouped in training. The intentional reuse is limited to original train rows. The authoring process used no original test or challenge wording. The training command reads only train and validation CSVs. The training manifest supplied held-out hashes as identifiers before the separate one-time evaluation. Lexical screening cannot establish semantic independence.

New frozen test SHA-256 `2390539de0f4ac09d3aabc0f34d75afec6169408d7e7935deb49c2e18cc828f8`. New challenge SHA-256 `5822cf13961a1699a11131e0550e3ba525e524e230301f2941178f7c600161a9`. The original frozen SHA-256 remains `d1b26edc6b4984a0be0b60c2bd779f80fe28dceb77b944c7b49975cbe0686edf`. [Family source](../../data/raw/intents_v031/train_families.json), [Reserved source](../../data/raw/intents_v031/reserved.json), [Split manifest](../../data/processed/intents_v031/split_manifest.json), [Frozen checksums](../../data/reference/frozen_intent_v031.json).

## BiLSTM experiment and selection

Three CPU configurations ran with Python 3.12.16, TensorFlow 2.21.0, Keras 3.16.0, seed 42 and deterministic operations. The Phase 05 normalizer, masked BiLSTM, label codec and native Keras format were reused. Sequence length is 24, vocabulary cap 3,000, batch size 24, max 45 epochs and early stopping patience 6 on validation loss. Training-only adaptation learned 1,524 vocabulary entries including padding and OOV. On the new validation split 123/864 tokens (14.24%) were unknown. This percentage is measured on a different split from the old 29.50%.

| Candidate | Embed/LSTM/Dense | Dropout | Adam rate | Epochs/restore | Fit seconds | Train accuracy | Val accuracy | Val loss | Val macro F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| regularized_48d | 48/32/32 | 0.35 | 0.0025 | 10/4 | 9.77 | 99.83% | 73.96% | 1.2152 | 0.7405 |
| lower_dropout_48d | 48/32/32 | 0.2 | 0.0025 | 9/3 | 8.73 | 99.50% | 72.92% | 1.1625 | 0.7227 |
| recurrent_48 | 48/48/48 | 0.3 | 0.0015 | 10/4 | 9.20 | 99.83% | 70.83% | 1.1289 | 0.7119 |

The regularized variant had the highest validation macro F1. It still learned the repeated training families much better than the validation scenarios, with 99.83% training and 73.96% validation accuracy. Budget and generic recommendation had 5 and 4 errors respectively out of 8 each on validation. The selected weights and validation threshold were saved before either model scored the new test and challenge. [Experiment comparison](../../evaluation/metrics/v0.3.1/experiment_results.json), [Epoch histories](../../evaluation/metrics/v0.3.1/training_history.json).

## Paired frozen test and confidence

| Model | Accuracy | Loss | Macro precision | Macro recall | Macro F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.3.0 | 47/95 (49.47%) | 1.6540 | 0.4557 | 0.4970 | 0.4653 |
| 0.3.1 | 75/95 (78.95%) | 0.9943 | 0.8078 | 0.7902 | 0.7909 |

| Intent | Train | Val | Test | V0.3.0 F1 | V0.3.1 precision | V0.3.1 recall | V0.3.1 F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| greeting | 96 | 8 | 7 | 0.7692 | 0.8571 | 0.8571 | 0.8571 |
| recommend_recipe | 101 | 8 | 8 | 0.4167 | 0.8571 | 0.7500 | 0.8000 |
| ingredient_based_recipe | 101 | 8 | 8 | 0.6250 | 0.7000 | 0.8750 | 0.7778 |
| budget_meal_plan | 101 | 8 | 8 | 0.4706 | 0.5556 | 0.6250 | 0.5882 |
| dietary_preference | 101 | 8 | 8 | 0.6154 | 1.0000 | 0.7500 | 0.8571 |
| ingredient_exclusion | 101 | 8 | 8 | 0.4211 | 0.8889 | 1.0000 | 0.9412 |
| weekly_meal_plan | 101 | 8 | 8 | 0.0000 | 0.8333 | 0.6250 | 0.7143 |
| nutrition_query | 101 | 8 | 8 | 0.5882 | 1.0000 | 0.7500 | 0.8571 |
| shopping_list | 101 | 8 | 8 | 0.6250 | 0.6667 | 0.7500 | 0.7059 |
| meal_plan_adjustment | 101 | 8 | 8 | 0.5263 | 0.7273 | 1.0000 | 0.8421 |
| help | 101 | 8 | 8 | 0.5263 | 0.7500 | 0.7500 | 0.7500 |
| goodbye | 99 | 8 | 8 | 0.0000 | 0.8571 | 0.7500 | 0.8000 |

The candidate's weakest held-out class was budget (F1 0.5882). Support is seven or eight messages per class. Both complete confusion matrices, weighted metrics, per-intent selective metrics and predictions are recorded. [Candidate confusion matrix](../../evaluation/figures/v0.3.1/confusion_matrix.png), [Candidate test metrics](../../evaluation/metrics/v0.3.1/test_metrics.json), [Pilot metrics on the same test](../../evaluation/metrics/v0.3.1/test_metrics_baseline.json).

A validation-only grid maximized coverage at ≥90% selective accuracy and ≥25% coverage. Threshold 0.90 accepted 51/96 validation messages with 46 correct, giving 53.13% coverage and 90.20% selective accuracy. The same policy was applied to the frozen test.

| Model | Threshold | Coverage | Correct accepted | Incorrect accepted | Selective accuracy | Abstentions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.3.0 | 0.6 | 29/95 (30.53%) | 23 | 6 | 79.31% | 66 (69.47%) |
| 0.3.1 | 0.9 | 58/95 (61.05%) | 50 | 8 | 86.21% | 37 (38.95%) |

The candidate accepted twice as many test messages as the pilot and increased the accuracy of accepted predictions. The absolute number of incorrect accepts rose from six to eight. Softmax is uncalibrated and high confidence does not establish a supported intent. [Validation confidence and coverage](../../evaluation/figures/v0.3.1/confidence_coverage.png).

## Separate challenge

On 16 classification cases, the pilot accepted 6 correct and 3 incorrect, with 7 abstentions. The candidate accepted 12 correct and 0 incorrect, with 4 abstentions (75% coverage and 100% selective accuracy in this small sample). Its raw top-ranked accuracy was 15/16 versus 10/16. Both abstained on all six clarification cases. The pilot abstained on all ten unsupported or out-of-domain requests. The candidate confidently assigned an intent to two unsupported and one out-of-domain request. [Pilot challenge metrics](../../evaluation/metrics/v0.3.1/challenge_metrics_baseline.json), [Candidate challenge metrics](../../evaluation/metrics/v0.3.1/challenge_metrics.json).

## Artifacts, notebook and release verification

- Candidate `models/artifacts/mealora_intent_bilstm_v0.3.1.keras`, 1,225,531 bytes, SHA-256 `58c256adf675bb3ef51f46434006a9dd8076be68d35102ae1fd384eb631cdb00`. The 96,364-parameter BiLSTM loads through the existing inference API with explicit `version="0.3.1"`. The old default stays v0.3.0. Pre-save and fresh-process probe probabilities matched exactly (max absolute difference 0 at tolerance 1e-6). [Model metadata](../../models/metadata/model_metadata_v0.3.1.json).
- All four notebook code cells passed locally in evidence-verification mode. The same project commands performed the actual training and held-out scoring separately. The notebook verification read saved evidence and performed a fresh reload. It did not rerun the frozen evaluation. Actual Google Colab execution is **UNVERIFIED**. [French notebook](../../notebooks/03_phase05b_recovery.ipynb).
- All 46 prior tests and four new tests passed (50 total, 12 Keras mask-propagation warnings, 14.31 seconds). Dataset rebuild-and-compare and dependency checks passed. Streamlit AppTests ran in the suite. Existing tags, archives, original datasets, model and evaluation records were preserved. The new candidate is retained in an experimental commit and no stable checkpoint was promoted.
- The three fits took 27.71 seconds in total. Wall time from the start of diagnostic work through evidence review was about 12 minutes on the existing environment. Additional cost was 0 MAD.

## Phase 06 recommendation

Use the candidate as a source of intent suggestions alongside explicit supported-action checks and required-slot validation. Ask targeted follow-up questions when important context is absent and confirm ambiguous plan changes before applying them. Route unsupported requests through separate rules and keep a user-visible path to correct an intent even when confidence is high. Keep the logistic model as a diagnostic comparator until it has its own independent evaluation. Obtain independent human-authored evaluation before relying on automatic routing. Phase 06 remains pending approval.
