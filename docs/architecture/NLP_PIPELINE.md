# Intent annotation and NLP pipeline

## Taxonomy

The label describes the primary action the user requests. Preserve secondary constraints in the original text for future context and entity extraction.

| Label | Classify when |
| --- | --- |
| `greeting` | The user opens or resumes the conversation with a social greeting. A concrete request in the same turn takes priority |
| `recommend_recipe` | The user asks for a recipe or a single meal idea, with no defining on-hand ingredient, diet, exclusion, budget or schedule objective |
| `ingredient_based_recipe` | The user wants to use one or more foods already available or left over. Mentioning a flavor or requesting a named dish alone is a general recommendation |
| `budget_meal_plan` | An expenditure limit or economy is the primary organizing objective, for a meal or multiple meals |
| `dietary_preference` | A dietary pattern is the primary filter or the user sets a standing preference. A requested pattern can exceed available metadata |
| `ingredient_exclusion` | One or more named foods or forms must be left out. A standing dietary pattern belongs under dietary preference |
| `weekly_meal_plan` | The user wants a new week or workweek schedule. Diet, prices, servings and exclusions can constrain that schedule |
| `nutrition_query` | The user wants nutrient information, a comparison, the reporting basis or its source |
| `shopping_list` | The deliverable is a grocery list, quantity consolidation or changes to what to buy |
| `meal_plan_adjustment` | A recognizable existing meal or plan is changed, moved, resized or restored |
| `help` | The user asks how to use the assistant, requests examples, or asks about its capabilities |
| `goodbye` | The user explicitly closes or ends the conversation |

An explicit request for a new weekly schedule takes precedence over its price or diet constraints. A request to change an existing plan goes to adjustment even if price, diet or ingredient exclusions motivate the change. A request to refresh groceries after a plan edit stays under shopping list. Questions about how to request a plan or an exclusion are help. Requests like “For four, please” without enough context go to challenge with `clarify`. The challenge also captures unsupported activity within the meal domain and out-of-domain requests, each with an expected action and no supervised label. If independent objectives tie, route the ambiguous example to review and clarify before giving it a supervised label. Reject blank or malformed records. Identical normalized strings with conflicting labels are fatal and require review.

The approved initial language is English. Authoring scenarios include short and long messages, informal wording, typographic and spelling differences, constraints and follow-ups. The source dataset uses AI-assisted synthetic examples in 120 authored groups. Every group contains three distinct messages written for a related situation. The challenge was drafted separately with no shared template families and no independent human review.

## Cleaning and splitting

1. Decode HTML character references, apply Unicode NFKC, and replace common inline or block tags and HTML comments with spaces.
2. Remove invalid control, formatting and surrogate characters, while preserving whitespace boundaries. Casefold and collapse whitespace. Reject text with no letters or digits.
3. Keep `text` and `text_normalized` in separate columns. Numeric values, units, negation, ingredient names and relevant punctuation survive normalization. Avoid stop-word deletion, stemming and lemmatization.
4. Preserve the first sample ID in same-family duplicate sets and record exact and normalized duplicate rejections. Cross-family exact matches and contradictory labels require author review before splitting.
5. Compare all cleaned strings with lowercase word/number spans joined by spaces, padded by two spaces at the ends and represented as sets of character trigrams. Sørensen–Dice similarity is twice the shared trigram count divided by the sum of the set sizes. The inclusive threshold is 0.84. Compute pairs before partitioning. Phrase-level rewording, short messages and domain vocabulary can limit the audit. Use the authored family IDs as the primary guard for reworded examples.
6. Join related examples into connected components using group, template family, source conversation when present, and near-duplicate links. Reject components with mixed labels for review. Process components largest first within each class, after seeded tie shuffling. Assign each whole component to the largest remaining class target, using the global deficit as a tie-breaker. Reserve space for every class in every split. The targets are 70/15/15 and the seed is 42.
7. Verify every split has each label and that pairwise sample, family, group, source-conversation, normalized-text and detected near-duplicate overlap is zero. Apply the same overlap check against the separate challenge. The [frozen receipt](../../data/reference/frozen_intent_test.sha256) pins test bytes and the build refuses changes to them.

There are no source conversation IDs in these original sources. Vocabulary leakage and evaluation-driven edits are controlled by the model-phase procedure. The challenge and frozen test are held out from model selection. Confidence alone cannot establish reliable out-of-domain detection.

## Phase 05 model input contract

- Use only `text_normalized` and the integer ID associated with `intent`. Exclude all other columns from model features.
- Keras TextVectorization adapts on training text with `standardize=None`, `split="whitespace"` and `output_mode="int"`. The saved model retains the vocabulary. Integer mode reserves index 0 for padding and 1 for out-of-vocabulary tokens. [Keras TextVectorization](https://keras.io/api/layers/preprocessing_layers/text/text_vectorization/).
- Training texts range from 1 to 18 whitespace tokens, with p95 at 13. The model keeps the first 24 tokens and right-pads shorter sequences. The embedding masks the padding for the BiLSTM.
- The trainer selects model weights and a confidence threshold using validation. A separate evaluator uses the frozen test and reports the 30 synthetic challenge cases independently.

The [model architecture](MODEL_ARCHITECTURE.md) defines the tensors, reusable inference interface and serialization contract.
