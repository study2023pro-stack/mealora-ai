# MEALORA AI — PHASE 04 REPORT

## Overall Status

**PASS.** The local v0.2.0 dataset engineering milestone was verified on December 23, 2026. The model phase remains pending approval.

## Baseline Verification

- Confirmed the existing approved `AI MINI PROJECT` workspace in its original location. Initial Git state was clean on `main` at `506d1c08b817b20ff6d6e2eafdbd1e017d195f76`, with no remote.
- Verified that annotated `v0.1.0` points to `f2b811e440b271aeb22bbb400057ab6eb01f539f`. Its ZIP commit comment, CRCs, 38 tracked export bytes and SHA-256 matched. Final SHA-256 was unchanged at `8edb68d892521cb6442e73c2a3ba2fb42a8cbdf4d16834c75ad5f2387a59f4ea`.
- Preserved the 11 existing tests and checked the application render plus its HTTP endpoints. The screen remains the Phase 03 initialization view.

## Dataset Source Audit

| Source and publisher | Revision and rights | Decision |
| --- | --- | --- |
| Mealora AI intent examples, Mealora AI | 1.0.0, original AI-assisted project content for local academic use | Accepted, task-specific English intent examples. [Original CSV](../../data/raw/intents/intents.csv). |
| Mealora AI challenge, Mealora AI | 1.0.0, original AI-assisted project content for local academic use | Accepted for evaluation. [Original CSV](../../data/raw/intents/challenge.csv). |
| Mealora AI recipe catalog, Mealora AI | 1.0.0, original AI-assisted project catalog for local academic use | Accepted for retrieval development and demonstration. [Original JSONL](../../data/raw/recipes/recipes.jsonl). |
| CLINC150, Clinc and Larson et al. | HF Parquet revision `155b9c710419136e17307b80d0a13e68cd46b4ec`, CC BY 3.0 with required attribution | Excluded because the general assistant intents differ from the Mealora taxonomy. [Dataset card](https://huggingface.co/datasets/clinc/clinc_oos) and [license](https://github.com/clinc/oos-eval/blob/master/LICENSE). |
| RecipeNLG, Bień et al. and Poznań University of Technology | 2020 release, legacy loader 1.0.0. Publisher terms limit use to noncommercial research and education | Excluded because the terms and underlying recipe sources leave public app and redistribution rights unresolved. [Publisher terms](https://recipenlg.cs.put.poznan.pl/dataset). |
| FoodData Central Foundation Foods, USDA ARS | October 2026, corrected v2 CSV. CC0 1.0 with source credit requested | Eligible, deferred pending food-state, quantity and serving conversions. [License](https://fdc.nal.usda.gov/) and [releases](https://fdc.nal.usda.gov/download-datasets/). |
| Consumer Price Index, Morocco Haut-Commissariat au Plan | November 2026. Eligible statistical indicators are CC BY 4.0 under HCP site terms | Excluded because aggregate indices have no ingredient-level MAD prices. [Bulletin](https://www.hcp.ma/L-Indice-des-prix-a-la-consommation-IPC-du-mois-de-Novembre-2026_a4386.html) and [terms](https://www.hcp.ma/Conditions-generales-d-utilisation-Version-1-0_a2194.html). |

The [full provenance audit](../architecture/DATA_PROVENANCE.md) records the December 23 review, fields, access and size evidence. The owner controls publication of the three local inputs and no blanket public license was granted.

## Intent Dataset

360 raw, 360 cleaned and 30 per class across all 12 labels. All 360 are synthetic. Human-authored examples, external examples, duplicates removed and ambiguous supervised examples each total zero. Six separately authored challenge examples require clarification. Labels embody the primary objective under the documented annotation rules. The English pilot has shared authoring style, limited vocabulary and no independent human annotations.

## Recipe Dataset

30 original raw recipes and 30 validated recipes, with zero duplicates and zero rejects. Ten per meal type. 65 distinct canonical ingredient names, 154 ingredient entries and 154 recorded quantities and units. Ingredient screening produced rule-derived dietary metadata for 30 of 30 recipes. Zero recipes have sourced nutrition or estimated MAD cost. All 65 price reference rows are unknown and cuisine is unspecified for 25 recipes. Recipe portions and timings were authored for the catalog. The dataset includes no cooking trials or verified allergen-safety claims.

## NLP Preprocessing

Implemented Unicode NFKC, common HTML artifact cleanup, control-character removal, Unicode casefolding, whitespace collapse and empty-text validation. The original spelling remains in `text`. The model input contract uses only `text_normalized`, retaining negation, meaningful punctuation, quantities, MAD amounts and units. Phase 04 produced a label mapping and training length statistics. Keras vocabulary adaptation, token IDs, sequence padding and truncation, and batch label encoding remain pending. [NLP handoff](../architecture/NLP_PIPELINE.md).

## Dataset Splitting

Seed 42. Per-class grouping holds authored families and detected near-duplicate components together. The result is 252 training, 54 validation, 54 test and 30 separate challenge examples. Every supervised split has all 12 classes. The supervised partitions contain 84, 18 and 18 groups respectively. Every pairwise sample, group, known template and source-conversation, normalized text and detected near-duplicate overlap count is zero, including comparisons against the challenge. Zero candidate pairs met the character-trigram Sørensen–Dice threshold of 0.84. A lexical threshold can miss semantic paraphrases.

Frozen test SHA-256 `d1b26edc6b4984a0be0b60c2bd779f80fe28dceb77b944c7b49975cbe0686edf`. [Partition and overlap counts](../../evaluation/metrics/split_statistics.json).

## Reproducibility

```powershell
.\.venv\Scripts\python.exe -m scripts.data.pipeline
.\.venv\Scripts\python.exe -m scripts.data.pipeline --check
```

The [source manifest](../../data/reference/dataset_sources.json) pins the three source inputs and three reference inputs. The [split manifest](../../data/processed/intents/split_manifest.json) records input and output checksums, pipeline revision, seed, configuration and rejection counts. Rebuild and check verified 14 output artifacts. Four notebook code cells executed successfully on CPython 3.12.16 on Windows from both the workspace and a temporary ZIP recovery. Google Colab execution is **UNVERIFIED**. [Dataset notebook](../../notebooks/01_dataset_engineering.ipynb).

Recover by verifying the ZIP against its neighboring receipt and extracting into a fresh directory. The ZIP supplies all input and processed datasets. Use the two pipeline commands with a local Python interpreter or open the included notebook, which can also recover the ZIP from its receipt. No external dataset download is required.

## Implementation Summary

- Created the pipelines in `scripts/data/pipeline.py` and `scripts/data/quality.py`, reusable logic in `src/ai`, `src/recommendation` and `src/utils`, five test files, the notebook, data files, manifests, four figures and academic and schema references.
- Updated `.gitattributes`, `.gitignore`, `README.md`, `CHANGELOG.md`, `PROJECT_STATE.md` and the two existing architecture and provenance guides. The application and dependency pins remain at the Phase 03 baseline.
- Added no dependencies. Consolidated acquisition, preparation, splitting and validation commands into one offline CLI. Its check mode rebuilds outputs in memory and compares bytes without writing. Only the three reviewed original raw data files were allowlisted.
- Chose 30 utterances per class and 30 recipes for the pilot. These counts fall below the proposed scaling targets. No illustrative prices were needed for this data release.

## Verification Matrix

| Criterion | Status | Actual evidence |
| --- | --- | --- |
| Correct project root verified | PASS | Resolved approved workspace before edits |
| Phase 03 baseline preserved | PASS | Original tag commit, initial HEAD and 11 baseline tests confirmed |
| V0.1.0 archive preserved | PASS | 38 original exports verified and final SHA-256 unchanged |
| Existing functionality preserved | PASS | Original app and tests retained, rendered screen and two endpoints passed |
| Dataset sources documented | PASS | Three accepted and four external decisions in provenance |
| Dataset licensing verified | PASS | Original project rights recorded and external terms checked |
| Intent taxonomy documented | PASS | 12 definitions and boundaries in NLP guide |
| Intent labeling guidelines documented | PASS | Primary objective, overlap, ambiguity and challenge action rules |
| Conversational dataset created and validated | PASS | 360 valid rows and no rejected source rows |
| Synthetic and external origins distinguished | PASS | All local examples marked synthetic, no external samples imported |
| Recipe dataset legitimately authored | PASS | 30 original catalog entries |
| Recipe schema documented and validated | PASS | Schema guide and 30 validated rows |
| Ingredient normalization implemented | PASS | Alias tests, 154 structured entries and 65 canonical ingredient names |
| Dietary metadata limitations documented | PASS | Rule-derived statuses and conservative unknown handling |
| Price reference schema and status handling implemented | PASS | 65 unknown rows, contract and validation |
| Nutrition schema and missing-value handling implemented | PASS | All 30 recipes retain null nutrition, basis and source |
| Reusable NLP cleaning pipeline implemented | PASS | Normalizer and preservation tests |
| Tokenization and encoding strategy documented | PASS | Training-only TextVectorization plan and stable mapping |
| Exact duplicates addressed | PASS | Zero raw duplicates and unit tests for exact and normalized removals |
| Near-duplicate strategy documented and executed | PASS | Character-trigram Dice 0.84, zero observed candidate pairs |
| Group-aware dataset splitting implemented | PASS | 120 groups kept intact in deterministic partitions |
| Train, validation and test overlap checks passed | PASS | Every reported overlap counter zero across all pairs |
| Required intent class coverage verified | PASS | All 12 classes in each supervised split |
| Frozen test dataset checksum recorded | PASS | Test receipt and manifest match the CSV and the tagged ZIP |
| Separate challenge dataset prepared | PASS | 30 validated rows spanning all four challenge actions |
| Dataset provenance manifest completed | PASS | Source identities, revisions, sizes, rights and checksums pinned |
| Reproducible pipeline implemented | PASS | Offline build and byte-verification CLI |
| Dataset quality statistics generated | PASS | Two JSON reports and four SVG figures |
| Dataset engineering notebook created | PASS | nbformat 4.5 and four locally executed code cells. Actual Colab execution is **UNVERIFIED** |
| Academic dataset documentation completed | PASS | French report with actual results, source citations and limitations |
| Existing and new automated tests passed | PASS | 36 passing tests locally and from the restored archive |
| Dependency compatibility checked | PASS | pip check exit 0 and no changes to requirements |
| Streamlit initialization remains functional | PASS | AppTest plus HTTP 200 on both endpoints |
| Git changes reviewed | PASS | 44 milestone files compared against staged bytes, diff and scope checked |
| V0.2.0 milestone commit created | PASS | Local commit `b711206f5ac45aab4581840a6425b8e34e099828` |
| Annotated v0.2.0 tag created | PASS | Git object type `tag`, peeled target matches milestone |
| V0.2.0 ZIP checkpoint verified | PASS | CRCs, commit comment, contents and repeatable restore |
| SHA-256 checksum recorded | PASS | Neighboring receipt and project state match the archive |
| No unauthorized global modifications | PASS | Project writes, temporary check files and scoped Git settings only |
| No premature model training or later-phase work | PASS | Phase 04 implemented, model and future phases remain pending |

## Test Results

| Command or check | Observed outcome |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pip check` | Exit 0, no broken requirements |
| `.\.venv\Scripts\python.exe -m compileall -q app.py src scripts tests` | Exit 0 |
| `.\.venv\Scripts\python.exe -m pytest -q` | Exit 0, 36 passed, 0 failed, 0 skipped and 0 warnings after Windows temporary-directory access was granted |
| `python -m scripts.data.pipeline` and `--check` | Both exit 0, all 14 artifacts verified |
| Streamlit headless on ephemeral loopback | HTTP 200 on `/` and `/_stcore/health`. The approved rerun exited 0 and confirmed temporary server cleanup |
| Notebook and figures | Four code cells executed locally. Four SVGs parsed |
| Fresh ZIP restore | Notebook recovered the checkout and reran the pipeline. `python -B -m pytest -q -p no:cacheprovider` exited 0 with 36 passed in the extracted project |

The first restricted baseline test run had a cache warning and temporary cleanup error. The first full run under that sandbox passed 34 tests and had one temporary-directory setup error and two pytest cache warnings. The first HTTP smoke reached both endpoints and hit a sandbox process termination error. The approved reruns passed and stopped both temporary servers.

## Academic Evidence

[French dataset report](DATASET_ENGINEERING.md) with source citations and measured statistics. [Quality JSON](../../evaluation/metrics/dataset_quality.json) and [split JSON](../../evaluation/metrics/split_statistics.json) carry the computed evidence. The four generated figures show [intent counts](../../evaluation/figures/intent_classes.svg), [split counts](../../evaluation/figures/dataset_splits.svg), [text length](../../evaluation/figures/text_lengths.svg) and [recipe metadata completeness](../../evaluation/figures/recipe_completeness.svg).

## Version Checkpoint

- Version `0.2.0`, branch `main`, milestone commit `b711206f5ac45aab4581840a6425b8e34e099828` and annotated tag `v0.2.0`.
- Mealora_AI_V0.2.0.zip, 118,304 bytes. SHA-256 receipt.
- SHA-256 `a7e12a19df5891a1839d4bb056a37d2cabc638c2dc7984b7b796fcddd8fc2768`.
- ZIP CRCs, required and prohibited entries, commit comment and all 75 file bytes matched. The archive includes the original and processed datasets.
- The milestone was committed from a reviewed index with no unstaged or untracked files. This continuation report records the ZIP evidence after tagging.

## Security and Quality

Scanned all 44 milestone changes for common credential signatures, email addresses and phone-like patterns. The scan produced no matches. The original corpora were written without using private records. Git ignore checks confirmed that unreviewed raw files and local version archives are excluded. The Phase 03 tag and archive were preserved. No global configuration was changed and the repository has no configured remote.

## Next Phase

Phase 05 is pending explicit approval. Prepare and verify the local and Colab TensorFlow/Keras environments. Adapt TextVectorization on training text, verify padding and OOV behavior, encode labels with the fixed mapping, document training configuration, choose settings using validation, then evaluate the frozen test and separate challenge.
