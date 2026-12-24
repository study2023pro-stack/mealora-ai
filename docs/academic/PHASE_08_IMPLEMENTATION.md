# Phase 08 — Final testing, optimization and release readiness

**Overall status PASS.** All 45 acceptance criteria passed for the v0.6.0 local release. The five V6 pages, forest-and-cream palette, Concept B logo and hybrid conversation architecture remain in use. Additional cost was **0 MAD**.

## Verified baseline

The working tree began clean on `main` at `467dabbbf3433a9bfb4b1579ab6c6183442c32f4`. The annotated `v0.5.0` tag points to `67392b0a06fe434bfd80ba9ac1aab25f787372fc`. Its 179 archived files matched the tagged export. CRC and SHA-256 checks passed for all five prior archives. The v0.5.0 SHA-256 is `eed5a89a9dda89c73cbb97369e0b83915fa44892f7d90cddaedd96a855e73986`. Both model files and frozen datasets matched the release baseline. The baseline suite passed 80 tests with 21 Keras masking warnings.

## Findings and corrections

| Finding | Cause and correction | Regression evidence |
| --- | --- | --- |
| Generic meal-plan budget applied per meal | Budget parsing saw “a meal” before the plan scope. Explicit weekly routes now pass the planner period into parsing. | The plan request saves a weekly budget and leaves unknown prices unresolved. |
| Malformed budgets and price entry | Numeric matching could accept fragments or fall through without useful clarification. An empty parsed price ingredient was indexed directly. Numeric boundaries and validation now return clarification. | Invalid numeric forms, negative budget, missing period and empty price identifier. |
| “No more than” rejected a budgeted dinner | The exclusion grammar interpreted the cap as an ingredient exclusion. It now recognizes the cap as a budget expression. | Unknown priced options remain unverified for a cap phrased this way. |
| Allergy could be lost during a pending replacement | The edit path canceled the candidate without setting the unresolved-allergy guard. It now pauses meal actions pending a supported allergen. | A later meal request remains blocked and the existing plan stays unchanged. |
| Unsupported questions could produce a plan or alter state | Medical-diet terms lacked a scope rule, and a read-only nutrition query could persist its mentioned meal type. Both paths now preserve active constraints. | Medical-diet and nutrition scenarios verify an unsupported response and unchanged session. |
| Recipe pagination reset on return | Streamlit removed the missing widget key while the detail page was open. The page selection now lives in the session workspace. | The fourth results page survives a detail round trip. |
| Plan CSV used old price estimates | The planner displays current prices while the export read stored slot estimates. Both now use current prices. | New compatible prices update the exported subtotal and its partial status. |
| Shopping CSV was missing | Added a download for the current checklist with ingredient, quantity, unit and checked state. Unknown quantities stay blank. | Column and amount assertions, plus a leading spreadsheet prefix treated as literal text. |
| Input borders had insufficient contrast | The original outline measured 1.91:1 against cream and 2.05:1 against white. The adjusted color measures 3.28:1 and 3.53:1 respectively. | CSS color and focus reviewed in installed Chrome. [WCAG 2.2](https://www.w3.org/TR/WCAG22/) |

Budget QA covered zero, negative, malformed and missing amounts, exact inclusion at 11.40 MAD and exclusion at 11.39 MAD with synthetic fixtures, weekly limits, partial pricing, incompatible units, scaled servings and infeasible menus. Unknown costs never establish budget compliance. No market prices were added. The browser checklist uses all needed quantities and leaves pantry deduction to the user. The existing CLI identifies its name-based pantry omission in its response.

## Application QA and model behavior

The full suite passed **122 tests**, comprising the existing 80, thirteen added regressions and 29 independent Phase 08 QA checks. The QA module exercised 26 newly authored scenarios through the real service with the v0.3.1 model available, one controlled transient model-load failure with real recovery, one injected confidently wrong suggestion, and one normalized duplicate check against both frozen test and challenge sets. It covers preferences, conflicting constraints, context, confirmed and canceled replacements, medical and nutrition scope, budget handling and supported allergy screening.

Application QA results measure behavior of the complete request path. Saved classification metrics, thresholds and artifacts remain the frozen Phase 05 and 05B evidence. No training or held-out scoring was run in this phase. The existing pytest suite includes a scratch-model training/reload test.

The full suite reported 78 Keras masking warnings as the new QA scenarios exercised real inference. The installed Keras recurrent layers accept a mask even though the framework flags downstream mask propagation. Both models use a final BiLSTM state. On three short inputs per model, the maximum absolute difference was 0.0 between the implicitly masked padded input, the explicitly masked padded input and the corresponding trimmed sequence. Saved-probe and demo checks also passed. Warning handling and model files remain as verified.

## Performance

Windows 10 x64, AMD Ryzen 7 4800H, Python 3.12.16, TensorFlow 2.21.0, Keras 3.16.0 and Streamlit 1.56.0. TensorFlow reported CPU only.

| Local measurement | Samples | Median | Max |
| --- | ---: | ---: | ---: |
| First assistant service turn, including TensorFlow import and model load | 1 | 6,852 ms | 6,852 ms |
| Warm assistant service turn, including inference and deterministic routing | 15 | 124.744 ms | 134.915 ms |
| Seven-day plan computation | 30 | 1.180 ms | 1.243 ms |
| Catalog search over 30 recipes | 50 | 0.057 ms | 0.086 ms |

Measurements used a fresh process and `perf_counter`. The catalog, documented prices and loaded inference bundles are already cached. Model loading stays lazy. Conversation, pricing, shopping and plan state stay session-local. No performance refactor was needed for the measured catalog and plan sizes.

The local Streamlit health endpoint became ready 1.241 seconds after process launch. Chrome rendered the welcome page 1.202 seconds after navigation, measured 8.480 seconds for the first plan response and 0.863 seconds for a warm help turn. The larger Python process peaked at 386,445,312 bytes of working set, about 369 MiB. Each Chrome timing comes from one run on loopback.

For repeat measurements, time the first `Chatbot.turn` with a new service and fresh `Session`. Repeat the same request 15 times using fresh sessions in the same process. Measure `build_week` 30 times with default preferences and `search_recipes` 50 times using `red lentil`. Start a separate Streamlit process, poll its health endpoint, and measure welcome and response completion in Chrome.

## Browser, accessibility and privacy

Chrome 159.0.8154.59 through Playwright rendered all five pages, a recipe detail and the populated shopping view at 1366 × 768, 1920 × 1080 and 390 × 844 without horizontal overflow. The browser checks exercised native keyboard focus and activation, sidebar collapse and restore, the chat composer, all 30 catalog cards, search and recipe details, plan replacement, both CSV downloads, shopping synchronization and settings reset. The final run observed zero console errors, page exceptions or off-origin browser requests. [QA evidence](../qa/phase08-results.json)

The accessibility review sampled text and non-text contrast, keyboard focus order, labels, control operation and horizontal overflow at the specified viewport widths. It uses WCAG 2.2 AA as the review reference. A complete assistive-technology audit remains outside this verification. Recipe and planner cards reuse the visible “View details” and “Replace” labels in their local context. [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

The app renders dynamic chat and shopping text through escaped Markdown. HTML rendering is limited to trusted local assets and catalog-derived classes. The shop CSV prefixes formula-like strings as literal text and escapes fields through the standard CSV writer. There are input bounds for chat, username, recipe search and manual shopping fields. Streamlit session state holds personal inputs and mutable workspaces. The app does not persist user sessions or require paid credentials. Repository paths resolve from local package locations. Model loading verifies the selected artifact hash and enables Keras safe mode. Streamlit usage statistics are disabled.

## Deployment and reproducibility

The app runs on CPU and uses the repository data, both tracked Keras bundles, pinned runtime requirements and `.streamlit/config.toml`. The standalone bundle is 1,056,669 bytes and the experimental bundle is 1,225,531 bytes. Git`s loose object store measured 3.22 MiB before implementation. The package pins passed `pip check' in the existing Windows environment. A clean Linux installation and Streamlit Community Cloud CPU and memory behavior remain **UNVERIFIED**. Prepare a Python 3.12 Linux environment and validate the pins, app entry point and cold model response before hosting. [Streamlit dependency documentation](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies) · [TensorFlow installation guide](https://www.tensorflow.org/install/pip)

The three notebooks cover dataset engineering, training and the Phase 05B experiment. The source and split manifests record synthetic English provenance, family separation across training, validation and test, the separately authored challenges and the frozen output hashes. TextVectorization fits on training text. The trained network uses an embedding, BiLSTM, Dense, Dropout and softmax. [Dataset provenance](../architecture/DATA_PROVENANCE.md) · [Model architecture](../architecture/MODEL_ARCHITECTURE.md)

| Existing held-out evidence | Accuracy | Macro precision | Macro recall | Macro F1 |
| --- | ---: | ---: | ---: | ---: |
| v0.3.0 on its original 54 examples | 35.19% | 0.3304 | 0.3333 | 0.3272 |
| v0.3.0 on the shared Phase 05B test of 95 | 49.47% | 0.4557 | 0.4970 | 0.4653 |
| Experimental v0.3.1 on the shared Phase 05B test of 95 | 78.95% | 0.8078 | 0.7902 | 0.7909 |

The standalone inference default is v0.3.0. The application explicitly uses the experimental v0.3.1. The English intent corpus remains synthetic, the catalog covers 30 recipes, pricing is incomplete, and no sourced nutrition is available. Ingredient screening uses declared recipe data and depends on labels and preparation. Dark mode remains visibly unavailable.

Colab remains **UNVERIFIED**. For the academic reproduction, select a CPU runtime with Python 3.12, upload the approved checkpoint and receipt specified by the dataset and training notebooks, and make an approved copy available at `/content/mealora` for Phase 05B. Run the data checks, confirm package resolution, and exercise evidence-only Phase 05B verification before any separately approved training run. Save actual outputs and comparison results. [Academic checklist](REQUIREMENTS.md)

## Release checks and acceptance matrix

Bytecode compilation passed for 66 Python files. Both frozen checks and dependency integrity passed. All twelve Phase 06 demonstrations reproduced the tracked evidence byte-for-byte. The test directory was removed. Local Streamlit returned HTTP 200 for `/` and `/_stcore/health`, then closed its server port.

Windows path limits prevented a compilation run that mirrored the full workspace tree under a temporary cache. Compiling to flat files in dedicated scratch space succeeded. The final tests and demos used short scratch paths and verified their directory cleanup.

Release execution paused for source inspection. After approval of the reviewed helper hashes, the 24-path manifest, staged whitespace and common credential signature checks passed. The annotated `v0.6.0` tag points to `1c508dac4f33d460b8a685433b56e8a239bde7e6`. Previous checkpoint receipts, trained models and frozen artifacts matched their verified baselines. Two empty scratch directories left by the early sandboxed tests were removed.

The local archive contains 182 files and is 3,207,834 bytes. CRCs, excluded paths, safe extraction paths, the tag reference and all archived blob bytes were verified. Its SHA-256 receipt records `1417cc3ac14978ba888e3915ea270017dbe3498db21596e40c68b849d3e2b9ae`.

Isolation checks used the verified Windows environment with Python assertions active. The recovered archive passed both frozen dataset checks and 122 tests, including the 29 Phase 08 QA checks, with the same 78 Keras warnings. All twelve Phase 06 demonstrations matched the archived evidence byte for byte. Streamlit returned HTTP 200 for `/` and `/_stcore/health`. The process stopped, its port closed and the short-path recovery directory was removed. [Machine-readable recovery evidence](../qa/phase08-results.json).

| # | Criterion | Status |
| ---: | --- | --- |
| 1 | V0.5.0 baseline | PASS |
| 2 | Previous checkpoints | PASS |
| 3 | Frozen datasets | PASS |
| 4 | Trained models | PASS |
| 5 | Approved V6 design | PASS |
| 6 | AI Assistant | PASS |
| 7 | Recipe Explorer | PASS |
| 8 | Meal Planner | PASS |
| 9 | Shopping List | PASS |
| 10 | Settings | PASS |
| 11 | Session isolation | PASS |
| 12 | AI scope safeguards | PASS |
| 13 | Clarification and confirmation | PASS |
| 14 | Dietary exclusion handling | PASS |
| 15 | Known-price budgets | PASS |
| 16 | Unknown-price budgets | PASS |
| 17 | Impossible constraints | PASS |
| 18 | Shopping quantities | PASS |
| 19 | Export correctness and safety | PASS |
| 20 | Regression suite | PASS |
| 21 | Backend demonstrations | PASS |
| 22 | Independent application QA | PASS |
| 23 | Keras warning investigation | PASS |
| 24 | Local performance | PASS |
| 25 | Desktop layout | PASS |
| 26 | Narrow layout | PASS |
| 27 | Keyboard review | PASS |
| 28 | Accessibility findings | PASS |
| 29 | Security and privacy review | PASS |
| 30 | Dependency integrity | PASS |
| 31 | Portable paths | PASS |
| 32 | Local Streamlit smoke | PASS |
| 33 | Free-host compatibility review | PASS |
| 34 | Academic reproducibility review | PASS |
| 35 | Colab status documented | PASS |
| 36 | Documentation | PASS |
| 37 | Release manifest | PASS |
| 38 | Staged whitespace and credential checks | PASS |
| 39 | Local implementation commit | PASS |
| 40 | Annotated tag | PASS |
| 41 | ZIP and SHA-256 receipt | PASS |
| 42 | Tagged archive contents | PASS |
| 43 | Isolated archive recovery | PASS |
| 44 | Recovery cleanup | PASS |
| 45 | Clean working tree | PASS |

The documentation-only closeout follows the implementation commit. The tag and ZIP identify the implementation snapshot.

## Phase 09 handoff

After approval, verify a clean Linux CPU install against the pinned requirements, record live cold inference and memory use on the free host, and check readiness for sharing the approved source and data. Public deployment and Colab reproduction remain outstanding academic deliverables and are tracked independently of the local checkpoint.
