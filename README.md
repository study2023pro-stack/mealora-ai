# Mealora AI

Mealora AI is an academic meal-planning chatbot project.

> Développer un chatbot qui accompagne les utilisateurs dans la planification de leurs repas selon leurs préférences alimentaires, leur budget, les ingrédients disponibles et leurs habitudes. Il peut proposer des recettes et construire un menu hebdomadaire.

## Current implementation

Mealora AI v0.6.0 is the verified local checkpoint for the five-page Streamlit workspace. Search 30 catalog recipes, open full recipe details, adjust the weekly MAD budget, confirm individual meal replacements and download the meal plan or shopping list as CSV. [Project state](PROJECT_STATE.md), [Phase 08 report](docs/academic/PHASE_08_IMPLEMENTATION.md).

The app uses experimental BiLSTM v0.3.1 for guarded intent suggestions. On the same 95 synthetic English messages, v0.3.1 scored 78.95% accuracy versus 49.47% for v0.3.0. Both Phase 05B performance targets were missed. Standalone inference defaults to v0.3.0. [Phase 05B report](docs/academic/PHASE_05B_REPORT.md).

Diet, exclusions, allergies, pantry ingredients and cooking habits are managed through chat. The catalog has no sourced nutrition or observed market prices. Budget verification requires compatible ingredient prices for all quantities. Shopping shows the full quantities needed for the filled slots so you can check them against your pantry. Verify ingredient labels and cross-contact independently. [Architecture](docs/architecture/README.md).

### Try the chatbot backend

```powershell
.\.venv\Scripts\python.exe -m scripts.chatbot
.\.venv\Scripts\python.exe -m scripts.chatbot --demo
```

Try `Suggest a vegetarian dinner for three without tomatoes` or `Build a seven-day vegetarian meal plan`. To check a meal budget, provide the ingredient prices you use, for example `prices: red lentil = 25 MAD / 1 kg; carrot = 2 MAD / 1 piece`. An incomplete price list leaves the complete cost unverified. The demo prices are synthetic.

For Python integrations, instantiate `Chatbot()` and a separate `Session()` per user session. Call `response, session = chatbot.turn(message, session)` on each turn. Retain the returned session and use the structured response for presentation. Reply `confirm` to apply a previewed meal replacement, `cancel` to discard it, or `reset` to clear the session.

The app stores username, conversation, plan and shopping edits in the current browser session. New conversation clears chat history and keeps saved preferences and the plan. Settings provides a confirmed full reset. [Academic deliverables](docs/academic/REQUIREMENTS.md).

## Windows setup

Use PowerShell from the project root. CPython 3.12 x64 is the reference environment. If the Windows Python launcher is unavailable, use the full path to an installed Python 3.12 executable to create the virtual environment.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Use the development requirements for training, evaluation, notebook reproduction and tests. They include the runtime requirements. The model runs on CPU. [Architecture and Windows setup details](docs/architecture/MODEL_ARCHITECTURE.md).

### Start the app

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501). Use Ctrl+C in the terminal to stop the server.

From a Linux project checkout, use Python 3.12, install `requirements.txt` into the chosen environment, then run `python -m streamlit run app.py`. The app loads both local data and the selected Keras bundle using repository-relative paths. Linux installation, hosted resource limits and Colab execution are unverified. [Phase 08 readiness review](docs/academic/PHASE_08_IMPLEMENTATION.md).

### Run checks

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m compileall -q app.py src scripts tests
.\.venv\Scripts\python.exe -m pytest -q tests
.\.venv\Scripts\python.exe -m pytest -q tests/integration/test_phase08_qa.py
```

### Rebuild and verify the datasets

From the project root, use the following commands with the tracked source data. The first command regenerates the deterministic outputs. The second verifies every output byte and the frozen test checksum.

```powershell
.\.venv\Scripts\python.exe -m scripts.data.pipeline
.\.venv\Scripts\python.exe -m scripts.data.pipeline --check
```

The pipeline runs offline and uses the Python standard library. The [notebook](notebooks/01_dataset_engineering.ipynb) reproduces the analysis. Source decisions and dataset rights are recorded in [data provenance](docs/architecture/DATA_PROVENANCE.md). See the [dataset schema](docs/architecture/DATA_SCHEMA.md) and [NLP pipeline](docs/architecture/NLP_PIPELINE.md) for field contracts and the model handoff.

### Run or reproduce intent classification

The prediction commands use the bundled classifier by default. To predict using a locally trained bundle, pass `--bundle exports/phase05-run`.

```powershell
.\.venv\Scripts\python.exe -m scripts.ai.predict
.\.venv\Scripts\python.exe -m scripts.ai.predict --verify-reload
.\.venv\Scripts\python.exe -m scripts.ai.train --output exports/phase05-run
.\.venv\Scripts\python.exe -m scripts.ai.evaluate --bundle exports/phase05-run
.\.venv\Scripts\python.exe -m scripts.ai.run_notebook
```

Use a new output directory for training. Evaluation reads the finalized bundle and creates separate frozen-test and challenge reports. The [deep learning notebook](notebooks/02_deep_learning_training.ipynb) includes the CPU Colab procedure using the release ZIP and its checksum. The [model card](docs/architecture/MODEL_CARD.md) describes the confidence policy and pilot limitations.

### Reproduce the Phase 05B experiment

```powershell
.\.venv\Scripts\python.exe -m scripts.data.intent_v031 --check
.\.venv\Scripts\python.exe -m scripts.ai.recovery train --output exports/phase05b
.\.venv\Scripts\python.exe -m scripts.ai.recovery evaluate --output exports/phase05b
.\.venv\Scripts\python.exe -m scripts.ai.recovery figures --output exports/phase05b
```

Use a new output directory. Evaluation is locked to one attempt per bundle. Load the saved candidate explicitly with `load_model(version="0.3.1")`. [Phase 05B notebook](notebooks/03_phase05b_recovery.ipynb).

## Repository guide

| Path | Purpose |
| --- | --- |
| `app.py`, `.streamlit/` | Streamlit entry point and theme |
| `src/` | AI, conversation, recommendation, planning, UI and utilities |
| `data/`, `models/`, `notebooks/` | Datasets, model artifacts and metadata, and Colab work |
| `assets/`, `exports/` | Application assets and generated meal-plan exports |
| `tests/`, `scripts/`, `evaluation/` | Tests, development scripts, metrics and figures |
| `docs/`, `versions/` | Architecture, academic documentation, screenshots and local milestone archives |

Record future sources in the [provenance audit](docs/architecture/DATA_PROVENANCE.md). The release [model metadata](models/metadata/model_metadata.json) contains the selected experiment, lineage, confidence policy and artifact integrity.

Read [AGENTS.md](AGENTS.md) and project state before work. Run the relevant checks, document verified changes in the state and changelog, and make a reviewed local commit. Published milestones, external services and later phases require approval.
