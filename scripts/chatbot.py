"""Run the Mealora CLI or its independent Phase 06 demonstrations."""

import argparse
import json
from pathlib import Path

from src.ai.artifacts import write_json
from src.conversation.service import Chatbot, Session

DEMO_PRICE_TEXT = (
    "Prices: red lentil = 25 MAD / 1 kg; carrot = 2 MAD / 1 piece; "
    "onion = 1 MAD / 1 piece; water = 0 MAD / 1 l; cumin = 0.50 MAD / 1 tsp; "
    "olive oil = 1 MAD / 1 tbsp"
)


def ingredient_info(item):
    amount = str(item.amount.normalize()) if item.amount is not None else None
    return {"ingredient": item.name, "key": item.key, "amount": amount, "unit": item.unit}


def cost_info(cost):
    return {
        "status": cost.status,
        "subtotal_mad": str(cost.subtotal) if cost.subtotal is not None else None,
        "missing_prices": list(cost.missing),
        "lines": [
            {"ingredient": line.ingredient, "used": str(line.used), "unit": line.unit,
             "price_mad": str(line.price.mad), "price_quantity": str(line.price.quantity),
             "price_unit": line.price.unit, "source": line.price.source,
             "subtotal_mad": str(line.subtotal)}
            for line in cost.lines
        ],
    }


def recipe_info(item):
    return {
        "id": item.recipe.id, "title": item.recipe.title, "meal": item.recipe.meal,
        "servings": item.servings, "authored_servings": item.recipe.servings,
        "instructions": list(item.recipe.instructions), "source": item.recipe.source,
        "ingredients": [ingredient_info(ingredient) for ingredient in item.ingredients],
        "missing_ingredients": [ingredient_info(ingredient) for ingredient in item.missing],
        "matched": list(item.matched), "reasons": list(item.reasons), "cost": cost_info(item.cost),
    }


def response_info(reply):
    result = {
        "kind": reply.kind, "message": reply.message, "route": reply.route,
        "intent": reply.intent, "confidence": reply.confidence, "model_version": reply.model_version,
        "model_unavailable": reply.model_unavailable,
        "recipes": [recipe_info(item) for item in reply.recommendations],
        "unverified_recipes": [recipe_info(item) for item in reply.unverified],
    }
    if reply.plan:
        result["week"] = {
            "complete": reply.plan.complete, "budget_verified": reply.plan.budget_verified,
            "cost": cost_info(reply.plan.cost),
            "slots": [{"day": slot.day, "meal": slot.meal, "issue": slot.issue,
                       "recipe": recipe_info(slot.option) if slot.option else None}
                      for slot in reply.plan.slots],
        }
    if reply.shopping_list:
        result["shopping_list"] = [ingredient_info(item) for item in reply.shopping_list]
    return result


def demonstrate(service: Chatbot) -> list[dict]:
    cases = []

    def run(name, inputs, check, *, synthetic_prices=False):
        state = Session()
        replies, states = [], []
        for message in inputs:
            reply, state = service.turn(message, state)
            replies.append(reply)
            states.append(state)
        cases.append({
            "scenario": name, "outcome": "PASS" if check(replies, states) else "FAIL",
            "inputs": inputs, "outputs": [response_info(reply) for reply in replies],
            "price_note": "Synthetic user-supplied demonstration prices, not market data."
            if synthetic_prices else None,
        })

    run("Vegetarian dinner", ["Suggest a vegetarian dinner for 4 people."],
        lambda r, s: r[0].kind == "recipes" and bool(r[0].recommendations)
        and all(item.recipe.meal == "dinner" and item.servings == 4
                and "vegetarian" in item.recipe.diets for item in r[0].recommendations))
    run("Available ingredients", ["Suggest dinner using red lentils and carrots."],
        lambda r, s: r[0].kind == "recipes" and bool(r[0].recommendations)
        and set(r[0].recommendations[0].matched) >= {"red lentil", "carrot"})
    run("Explicit exclusion", ["Find me lunch without tomatoes."],
        lambda r, s: bool(r[0].recommendations) and "tomato" in s[0].preferences.exclusions
        and all(item.key != "tomato" for option in r[0].recommendations for item in option.ingredients))
    run("Meal budget with complete user prices", [
        "Suggest a vegan dinner using red lentils and carrots under 25 MAD. " + DEMO_PRICE_TEXT,
    ], lambda r, s: bool(r[0].recommendations)
        and all(item.cost.status == "known" and item.cost.subtotal <= 25
                for item in r[0].recommendations), synthetic_prices=True)
    run("Meal budget with missing prices", ["Suggest a dinner under 25 MAD."],
        lambda r, s: r[0].kind == "budget" and not r[0].recommendations and bool(r[0].unverified))
    run("Complete seven-day plan", ["Build a seven-day vegetarian meal plan for 2 people."],
        lambda r, s: bool(r[0].plan and r[0].plan.complete and len(r[0].plan.slots) == 21)
        and len({slot.option.recipe.id for slot in r[0].plan.slots}) >= 14)
    run("Infeasible ingredient combination", ["Build a seven-day vegan meal plan using only carrots."],
        lambda r, s: bool(r[0].plan and not r[0].plan.complete)
        and all(slot.option is None and slot.issue for slot in r[0].plan.slots))
    run("Preference correction", ["Suggest a vegetarian dinner without garlic.",
                                  "Actually make it vegan. Allow garlic again."],
        lambda r, s: s[0].preferences.diets == {"vegetarian"}
        and s[1].preferences.diets == {"vegan"} and not s[1].preferences.exclusions
        and bool(r[1].recommendations))
    run("Ambiguous replacement and confirmation", ["Create a weekly vegetarian meal plan.",
                                                   "Replace dinner in my plan.", "Friday", "confirm"],
        lambda r, s: r[1].kind == r[2].kind == "confirmation" and s[0].plan is s[2].plan
        and r[3].kind == "week" and s[3].plan.slots[14] != s[0].plan.slots[14])
    run("Unsupported operation", ["Book a hotel with dinner included."],
        lambda r, s: r[0].kind == "unsupported" and s[0] == Session())
    run("Real BiLSTM intent suggestion", ["I'm craving a recipe for dinner.",
                                           "Actually make it vegan for three people."],
        lambda r, s: r[0].kind == "recipes" and r[0].route == "model"
        and r[0].model_version == "0.3.1" and r[0].confidence is not None
        and s[1].preferences.servings == 3 and s[1].preferences.diets == {"vegan"})
    run("Reset and independent sessions", ["Suggest a vegetarian dinner.", "Reset conversation"],
        lambda r, s: s[0].preferences.diets == {"vegetarian"} and s[1] == Session()
        and service.turn("Suggest dinner.", Session())[1].preferences.diets == frozenset())
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--output", type=Path, help="Write demo evidence to a new JSON file")
    args = parser.parse_args()
    if args.output and not args.demo:
        parser.error("--output requires --demo")
    if args.output and args.output.exists():
        parser.error("Choose a new output file.")
    service = Chatbot()
    if args.demo:
        records = demonstrate(service)
        if args.output:
            write_json(args.output, records)
        for record in records:
            print(f"{record['outcome']} {record['scenario']}: "
                  + " | ".join(reply["message"] for reply in record["outputs"]))
        raise SystemExit(0 if all(record["outcome"] == "PASS" for record in records) else 1)
    state = Session()
    print("Mealora AI. Type quit to exit or reset to clear your session.")
    while True:
        try:
            text = input("> ")
        except (EOFError, KeyboardInterrupt):
            break
        if text.strip().casefold() == "quit":
            break
        reply, state = service.turn(text, state)
        print(json.dumps(response_info(reply), ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
