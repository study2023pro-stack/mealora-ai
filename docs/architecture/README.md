# Mealora AI architecture

Phase 07 connects the V6 Streamlit application to the Phase 06 chat, recipe and planning services. It uses the validated Phase 04 catalog, the Phase 05 inference API and the Phase 05B experimental intent artifact.

## Backend flow

1. The CLI and Streamlit pass text and an immutable session to `Chatbot.turn`. Streamlit keeps the returned session, chat turns and view state in a per-session `Workspace`. Its chatbot instance also lives in Session State.
2. The scope guard rejects external actions independently. The service loads the verified V0.3.1 artifact explicitly as an intent suggestion. Clearly expressed supported actions can use the deterministic route. Ambiguous requests need a compatible confident suggestion or clarification. The original standalone inference default is V0.3.0.
3. The recommendation layer applies meal, diet, ingredient, allergy, time, serving and budget constraints. It then ranks compatible options by pantry overlap and preferences, preserving source quantities and instructions.
4. The planner fills 21 slots with a deterministic variety preference and a reserve for the cheapest eligible remaining slots when using a weekly budget. It identifies any unfilled slots and consolidates ingredients in compatible units. Replacements are previewed and applied on confirmation.

| Boundary | Responsibility |
| --- | --- |
| `src/ai/` | Text processing, intent inference and model metadata contracts |
| `src/conversation/` | Context, intent routing and confidence-aware clarification |
| `src/recommendation/` | Constraint filtering and weighted ranking |
| `src/planning/` | Seven-day planning and ingredient consolidation |
| `src/ui/`, `app.py` | Streamlit views, Session State integration and presentation |
| `src/utils/` | Shared helpers as needed |

Price estimates scale each used quantity from the catalog batch, reconcile grams with kilograms and millilitres with litres, and round ingredient lines upward to two MAD decimals. Discrete and kitchen measures require the same unit. The weekly budget uses the sum of meal lines. Missing prices, incompatible units and unfilled slots keep full-budget verification unresolved. The catalog contains no observed prices or verified nutrition values. [Phase 06 report](../academic/PHASE_06_IMPLEMENTATION.md).

## Streamlit workspace

- `theme.py`, `navigation.py` and `components.py` handle the shell, tokens and shared cards. Views use native forms, buttons, chat input, segmented controls and download controls.
- `state.py` owns workspace state and synchronizes shopping quantities when the plan changes. `backend.py` calls the services, updates the weekly constraint, reads estimates and writes CSV.
- The planner retains the current menu when the weekly constraint changes. The replacement service requires a new plan when its saved constraints differ from the active constraints. It previews a replacement before applying it to a single slot.
- The web checklist starts from all filled slots. `planning/shopping.py` aggregates normalized ingredient and compatible units, merges manual quantities, and persists checks and removals on unchanged rows. A plan removal suppresses that row until its plan quantity changes. The CLI retains its existing ingredient-name pantry display.
- Recipe pagination is stored on `Workspace` so native widget cleanup does not lose the selected results page. The plan exporter estimates each slot using current prices, and the checklist exporter writes its full current inventory. Text fields that spreadsheet software could interpret as formulas are marked as literal text.

Raw sources live under `data/raw/`. Git includes the three explicitly allowlisted original inputs for offline reproduction. Processed CSV/JSONL and reference data live under `data/processed/` and `data/reference/`. The versioned Keras artifact is tracked alongside its lineage in `models/` and its evaluation in `evaluation/`. [Data provenance](DATA_PROVENANCE.md), [Model card](MODEL_CARD.md).

## Python and model dependency path

- Phase 03 uses the installed CPython 3.12 x64 runtime and a clean project-local environment. Streamlit and pytest are the direct Phase 03 dependencies. Streamlit 1.58.0 hit Windows error 206 while extracting bundled templates under the approved project path. Streamlit 1.56.0 precedes that wheel layout. The project uses that pin and keeps the Windows path settings intact. [Streamlit release notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2026).
- Phase 05 pins TensorFlow 2.21.0 and Keras 3.16.0. PyPI lists CPython 3.12 x86-64 wheels for Windows and Linux. The project uses CPU on native Windows. [TensorFlow wheel files](https://pypi.org/project/tensorflow/2.21.0/#files), [TensorFlow installation guide](https://www.tensorflow.org/install/pip).
- scikit-learn provides training and evaluation metrics. Matplotlib renders the figures. Both are development dependencies. The notebook records how to reproduce training on Colab. [Model architecture](MODEL_ARCHITECTURE.md).
- Keep preprocessing fitted on training data and preserve the vectorization settings alongside model lineage. Verify artifact provenance and use safe loading for trusted model files.
