# Mealora intent BiLSTM model card

**Version 0.3.0 · Academic pilot**

The model is designed to classify the primary intent in short English meal-planning messages and expose a confidence signal to later dialogue code. Its scope covers the 12 intents in the existing taxonomy. Recipe selection, allergy assurance, nutrition advice, budget calculation and menu construction are separate responsibilities. [Intent taxonomy](NLP_PIPELINE.md).

## Training and evaluation data

The AI-assisted synthetic English pilot has 360 supervised examples (252 train, 54 validation, 54 frozen test). Groups were split with seed 42. The challenge has 16 classification cases, six clarifications, four unsupported requests and four out-of-domain requests. The catalog has 30 recipes with unknown price and nutrition data. [Provenance](DATA_PROVENANCE.md).

## Evaluation and confidence

The selected model achieved validation accuracy 40.74% and macro F1 0.3494, below the 0.75 target. On 54 frozen examples, test accuracy was 35.19% (19 correct), macro F1 was 0.3272 and loss was 2.2867. Test support ranges from three to six messages per class. Greeting achieved F1 0.8333. Recipe recommendation, weekly planning and goodbye achieved F1 0. The raw top-ranked class for a weekly plan was frequently recipe recommendation. [Test metrics](../../evaluation/metrics/test_metrics.json), [Confusion matrix](../../evaluation/figures/confusion_matrix.png).

The validation policy used its 0.60 fallback. It accepted 11 of 54 validation examples (8 correct) and 8 of 54 test examples (2 correct). It also abstains on all-OOV or empty text. On 16 challenge classification cases, 4 accepted predictions were correct, 2 were wrong and 10 abstained. Three of the 14 challenges requiring clarification or refusal received confident intents. These scores are uncalibrated. Small synthetic splits and shared authoring style limit conclusions about real usage. Other languages and reliable out-of-domain routing require independent evaluation. [Challenge metrics](../../evaluation/metrics/challenge_metrics.json).

## Reproduction

Follow the project setup and run training into a new bundle directory, then run the separate evaluation command. The notebook uses the same code and can recreate the workflow with a verified release ZIP. Colab execution is **UNVERIFIED**. [Setup and commands](../../README.md), [Notebook](../../notebooks/02_deep_learning_training.ipynb), [Phase 05 evidence](../academic/PHASE_05_VERIFICATION.md).

## Phase 05B experimental candidate v0.3.1

The expanded synthetic English corpus keeps the same tasks and exclusions. Training reused only the original training split. On the new held-out set of 95 messages, accuracy was 78.95% and macro F1 was 0.7909, against 49.47% and 0.4653 for v0.3.0 on those same messages. Validation macro F1 was 0.7405. Both validation F1 and test accuracy fell short of their targets.

The validation-selected 0.90 threshold accepted 58 of 95 test messages, with 50 correct. It accepted three unsupported or out-of-domain challenge requests, whereas the pilot abstained on all ten such cases. Automated routing needs independent scope checks and clarification. The snapshot is opt-in via `load_model(version="0.3.1")`, with v0.3.0 as the default. [Phase 05B report](../academic/PHASE_05B_REPORT.md), [Candidate metadata](../../models/metadata/model_metadata_v0.3.1.json).
