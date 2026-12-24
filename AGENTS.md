# Mealora AI engineering instructions

Mealora AI is an academic meal-planning chatbot project.

> Développer un chatbot qui accompagne les utilisateurs dans la planification de leurs repas selon leurs préférences alimentaires, leur budget, les ingrédients disponibles et leurs habitudes. Il peut proposer des recettes et construire un menu hebdomadaire.

## Academic and product scope

- Collect and document suitable datasets, then clean, tokenize and encode the text.
- Train and evaluate a genuine LSTM or Transformer and integrate the trained model into a conversational application with an interactive Streamlit interface.
- Deliver a reproducible Google Colab notebook, datasets and sources, complete source and requirements, technical PDF report, GitHub repository, public Streamlit application link, PowerPoint and live demonstration. Follow [the academic checklist](docs/academic/REQUIREMENTS.md).
- Plan personalized and ingredient-based recipe recommendations, MAD budget estimates, dietary preferences and exclusions, and seven-day meal plans.
- Approved enhancements include conversational context, interactive recipe cards, a recipe explorer, shopping lists, sourced nutrition, meal plan export and a custom responsive UI.

## Architecture and repository conventions

- Use Python, Streamlit, Session State and CSS where needed. Keep `app.py` as the entry point and `src/` modular across AI, conversation, recommendation, planning, UI and utilities.
- Use TensorFlow/Keras with TextVectorization, embeddings, a bidirectional LSTM, Dense and Dropout layers, softmax intent classification and confidence-aware clarification. Validate the choice against real data and results.
- Use Pandas, NumPy, scikit-learn, Matplotlib and Seaborn with CSV/JSON. Use constraint filters and weighted ranking for ingredients, estimated MAD costs and diet, then consolidate ingredients during weekly planning.
- Use Colab for reproducible training, Git/GitHub for source control, Streamlit Community Cloud for the intended public deployment and pytest for tests.
- Keep datasets under `data/`, model artifacts and metadata under `models/`, notebooks under `notebooks/`, images/icons/styles under `assets/`, and operational code under `scripts/`. Use `tests/unit/` and `tests/integration/`. Store evidence under `evaluation/`, documentation under `docs/`, generated meal plans under `exports/` and local checkpoint archives under `versions/`.
- Keep the approved single application architecture. Ollama, React, Next.js, Supabase, paid AI APIs, authentication, payments, separate backend APIs, microservices and unnecessary databases are outside scope.

## Always

- Read [PROJECT_STATE.md](PROJECT_STATE.md) before starting work. Inspect relevant files, protect user work and preserve verified behavior.
- Stay within the approved phase. Use simple modular Python, PEP 8 conventions, type hints where appropriate, validated inputs and portable paths composed with `pathlib`.
- Keep runtime and development dependencies separate and pinned. Use the project-local virtual environment and free tooling.
- Run relevant tests, record actual results and limitations, document significant decisions, and update project state and the changelog.
- Attribute datasets, borrowed work and pretrained assets. Record sources, versions, licenses, processing and redistribution restrictions before use. Report real training and evaluation evidence.
- Minimize personal data, keep secrets local, review files before staging and load model artifacts only from trusted, verified sources. Source nutrition values, label MAD prices as estimates and avoid allergy safety guarantees.
- Make atomic local commits from reviewed staged files. Run the acceptance checks before tagging a milestone. Create an annotated semantic version tag and a local ZIP corresponding to that tag. Verify ZIP integrity and contents, record its SHA-256 and preserve existing checkpoints.

## Ask first

- Obtain approval for changes to the approved AI architecture, major new technologies, essential product scope, removing existing functionality or overwriting important files.
- Obtain approval before external publication or pushing to a remote, and before starting the next project phase.

## Never

- Fabricate AI output, metrics, test evidence or dataset provenance. Hardcoded replies cannot substitute for required AI functionality.
- Commit secrets, private documents or personal data. Avoid unsafe deserialization, unauthorized transfers, destructive Git operations and changes to unrelated files.
- Introduce paid dependencies or move into a later phase without approval.

Use concise English for source code, technical documentation and engineering instructions. Use French for final academic deliverables where appropriate.

## Definition of done

The approved deliverables exist and work through their normal entry points. Relevant checks pass, evidence and limitations are recorded, project state and changelog are current, and Git changes contain only reviewed project files. A milestone additionally requires its verified annotated tag and checkpoint archive.
