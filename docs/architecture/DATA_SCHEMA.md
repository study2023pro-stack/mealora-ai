# Dataset schema 1.0

Files use UTF-8. Canonical datasets use LF line endings, with one recipe object per JSONL line. The local source IDs and checksums are documented in the [manifest](../../data/reference/dataset_sources.json).

## Intents

| Field | Contract |
| --- | --- |
| `sample_id` | Stable lowercase identifier, unique across supervised and challenge files |
| `text` | Original message, retained verbatim |
| `text_normalized` | Cleaned message, added to processed files and used as the classifier's sole input |
| `intent` | Label from the [fixed 0-based mapping](../../data/processed/intents/label_mapping.json). Empty for non-classification challenge rows |
| `source_id` | Accepted source identity in the provenance manifest |
| `origin_type` | `synthetic` in the current revision. Future sources must distinguish human, external or adapted records |
| `group_id` | Preassigned authoring scenario held together during partitioning |
| `template_family` | Known shared family, globally unique where assigned. Challenge rows leave it empty |
| `language` | `en` for this revision |
| `ambiguity_flag` | CSV boolean `true` or `false`. Unresolved examples are excluded from supervised data |
| `notes` | Review metadata, required for challenge rows |
| `expected_action` | Challenge-only action `classify`, `clarify`, `unsupported` or `out_of_domain` |

## Recipes

Required fields are `recipe_id`, `title`, a nonempty `ingredients` list, `source_id` and `source_recipe_id`. Record identities are unique. Source URL and rights label are inherited from the manifest. The local source URL is a repository-relative path. A repeated normalized title and sorted ingredient-name multiset identifies a duplicate candidate. Recipe and source IDs are validated separately.

| Field | Contract |
| --- | --- |
| `meal_type`, `cuisine` | Meal type is breakfast, lunch or dinner. Cuisine is an editorial description where supplied. `Moroccan-inspired` identifies ingredient and seasoning choices such as couscous, olives, cumin and paprika |
| `servings`, `instructions` | A serving is one equal share of the authored batch. Positive serving count and authored preparation steps are recorded. The portions and recipe timing are editorial estimates |
| `prep_time_minutes`, `cook_time_minutes`, `total_time_minutes` | Nonnegative integers. The total is null if either component is unavailable |
| `dietary_tags`, `dietary_tags_status` | List of supported ingredient-derived labels and status `rule_derived` or `unknown`. The schema reserves `source_provided` for documented metadata from a future source |
| `allergen_flags`, `allergen_status` | Known ingredient signals such as `milk`, `fish`, `peanuts` and `gluten_possible`. Status is `ingredient_screened` or `unknown` |
| `nutrition`, `nutrition_basis`, `nutrition_source_id` | Nullable fields. Known values require one basis of `per_serving`, `per_100_g` or `whole_recipe` and an approved source ID |
| `estimated_cost_mad`, `cost_status`, `cost_source_id` | Nullable batch estimate and lineage. Status `unknown` for this release. Future estimated and partial costs must retain their basis, coverage and source |
| `data_quality_flags` | Issues such as `unmapped_ingredient` |

Each ingredient preserves `name` and `original_text`, with `normalized_name`, a positive numeric `quantity` or null, and `unit` or null. Units are `g`, `kg`, `ml`, `l`, `tsp`, `tbsp`, `cup`, `piece`, `clove` and `pinch`. Explicit [aliases](../../data/reference/ingredient_aliases.json) handle known plurals and regional spellings. Cooked and dry forms, wheat and gluten-free flour, and dairy and plant milks have distinct keys. Preparation and measurement conversions require additional data.

[Dietary rules](../../data/reference/dietary_rules.json) use the declared list of ingredients. Vegetarian rules exclude meat and fish, vegan rules require all ingredients to be mapped as plant, dairy-free rules exclude known dairy, and gluten-free rules exclude mapped gluten, wheat and possible gluten sources. The `gluten_free` tag describes the declared recipe ingredients. Reformulation, undeclared ingredients, cross-contact and equipment practices remain outside the ingredient screen. An unmapped ingredient blocks affirmative dietary tagging and requires a conservative fallback for future exclusions. Halal certification requires supporting evidence. [FDA food allergen and cross-contact guidance](https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/food-allergies).

Written instructions were composed for the catalog. Internal-temperature guidance for chicken, fish and ground beef follows the published food safety chart. [FoodSafety.gov minimum internal temperatures](https://www.foodsafety.gov/food-safety-charts/safe-minimum-internal-temperatures).

## Price and nutrition references

The [MAD reference CSV](../../data/reference/ingredient_prices_mad.csv) uses `ingredient_id`, `ingredient_name`, `price_mad`, `price_quantity`, `price_unit`, `source_id`, `location`, `observed_date`, `price_type`, `confidence` and `notes`. Unknown prices leave evidence and price columns empty. A future observed price requires a source, location, ISO date, quantity and compatible unit. Illustrative estimates require provenance and an assumption note. Both use a positive price and a nonzero reference quantity.

Future costing can sum `price_mad × used_quantity / price_quantity` after unit reconciliation on each priced ingredient, then scale from the batch serving count. Incomplete conversions or absent prices imply partial or unknown cost. Use source-specific conversions for volume, weight and discrete items.

The optional nutrition object can contain `calories_kcal`, `protein_g`, `carbohydrates_g`, `fat_g` and `fiber_g`. Missing measurements remain null or omitted. A documented source or transparent calculation must supply any value. A single object uses a single reporting basis. Future nutrient calculations require matching the ingredient form and converting valid quantities into the source basis.
