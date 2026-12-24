# Mealora AI project state

## Project identity

Mealora AI is an academic meal-planning chatbot project.

## Approved scope

A conversational assistant for ingredient, preference and budget-aware recipe recommendations in MAD and seven-day meal planning. Approved enhancements are context, recipe cards and exploration, shopping lists, sourced nutrition, export and a responsive interface.

## Current architecture

The Phase 07 Streamlit workspace integrates the BiLSTM-backed Phase 06 conversation service, catalog ranking, MAD estimates and weekly planning. It adds recipe details, a session-scoped shopping checklist, CSV download and settings. The CLI remains available for backend demonstrations. [Architecture](docs/architecture/README.md), [Academic requirements](docs/academic/REQUIREMENTS.md).

## Current version and phase

- Verified project version `0.6.0`
- Phase 07, Professional Streamlit UI/UX, is complete.
- V0.5.0 passed functional and Chrome acceptance at 1366 × 768, 1920 × 1080 and 390 × 844. The annotated tag and local checkpoint passed isolated recovery.
- Phase 06 local technical milestone and checkpoint recovery **PASS**. The v0.3.1 intent model remains experimental.
- Phase 08 application verification and isolated checkpoint recovery passed for `0.6.0`. [Phase 08 report](docs/academic/PHASE_08_IMPLEMENTATION.md).

## Completed tasks

- Verified the approved workspace was empty and confirmed the two original academic PDFs in its parent directory were unchanged by comparing before and after SHA-256 digests.
- Created the V1.1 layout, engineering and academic documentation, and the initialization-only screen.
- Provisioned CPython 3.12.16 x64 in `.venv` and verified 40 installed dependency pins, including Streamlit 1.56.0 and pytest 9.0.2. The environment uses pip 26.3.
- Initialized local Git on `main` with Git 2.56.0.windows.1. Reviewed 39 project files, checked 20 ignored and 5 trackable example paths, and found no common credential signatures.
- Committed the foundation, created the annotated `v0.1.0` tag and verified the tagged ZIP and checksum.
- Reverified the v0.1.0 tag and the SHA-256, CRCs, commit comment and all 38 exported files of its checkpoint before Phase 04 changes.
- Created 360 validated AI-assisted English intent examples (30 per class), 30 separate challenge messages and 30 original recipes. The sources are pinned in [the provenance manifest](data/reference/dataset_sources.json). The [source audit](docs/architecture/DATA_PROVENANCE.md) records external exclusions and local usage rights.
- Created supervised splits of 252 training, 54 validation and 54 test rows. All 12 classes occur in each split. The split and challenge audit found no shared IDs, groups, known families, normalized strings or detected lexical near-duplicates. Test SHA-256 `d1b26edc6b4984a0be0b60c2bd779f80fe28dceb77b944c7b49975cbe0686edf`.
- Validated all 30 recipes and 154 ingredient entries with 65 distinct canonical ingredients. Ingredient quantities and units cover all 154 entries. Recipe nutrition and MAD costs are unknown. The 65 reference price rows are explicitly unpriced.
- Produced an offline build and validation pipeline, four analysis figures and a dataset notebook. Executed the four code cells locally on CPython 3.12.16. Colab execution is **UNVERIFIED**.
- Verified the annotated v0.2.0 tag and archived release, then executed the notebook and all 36 tests from an independent temporary restore. See the [Phase 04 verification report](docs/academic/PHASE_04_VERIFICATION.md).
- Trained three CPU BiLSTM configurations. Selected the faster Adam candidate with validation macro F1 0.3494. It reached 19/54 accuracy (35.19%) and macro F1 0.3272 on the frozen test.
- Serialized and reloaded the selected model with max absolute probability difference 0. Recorded the 30-message challenge separately and reproduced all nine notebook code cells locally, resuming from the frozen training bundle.
- Phase 05B froze 1,205 train, 96 validation and 95 test examples plus a 32-message challenge. Three bounded CPU experiments selected the 0.7405 validation macro F1 candidate. New test accuracy was 75/95 and macro F1 0.7909, versus 47/95 and 0.4653 for v0.3.0 on the same test. [Phase 05B report](docs/academic/PHASE_05B_REPORT.md).
- Phase 06 implemented the hybrid chat service, immutable session state, ranked recommendations, MAD cost estimates, shopping quantities and a seven-day planner with confirmed meal replacement. [Phase 06 report](docs/academic/PHASE_06_IMPLEMENTATION.md).
- Phase 07 implemented the five V6 pages and session-scoped interactions. [Phase 07 report](docs/academic/PHASE_07_IMPLEMENTATION.md).

## Verified test results

Phase 07 passed 80 tests with 21 Keras masking warnings. Both frozen data checks, dependency integrity, Python compilation and 12 Phase 06 demonstrations passed. The restored checkpoint passed all 80 tests and both data checks. Its 12 demonstration records matched the Phase 06 evidence byte-for-byte. The restored Streamlit root and health endpoint returned HTTP 200.

Phase 08 passed 122 tests, including 29 independent application QA checks, with 78 Keras masking warnings. Both frozen data checks, dependency integrity, bytecode compilation, Chrome at all three requested viewports and Streamlit smoke passed. The twelve Phase 06 demonstrations reproduced the existing evidence byte-for-byte. [QA evidence](docs/qa/phase08-results.json).

Phase 06 passed 72 tests with 15 Keras masking warnings and 12 of 12 functional demonstrations. Both frozen data checks, dependency integrity and Streamlit HTTP smoke passed.

Phase 05B passed 50 tests with 12 Keras masking warnings. Dataset byte verification, fresh-process model reload and all four local notebook evidence cells passed.

Phase 05 passed 46 tests with 0 failures, 0 skips and 9 Keras masking warnings. Compilation, dataset byte verification and `pip check` exited 0. Both Streamlit endpoints returned HTTP 200 and the rerun stopped its isolated process tree and closed its loopback port. [Phase 05 verification](docs/academic/PHASE_05_VERIFICATION.md).

Phase 04 checks used the existing project environment. No dependencies were added.

| Check | Verified result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pip check` | Exit 0, no broken requirements |
| `.\.venv\Scripts\python.exe -m compileall -q app.py src scripts tests` | Exit 0 |
| `.\.venv\Scripts\python.exe -m pytest -q` | Exit 0 after Windows temporary-directory access was granted, 36 passed, 0 failed, 0 skipped, 0 warnings |
| `.\.venv\Scripts\python.exe -m scripts.data.pipeline` and `--check` | Both exit 0, byte-verified 14 generated artifacts |
| Local Streamlit smoke | Exit 0 on the approved rerun. HTTP 200 from `/` and `/_stcore/health`. Both temporary smoke servers were stopped and the ports were closed |
| Notebook and figures | Four code cells executed and four SVG files parsed locally |

The initial sandbox test run passed 34 tests and hit a fixture setup error and two cache warnings from Windows temporary-directory restrictions. The first HTTP smoke reached both endpoints and could not terminate the server inside the sandbox. The approved rerun cleaned up both temporary servers and passed.

### Phase 03 verification history

| Check | Verified result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pip check` | Exit 0, no broken requirements |
| `.\.venv\Scripts\python.exe -m compileall -q app.py src tests` | Exit 0 |
| `.\.venv\Scripts\python.exe -m pytest -q` | Exit 0, 11 passed, 0 failed, 0 skipped |
| `.\.venv\Scripts\python.exe -m streamlit run app.py --server.headless true --server.address 127.0.0.1 --server.port 8501` | HTTP 200 from both `/` and `/_stcore/health`. The temporary process tree was stopped and port 8501 was confirmed closed. |

The first package install hit Windows error 206 while unpacking Streamlit 1.58.0. A clean environment and Streamlit 1.56.0 resolved it. Windows sandbox restrictions also blocked temporary-file and process cleanup in the first checks. The approved rerun completed without test warnings and confirmed server cleanup.

## Pending tasks

Public deployment requires separate Phase 09 approval. Linux installation and Google Colab execution remain **UNVERIFIED**.

## Technical decisions

- The Python launcher and a working PATH interpreter were unavailable. The installed 64-bit CPython 3.12.16 runtime was used for the project-local environment. Streamlit and pytest are the only direct Phase 03 dependencies. The pinned environment was verified on Windows.
- Streamlit 1.56.0 installed at the approved path without a Windows long-path setting change. Streamlit added the bundled templates that hit the limit in 1.57.0. [Streamlit release notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2026#version-1570).
- TensorFlow 2.21.0 and Keras 3.16.0 ran in the existing Windows CPython 3.12.16 environment with NumPy 2.5.5 and Pandas 3.1.2. The official wheel installed offline with a temporary short drive mapping. Native Windows training used CPU. Colab and deployment environments remain unverified. [TensorFlow release files](https://pypi.org/project/tensorflow/2.21.0/#files), [TensorFlow installation guide](https://www.tensorflow.org/install/pip).
- Raw datasets remain local until their size, licensing and redistribution terms are reviewed.
- Phase 04 uses an offline standard-library pipeline. Git allowlists only the three original raw files. English is the sole supported intent-data language. The pilot datasets are smaller than the suggested targets, and no external corpus, prices or nutrition values were imported.
- BiLSTM tokenization uses 24 tokens and a 2,000-entry cap with 868 learned vocabulary entries, including padding and OOV. The learned ID order is stored in the Keras layer configuration. Validation selected the final model and used the 0.60 confidence fallback before held-out scoring. [NLP contract](docs/architecture/NLP_PIPELINE.md), [Model metadata](models/metadata/model_metadata.json).

## Known limitations

The pilot data are synthetic, with no independent human evaluation or recipe cooking trials. The validation F1 target of 0.75 was missed, and only 2 of the 8 accepted original frozen-test predictions were correct at threshold 0.60. The catalog lacks observed prices and sourced nutrition. Pantry matching records ingredient names, and the web shopping checklist shows required quantities.

The experimental Phase 05B threshold accepted 58 of 95 new test messages, with 8 errors. It confidently assigned intents to 3 unsupported or out-of-domain challenge requests. Phase 06 uses independent scope checks, clarification and explicit confirmation before applying a replacement.

## Blockers

No unresolved blocker for CPU training, frozen evaluation or inference. The aspiration of dependable classification remains unmet. The first TensorFlow install and the first Unicode model save were recovered through the verified wheel and built-in Keras vocabulary configuration. [Phase 05 verification](docs/academic/PHASE_05_VERIFICATION.md).

## Next action

Phase 09 starts only after explicit approval.

## Latest milestone

Verified on December 23, 2026.

- Annotated tag `v0.6.0` at `1c508dac4f33d460b8a685433b56e8a239bde7e6`.
- ZIP checkpoint and SHA-256 receipt. The archive is 3,207,834 bytes. SHA-256 `1417cc3ac14978ba888e3915ea270017dbe3498db21596e40c68b849d3e2b9ae`.
- All 182 archive files matched the tagged Git blobs. Isolated recovery passed 122 tests, both frozen dataset checks, all twelve byte-identical demonstrations and both local Streamlit HTTP checks. The server stopped, its port closed and the recovery directory was removed. [Recovery evidence](docs/qa/phase08-results.json).

### Previous milestone v0.5.0

Verified on December 23, 2026.

- Annotated tag `v0.5.0` at `67392b0a06fe434bfd80ba9ac1aab25f787372fc`.
- ZIP checkpoint and SHA-256 receipt. SHA-256 `eed5a89a9dda89c73cbb97369e0b83915fa44892f7d90cddaedd96a855e73986`.
- The ZIP CRCs, exclusion manifest, tag commit reference and all 179 archived Git blobs matched. Recovery passed from a short Windows temporary path after four fixture writes exceeded the path limit in the initial workspace-local restore. The recovery tree was removed. Earlier ZIPs still match their receipts. [Phase 07 verification](docs/academic/PHASE_07_IMPLEMENTATION.md).

### Previous milestone v0.4.0

- Annotated tag `v0.4.0` at `a4591b6ee8863c9051da47f8ea9d0b9572857792`.
- ZIP checkpoint and SHA-256 receipt. SHA-256 `85e1c9ba9048b279f2b87f33a0a921c7ffb3b3064812e36da5b94ad1c25f9fed`.
- CRCs and all 158 exported Git blobs matched. A fresh temporary recovery verified both frozen datasets, all 72 tests and twelve functional demonstrations. The restored demo output matched the tagged evidence byte-for-byte and temporary verification files were removed. [Phase 06 verification](docs/academic/PHASE_06_IMPLEMENTATION.md).

### Previous milestone v0.3.0

- Annotated tag `v0.3.0` at `478ea303c8f12efb5588258038274995420c2417`.
- ZIP checkpoint and SHA-256 receipt. SHA-256 `c2d80e2fedf335d77f7f29b1e81b461f6e7ba966e4a2fa2507f63c1db627fc4a`.
- ZIP CRCs, commit reference and all 111 exported files verified against the tagged Git tree. Fresh recovery verified exact model probe scores and all 14 dataset artifacts. All 46 tests passed with 9 Keras warnings. The temporary recovery directory was removed.
- This documentation records verification after tagging. [Phase 05 verification report](docs/academic/PHASE_05_VERIFICATION.md).

### Previous milestone v0.2.0

- Annotated tag `v0.2.0` on `main` at commit `b711206f5ac45aab4581840a6425b8e34e099828`.
- Archive Mealora_AI_V0.2.0.zip and SHA-256 receipt.
- SHA-256 `a7e12a19df5891a1839d4bb056a37d2cabc638c2dc7984b7b796fcddd8fc2768`.
- Archive integrity, commit comment and all 75 exported Git blobs verified. The checkpoint contains both original and processed datasets. The notebook and all 36 tests passed from a fresh temporary restore.

### Previous milestone v0.1.0

- Annotated tag `v0.1.0` on `main`.
- Initialization commit `f2b811e440b271aeb22bbb400057ab6eb01f539f`.
- Archive Mealora_AI_V0.1.0.zip, with a SHA-256 receipt.
- SHA-256 `8edb68d892521cb6442e73c2a3ba2fb42a8cbdf4d16834c75ad5f2387a59f4ea`.
- ZIP integrity, the tag’s commit comment, the exclusion manifest and all 38 exported files verified. Git’s CRLF conversion was disabled only for the export so file bytes match the tagged blobs.

## Official roadmap

| Phase | Name | Status |
| --- | --- | --- |
| 00 | Requirements Analysis | Approved before this phase |
| 01 | Product Scope Approval | Approved before this phase |
| 02 | Architecture and Planning | Approved before this phase |
| 03 | Project Initialization | PASS |
| 04 | Dataset Engineering | PASS |
| 05 | Deep Learning Development | PASS (local technical milestone) |
| 05B | AI Performance Recovery | Technical PASS, two quality targets missed |
| 06 | Core Application Engine | PASS (local checkpoint restored) |
| 07 | UI/UX Implementation | PASS (local checkpoint restored) |
| 08 | Testing and Optimization | PASS (local checkpoint restored) |
| 09 | Public Deployment | PENDING |
| 10 | Academic Deliverables | PENDING |
| 11 | Final Defense Preparation | PENDING |

`PASS` verified successfully. `FAIL` tested and unsuccessful. `PENDING` incomplete. `BLOCKED` waiting on a dependency. `UNVERIFIED` implemented or reported without confirmation.
