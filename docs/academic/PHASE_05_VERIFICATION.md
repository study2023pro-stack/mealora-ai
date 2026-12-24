# MEALORA AI — PHASE 05 REPORT

## Overall status

The local v0.3.0 technical milestone and checkpoint recovery are **PASS**. The validation macro F1 target of 0.75 is **FAIL** at 0.349439. The selected model classified 22 of 54 validation messages correctly, compared with 6 of 54 for the most frequent single validation class. Its measured reliability is too low for autonomous meal-routing decisions. Actual Google Colab execution is **UNVERIFIED**.

## Baseline and data integrity

The approved Windows workspace started clean on main at `2f0d148`. All 36 baseline tests passed with Windows temporary-directory access. Both prior annotated tags and ZIP receipts remained intact.

| Tag | Peeled commit | Verified files | ZIP SHA-256 |
| --- | --- | ---: | --- |
| v0.1.0 | `f2b811e440b271aeb22bbb400057ab6eb01f539f` | 38 | `8edb68d892521cb6442e73c2a3ba2fb42a8cbdf4d16834c75ad5f2387a59f4ea` |
| v0.2.0 | `b711206f5ac45aab4581840a6425b8e34e099828` | 75 | `a7e12a19df5891a1839d4bb056a37d2cabc638c2dc7984b7b796fcddd8fc2768` |

Both original academic PDF SHA-256 values matched their pre-work values. The offline dataset pipeline verified 14 artifacts. The intent pilot comprises 360 AI-assisted synthetic English examples across 12 classes with 30 examples per class. Split seed 42 gives 252 training, 54 validation and 54 frozen test records. The separate 30-message challenge contains 16 classification, 6 clarification, 4 unsupported and 4 out-of-domain cases. The recipe catalog contains 30 entries with unknown nutrition and costs. The Phase 04 lexical overlap screen cannot establish semantic independence.

The checked test SHA-256 stayed `d1b26edc6b4984a0be0b60c2bd779f80fe28dceb77b944c7b49975cbe0686edf`. The train, validation and challenge hashes are recorded in the [model metadata](../../models/metadata/model_metadata.json). The independent integrity check audits the immutable datasets. The training stage opens only train and validation CSVs, including for its vocabulary and confidence policy. Evaluation runs once from the saved bundle and identifies its exact artifact and metadata by SHA-256.

## Environment and installation

Windows x64 10.0.19045, CPython 3.12.16 x64, pip 26.3 and the existing project `.venv`. TensorFlow 2.21.0, Keras 3.16.0, scikit-learn 1.10.0, Matplotlib 3.11.2, Streamlit 1.56.0 and pytest 9.0.2. NumPy 2.5.5 and Pandas 3.1.2 were retained. The resolver confirmed compatible requirements. The actual device was `/physical_device:CPU:0`. A TensorFlow operation returned 14 on that CPU and the minimal training test changed model scores and reloaded the saved model. [Official TensorFlow installation guide](https://www.tensorflow.org/install/pip), [TensorFlow 2.21.0 wheels](https://pypi.org/project/tensorflow/2.21.0/#files).

The default sandbox disabled the package index. Approved PyPI resolution and download identified the official Windows wheel. The initial install failed at a long gRPC header path. A direct transfer timed out after 163,868,943 bytes. The approved, reviewed range helper completed the 350,945,509-byte wheel, verified SHA-256 `27ba0682572b1e50a0db1ee74cfb787eafcfdb1b751bbbf401fed62fe32a92e0`, and the offline install succeeded through a temporary `M:` drive mapping. The mapping was removed. No incomplete package files were separately deleted. No CUDA or machine settings changed.

## Tokenization and architecture

Phase 04 normalization preserves negation, punctuation, numbers, amounts and units. The training messages have 1–18 whitespace tokens, mean 8.678571, median 9 and p95 13. The next multiple of eight above the maximum yields a 24-token budget. TextVectorization uses whitespace splitting, integer output and no second standardization. It learned 868 entries including padding 0 and OOV 1, with a cap of 2,000. Right padding is masked and longer messages keep the first 24 tokens. The notebook illustrates token IDs with independently authored messages. The authoritative mapping indexes all 12 softmax scores. [NLP pipeline](../architecture/NLP_PIPELINE.md), [Model architecture and diagram](../architecture/MODEL_ARCHITECTURE.md).

The input shape is (batch, 1) normalized strings. The 64-dimensional masked embedding has 55,552 parameters. The BiLSTM with 32 units per direction has 24,832. Dense ReLU (32) has 2,080, dropout is 0.30 and softmax (12) has 396. The model has 82,860 trainable and 0 non-trainable parameters. The compiled summary separately includes 165,722 optimizer variables. This BiLSTM uses word order and both directions of context in short, complete messages. [Full layer summary](../../models/metadata/model_summary.txt).

## Supervised training and selection

The CPU pipeline uses seed 42 through Keras for Python, NumPy and TensorFlow, deterministic TensorFlow operations, gradient updates on shuffled training batches of 16 and sparse categorical cross-entropy. It monitors validation loss with patience 5, a 40-epoch cap and restoration of the best-loss epoch. Adam was the only optimizer. Training seconds below measure `model.fit`. The reported train and validation metrics use the restored weights.

| Experiment | Adam LR | LSTM/Dense units | Epochs/restored | Fit seconds | Train loss | Train accuracy | Val loss | Val accuracy | Val macro F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| bilstm_initial | 0.001 | 32/32 | 12/7 | 6.814878 | 0.894603 | 0.873016 | 1.875406 | 0.407407 | 0.296711 |
| bilstm_faster_adam | 0.003 | 32/32 | 9/4 | 6.180171 | 0.713719 | 0.750000 | 1.840863 | 0.407407 | 0.349439 |
| bilstm_wider | 0.003 | 48/48 | 9/4 | 6.060845 | 0.721311 | 0.849206 | 2.041990 | 0.277778 | 0.266540 |

The faster Adam experiment won on validation macro F1. The default-rate baseline achieved the same validation accuracy but covered the classes less evenly. The wider network performed worse. The selected model had a 34.26 percentage-point train–validation accuracy gap and missed all six validation goodbye examples. These observations indicate poor generalization across the authored families. The three configurations exhaust the planned search budget.

The initial attempt computed the same epoch counts and validation F1s to four decimals, then failed saving the waving-hand emoji under the Windows default code page. The serialization fix reconstructs the vectorization layer with the already adapted vocabulary in its Keras configuration, preserving token IDs. A Unicode round-trip test verified the fix. The identical candidate configurations were then rerun before any held-out evaluation. This shows repeatability to the logged precision on one machine. Cross-platform metric and byte-for-byte artifact equality remain unverified. [Epoch histories](../../evaluation/metrics/training_history.json), [Experiments and validation errors](../../evaluation/metrics/experiment_results.json).

## Frozen test evaluation

The test has 54 synthetic messages with 3–6 examples per intent. Loss 2.286742. Accuracy 0.351852 (19 correct, 35 incorrect). Metrics below use all top-ranked predictions and include all fixed classes with zero-division handling.

| Average | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| Macro | 0.330357 | 0.333333 | 0.327198 |
| Weighted | 0.361772 | 0.351852 | 0.351608 |

| Intent | Precision | Recall | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| `greeting` | 0.833333 | 0.833333 | 0.833333 | 6 |
| `recommend_recipe` | 0.000000 | 0.000000 | 0.000000 | 3 |
| `ingredient_based_recipe` | 0.285714 | 0.333333 | 0.307692 | 6 |
| `budget_meal_plan` | 0.333333 | 0.333333 | 0.333333 | 3 |
| `dietary_preference` | 0.750000 | 0.500000 | 0.600000 | 6 |
| `ingredient_exclusion` | 0.333333 | 0.333333 | 0.333333 | 3 |
| `weekly_meal_plan` | 0.000000 | 0.000000 | 0.000000 | 6 |
| `nutrition_query` | 0.428571 | 0.500000 | 0.461538 | 6 |
| `shopping_list` | 0.250000 | 0.333333 | 0.285714 | 3 |
| `meal_plan_adjustment` | 0.250000 | 0.166667 | 0.200000 | 6 |
| `help` | 0.500000 | 0.666667 | 0.571429 | 3 |
| `goodbye` | 0.000000 | 0.000000 | 0.000000 | 3 |

For example, four of the six weekly-plan requests landed in the recommendation class. Weekly plan, general recipe recommendation and goodbye each had test F1 of zero. [Test metrics and confusion counts](../../evaluation/metrics/test_metrics.json), [Test predictions](../../evaluation/predictions/test_predictions.csv), [Confusion figure](../../evaluation/figures/confusion_matrix.png), [Per-class F1](../../evaluation/figures/per_class_f1.png), [Accuracy curve](../../evaluation/figures/training_accuracy.png), [Loss curve](../../evaluation/figures/training_loss.png), [Validation comparison](../../evaluation/figures/model_comparison.png).

## Confidence and separate challenge evaluation

| Threshold | Accepted validation cases | Coverage | Selective accuracy |
| ---: | ---: | ---: | ---: |
| 0.40 | 25/54 | 0.462963 | 0.480000 |
| 0.50 | 17/54 | 0.314815 | 0.588235 |
| 0.60 | 11/54 | 0.203704 | 0.727273 |
| 0.70 | 9/54 | 0.166667 | 0.666667 |
| 0.80 | 7/54 | 0.129630 | 0.571429 |
| 0.90 | 1/54 | 0.018519 | 1.000000 |

No threshold achieved both 10 accepted validation messages and 90% selective accuracy. The prespecified 0.60 fallback accepted 11/54 validation messages, with 8 correct among accepted. On the frozen test it accepted 8/54, with only 2 correct among accepted. All-OOV messages and empty or punctuation-only inputs also abstain. Softmax scores are uncalibrated. The threshold remained fixed during both held-out evaluations.

| Challenge action | Cases | Accepted correct | Accepted incorrect or unexpectedly confident | Abstained |
| --- | ---: | ---: | ---: | ---: |
| Classify | 16 | 4 | 2 | 10 |
| Clarify | 6 | — | 0 | 6 |
| Unsupported | 4 | — | 2 | 2 |
| Out of domain | 4 | — | 1 | 3 |

Raw challenge classification accuracy was 7/16 (43.75%). With abstention it was 4/16 (25.00%) overall, 6/16 coverage (37.50%) and 4/6 selective accuracy (66.67%). Future dialogue handling needs independent supported-action checks and contextual clarification. [Challenge metrics](../../evaluation/metrics/challenge_metrics.json), [Challenge predictions](../../evaluation/predictions/challenge_predictions.csv), [Model card](../architecture/MODEL_CARD.md).

## Serialization, notebook and regressions

- Keras model `models/artifacts/mealora_intent_bilstm_v0.3.0.keras`, 1,056,669 bytes, SHA-256 `ccaa42166af82e76529e0f2ee8f2844d4bf2481dcbf88b423a024d986506ae25`. The inference loader verifies artifact, metadata, output shape and fixed labels, then loads with safe mode and compilation disabled. Saved probabilities matched before and after same-process and fresh-process reload, with maximum absolute difference 0 and tolerance 1e-6. [Artifact](../../models/artifacts/mealora_intent_bilstm_v0.3.0.keras), [Metadata](../../models/metadata/model_metadata.json).
- All nine notebook code cells ran locally. After the successful training cell had frozen the bundle, the Windows console failed printing the Unicode layer table. The local runner was switched to UTF-8 and reran the full notebook in explicit resume mode, verified the saved bundle and ran the first held-out evaluation. The recovered execution evaluated both sets, created all five charts and ran the separate reload and demonstration cells. Actual Google Colab execution is **UNVERIFIED**. Upload only the verified v0.3.0 ZIP and SHA-256 receipt to `/content` and run the included notebook on CPU. [Notebook](../../notebooks/02_deep_learning_training.ipynb).
- `pip check` exited 0. The offline requirements dry run found all pins satisfied and logged sandbox warnings when removing its temporary directories. `compileall` and the dataset check exited 0. The full suite passed 46 tests, with 0 failures, 0 skips and 9 Keras masking warnings. The padding-weight perturbation and reload invariance checks establish that masking affects the recurrent computation as intended. The warnings concern mask propagation after layers that collapse the sequence.
- Both Streamlit AppTests passed as part of the suite. The approved HTTP helper initially returned 200 at both endpoints and failed its immediate port-close assertion. A scoped process-tree rerun returned 200 at `/` and `/_stcore/health` and confirmed closure of ephemeral port 51220. The smoke run stopped its own process tree.
- Independent inference examples returned `ingredient_based_recipe` at 0.633374 for leftover lentils. The weekly-plan and 160 MAD messages received incorrect top-ranked classes and abstained at 0.463811 and 0.514282.

## Implementation scope and decisions

- Added `src/ai/{artifacts,evaluation,figures,inference,metrics,model,training,vectorization}.py`, `scripts/ai/{train,evaluate,predict,run_notebook}.py`, four test files and the academic notebook. Added one Keras artifact, two metadata files, four metrics files, two prediction CSVs and five Phase 05 figures.
- Updated dependency pins, Git attributes, README, project state, changelog, NLP and architecture guidance and the version guide. Added this report, the French academic section, a model card and an architecture diagram.
- Chose training-derived length 24, explicit vocabulary configuration storage, CPU-only training, two bounded candidate variations, validation-only confidence grid and 0.60 fallback. The runner uses UTF-8 output, an isolated generated bundle and an explicit frozen-bundle resume for notebook recovery. The development dependency group contains metrics and plotting dependencies. Phase 06 integration remains pending approval.
- Manual approvals covered the PyPI operation, Windows wheel install, temporary access for tests and notebook, and the scoped Streamlit verification. The two reviewed helpers were unchanged. The checkpoint helper ran after independent source review and separate approval, with its reviewed hash and active Python assertions verified. No external dataset or artifact was uploaded. Financial cost was **0 MAD**.

## Acceptance matrix

| ID | Status | Actual evidence |
| --- | --- | --- |
| A01 | PASS | Approved workspace resolved before edits |
| A02 | PASS | Clean main at `2f0d148`, Phase 04 tag and archive, 36 baseline tests |
| A03 | PASS | Both annotated prior tag objects and peeled commits verified |
| A04 | PASS | Both prior ZIPs passed CRC, commit comment, file count, bytes and receipt checks |
| A05 | PASS | Both original PDF digests matched their pre-work values |
| A06 | PASS | Verified PyPI wheel, TensorFlow/Keras imports, CPU tensor result and real training |
| A07 | PASS | `pip check` exit 0 and offline requirements dry run satisfied the pins |
| A08 | PASS | Offline pipeline reproduced all 14 derived artifacts |
| A09 | PASS | Frozen test SHA-256 matched at baseline, final evaluation and regression |
| A10 | PASS | Trainer opens train and validation only and adapts on train text |
| A11 | PASS | Notebook demonstration plus numeric, negation and Unicode tests |
| A12 | PASS | Fixed label mapping and explicit codec tests in numeric order |
| A13 | PASS | Right padding, truncation and padding embedding invariance tests |
| A14 | PASS | OOV ID 1 and all-OOV inference abstention verified |
| A15 | PASS | Native Keras Bidirectional wrapping LSTM, with trainable weights |
| A16 | PASS | Three real supervised CPU experiments and minimal train-on-batch test |
| A17 | PASS | Persisted epoch histories for all three experiments |
| A18 | PASS | Faster Adam candidate had the highest restored validation macro F1 |
| A19 | PASS | Bundle and threshold saved before the separate held-out command |
| A20 | PASS | 19/54 correct, accuracy 0.351852 |
| A21 | PASS | Macro 0.330357 and weighted 0.361772 precision |
| A22 | PASS | Macro 0.333333 and weighted 0.351852 recall |
| A23 | PASS | Macro 0.327198 and weighted 0.351608 F1 |
| A24 | PASS | 12 classes' precision, recall, F1 and support with zero-division set to zero |
| A25 | PASS | Confusion matrix JSON and PNG from actual frozen predictions |
| A26 | PASS | Train/validation accuracy and loss charts plus validation comparison |
| A27 | PASS | 30 separate cases, with classification and routing results |
| A28 | PASS | 0.60 validation fallback documented with observations across six thresholds |
| A29 | PASS | Native Keras model, 1,056,669 bytes and verified SHA-256 |
| A30 | PASS | Two fresh notebook subprocess reloads and shipped-artifact integration test |
| A31 | PASS | Max absolute score difference 0, tolerance 1e-6 |
| A32 | PASS | Checked artifact load and structured single/batch/CLI inference |
| A33 | PASS | Metadata records configuration, taxonomy, versions, lineage hashes and probes |
| A34 | PASS | French notebook, isolated Colab setup, local ZIP checks and nine code cells |
| A35 | UNVERIFIED | All nine code cells ran locally with recovery from the frozen bundle. Actual Google Colab run unverified |
| A36 | PASS | French academic section with actual measurements and limitations |
| A37 | PASS | All 36 existing tests retained and passed |
| A38 | PASS | Ten added tests passed including real artifact and corruption fixtures |
| A39 | PASS | 46 passed, 0 failed, 0 skipped, 9 Keras warnings |
| A40 | PASS | Both AppTests and the loopback HTTP rerun passed. Process tree stopped and port closed |
| A41 | PASS | Reviewed 44 staged paths, passed whitespace checks and found no common credential or email signatures |
| A42 | PASS | Local milestone commit `478ea303c8f12efb5588258038274995420c2417` |
| A43 | PASS | Annotated tag `v0.3.0` peeled to the approved release commit |
| A44 | PASS | ZIP CRCs, commit comment, manifest and 111 exported Git blobs matched |
| A45 | PASS | Recomputed archive SHA-256 matched the receipt |
| A46 | PASS | Restored probe difference 0, inference demo ran, 14 data artifacts verified, and 46 tests passed |
| A47 | PASS | Clean baseline at the tagged release on main before the documentation closeout |
| A48 | PASS | Phase 05 only. App source and datasets match Phase 04 |
| A49 | PASS | Additional cost 0 MAD |
| A50 | PASS | Both performance targets missed and reported. No claim of real-world reliability |

## Checkpoint and continuation

- Release commit `478ea303c8f12efb5588258038274995420c2417` and annotated tag object `0609b66174b39a0236a8789d95648c8b78a24517` for `v0.3.0`. The tag and ZIP identify the technical release. The documentation closeout is a separate commit on main.
- Mealora_AI_V0.3.0.zip contains 111 exported files and is 1,373,731 bytes. SHA-256 `c2d80e2fedf335d77f7f29b1e81b461f6e7ba966e4a2fa2507f63c1db627fc4a`. Checksum receipt.
- The approved helper SHA-256 was `c75a0b47417f209f8a51c7bd0b762c9c8a8db281ecba079f5ba1671a0f45249e`. It ran with Python optimization level 0. It checked every exported file against its tagged Git blob, verified required entries and exclusions, and extracted into a fresh temporary directory. Recovery used the existing verified project interpreter.
- The restored model's maximum absolute probe difference was 0. The prediction demo ran, the dataset checker verified all 14 artifacts and the frozen test hash, and pytest finished with 46 passed and 9 Keras masking warnings in 13.02 seconds. The helper exited 0 and confirmed removal of its temporary recovery directory.

Phase 06 awaits separate approval. Its first integration should account for the observed abstentions, confidently wrong decisions and unsourced prices.
