"""Extract typed meal constraints from explicitly supported English forms."""

import re
from dataclasses import dataclass, replace

from src.recommendation.budget import Budget, Price
from src.recommendation.engine import Preferences
from src.recommendation.ingredient_normalization import UNITS
from src.recommendation.repository import MEALS, Catalog

NUMBER = r"[+-]?\d+(?:[.,]\d+)?"
NUMBER_END = r"(?!\w|[.,][\w.,])"
MAD = r"(?:mad|(?:moroccan\s+)?dirhams?)"
BUDGET_CAP = r"(?:under|below|within|at most|up to|no more than)"
FOREIGN = r"(?:\b(?:usd|eur|gbp|cad|aed|sar|euros?|dollars?)\b|[$€£])"
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
         "seven": 7, "eight": 8, "nine": 9, "ten": 10}
COUNT = rf"(?:-?\d+(?:\.\d+)?|{'|'.join(WORDS)})"
DIET = re.compile(r"\b(vegetarian|vegan|plant[- ]based|no meat|dairy[- ]free|gluten[- ]free)\b")
UNSUPPORTED_DIET = re.compile(
    r"\b(?:kosher|halal|keto|paleo|pescatarian|low[- ](?:salt|sodium|carb|sugar)|"
    r"diabetic|high[- ]protein|fodmap|lactose[- ]free)\b"
)
ALLERGENS = {
    "peanut": {"peanuts"}, "peanuts": {"peanuts"}, "groundnuts": {"peanuts"},
    "tree nut": {"tree_nuts"}, "tree nuts": {"tree_nuts"}, "nuts": {"tree_nuts", "peanuts"},
    "milk": {"milk"}, "dairy": {"milk"}, "egg": {"egg"}, "eggs": {"egg"},
    "fish": {"fish"}, "sesame": {"sesame"}, "wheat": {"wheat"},
    "gluten": {"wheat", "gluten", "gluten_possible"},
}
GROUPS = {"chicken", "beef", "pepper", "bean", "lentil", "sardine", "chickpea",
          "rice", "oats", "bread", "yogurt", "coriander leaf", "peanut"}
LIST_END = re.compile(
    r"[.!?;]|,\s*(?=what\b|suggest\b|could\b|can\b|recommend\b)|"
    r"\b(?:please|tonight|today|for|under|below|within|at most|but|instead|"
    r"in (?:this|the|my)|from (?:my|the)|on (?:my|the))\b"
)
EXCLUSION = re.compile(r"\b(?:without|exclude|skip|avoid|leave out|omit|no)\s+"
                       r"(?!longer\b|meat\b|budget\b|more than\b)([^.!?;]+)")
ALLERGY = re.compile(r"\b(?:allergic to|allergy to|allergies to)\s+([^.!?;]+)")
PANTRY = re.compile(r"\b(?:using|use(?: up)?|with|i (?:only )?have|i've got|we (?:only )?have|"
                    r"i got|leftover)\s+([^.!?;]+)")
PRICE_ENTRY = re.compile(
    rf"(?P<item>[\w -]+?)\s*=\s*({NUMBER})\s*(?:{MAD}\s*)?\s*"
    rf"(?:/|per)\s*(?:({NUMBER})\s*)?([\w]+)"
)
PRICE_SENTENCE = re.compile(
    rf"^([\w -]+?)\s+(?:costs?|is priced at)\s+({NUMBER})\s*{MAD}\s+"
    rf"per\s+(?:({NUMBER})\s*)?([\w]+)[.!]?$"
)


@dataclass(frozen=True)
class Extracted:
    text: str
    prefs: Preferences
    prices: tuple[Price, ...]
    duration: int | None
    changed: bool
    allergy_named: bool


def _count(value: str) -> int:
    if value in WORDS:
        return WORDS[value]
    if "." in value:
        raise ValueError("Use a whole number for servings or days.")
    return int(value)


def _diet(text: str) -> str:
    if text in {"plant based", "plant-based"}:
        return "vegan"
    if text == "no meat":
        return "vegetarian"
    return text.replace("-", "_").replace(" ", "_")


def _items(text: str, catalog: Catalog) -> list[str]:
    text = LIST_END.split(text, maxsplit=1)[0].strip()
    parts = re.split(r"\s*(?:,|\band\b)\s*", text)
    result = []
    for part in parts:
        part = re.sub(rf"^(?:{NUMBER}|{'|'.join(WORDS)})\s*"
                      r"(?:kg|g|ml|l|cups?|pieces?|cloves?|tbsp|tsp)?\s*(?:of\s+)?",
                      "", part.strip())
        part = re.sub(r"^(?:some|any|a bit of)\s+", "", part)
        if part:
            item = catalog.ingredient_key(part)
            if item not in catalog.ingredient_keys and item.endswith("s"):
                root = item[:-1]
                if root in catalog.ingredient_keys or root in GROUPS:
                    item = root
            result.append(item)
    return result


def _price(match, catalog: Catalog) -> Price:
    name, amount, quantity, unit = match.groups()
    key = catalog.ingredient_key(name)
    if key not in catalog.ingredient_keys:
        key = next(iter(_items(name, catalog)), key)
    if key not in catalog.ingredient_keys:
        raise ValueError(f"Which catalog ingredient should the price for '{name.strip()}' apply to?")
    unit = catalog.units.get(unit, unit)
    if unit not in UNITS:
        raise ValueError("Use a price unit such as kg, g, l, ml, piece, tbsp or tsp.")
    return Price(key, amount.replace(",", "."), (quantity or "1").replace(",", "."), unit)


def _prices(text: str, catalog: Catalog) -> tuple[str, tuple[Price, ...]]:
    marker = re.search(r"\b(?:ingredient\s+)?prices?\s*:\s*", text)
    if marker:
        entries = re.split(r";\s*|\s*,\s*(?=[\w -]+=)", text[marker.end():].strip(" ."))
        prices = []
        for entry in entries:
            match = PRICE_ENTRY.fullmatch(entry.strip())
            if match is None:
                raise ValueError("Enter prices as ingredient = amount MAD / quantity unit, separated by semicolons.")
            prices.append(_price(match, catalog))
        return text[:marker.start()].strip(" .;"), tuple(prices)
    if match := PRICE_SENTENCE.fullmatch(text):
        return "", (_price(match, catalog),)
    if re.search(rf"\bcosts?\s+{NUMBER}\s*{MAD}\s+per\b", text):
        raise ValueError("Give the ingredient price separately, or use the 'prices:' format.")
    return text, ()


def _budget(text: str, weekly: bool, meal: str | None, existing: Budget | None):
    if re.search(FOREIGN, text):
        raise ValueError("Please enter the budget or prices in MAD.")
    if re.search(r"\b(?:clear|remove|forget) (?:my |the )?budget\b|\bno budget limit\b", text):
        return None
    explicit_week = bool(re.search(r"\b(?:per|a|each) week\b|\bweekly budget\b", text))
    explicit_meal = bool(re.search(r"\b(?:per|each) meal\b|\bper-meal\b", text))
    if explicit_week and explicit_meal:
        raise ValueError("Please give one budget period at a time: per meal or per week.")
    if re.search(r"\b(?:per day|daily budget|per person|per serving|monthly budget)\b", text):
        raise ValueError("Give a total budget per meal or per week for all servings.")
    plain = re.search(rf"\b(?:budget(?: of| is| to| at)?|{BUDGET_CAP})\s+"
                      rf"({NUMBER}){NUMBER_END}", text)
    matches = list(re.finditer(
        rf"(?<![\w.,+-])({NUMBER})\s*{MAD}\b|\b{MAD}\s*({NUMBER}){NUMBER_END}", text,
    ))
    if len(matches) > 1:
        raise ValueError("Please enter one MAD budget amount at a time.")
    matched = matches[0] if matches else None
    if plain and re.match(r"\s*(?:minutes?|mins?|hours?|people|servings?|g|kg|ml|l)\b", text[plain.end():]):
        plain = None
    if not (matched or plain):
        if re.search(r"\bbudget\b.{0,25}\b(?:nan|inf|infinity)\b", text):
            raise ValueError("Use a finite nonnegative budget in MAD.")
        if re.search(rf"\bbudget (?:of|is|to|at)\b|"
                     rf"\b(?:budget(?=\s+[+-]?\d)|{BUDGET_CAP})\s+[^!?;]{{0,60}}\b{MAD}\b", text):
            raise ValueError("Give a numeric budget amount in MAD.")
        return existing
    amount = next(value for value in (matched or plain).groups() if value is not None)
    period = "week" if explicit_week or (weekly and not explicit_meal) else (
        "meal" if explicit_meal or meal or re.search(r"\b(?:a meal|this meal|recipe|tonight)\b", text)
        else existing.period if existing else None
    )
    if period is None:
        raise ValueError("Is this budget for one meal or for a full week?")
    return Budget(amount.replace(",", "."), period)


def extract(text: str, current: Preferences, catalog: Catalog, *, weekly_request: bool = False) -> Extracted:
    text, prices = _prices(text, catalog)
    meals = [meal for meal in MEALS if re.search(rf"\b{meal}s?\b", text)]
    duration = None
    if match := re.search(rf"(?<!\w)({COUNT})[- ]days?\b", text):
        duration = _count(match[1])
    if match := re.search(rf"(?<!\w)({COUNT})[- ]weeks?\b", text):
        duration = 7 * _count(match[1])
    weekly = duration is not None or bool(re.search(
        r"\b(?:weekly|whole week|full week|week of|next week|this week|each day|"
        r"seven[- ]day|plan my week|monday\s+(?:through|to)\s+sunday)\b", text
    ))
    if duration is None and weekly:
        duration = 7
    if duration is not None and duration != 7:
        raise ValueError("The planner covers seven days. Shall I make a seven-day plan?")
    meal = meals[0] if len(meals) == 1 and not weekly else current.meal
    people = re.search(rf"\b(?:for|serves?|feeding)\s+({COUNT})(?![\w.])"
                       r"(?:\s+(?:people|servings?|adults?|kids?|guests?))?(?!\s*(?:days?|weeks?|mad|dirhams?)\b)", text)
    bare_servings = re.search(rf"(?<!\w)({COUNT})\s+(?:servings?|people|adults?|guests?)\b", text)
    match = bare_servings or people
    servings = _count(match[1]) if match else current.servings
    if re.search(r"\b(?:for|serves?)\s+-\d", text):
        raise ValueError("Servings must be a whole number from 1 to 100.")
    if UNSUPPORTED_DIET.search(text):
        raise ValueError("The catalog verifies vegetarian, vegan, dairy-free and gluten-free tags. "
                         "Please state any specific ingredients to avoid for other dietary patterns.")
    diets = set(current.diets)
    correction = bool(re.search(r"\b(?:actually|instead|switch|make it|change.*\bto)\b", text))
    requested = set()
    for diet in DIET.finditer(text):
        label = _diet(diet[1])
        before = text[max(0, diet.start() - 35):diet.start()]
        if re.search(r"(?:no longer|not|clear)\s+(?:my\s+)?$", before):
            diets.discard(label)
        else:
            requested.add(label)
    primary = {"vegan", "vegetarian"}
    if requested >= primary:
        raise ValueError("Which preference should I use: vegan or vegetarian?")
    if requested & primary and diets & primary and requested & primary != diets & primary:
        if not correction:
            raise ValueError("Should I change the saved diet? Say 'actually, make it vegan' or "
                             "'actually, make it vegetarian'.")
        diets -= primary
    diets |= requested
    allergies = set(current.allergies)
    exclusions = set(current.exclusions)
    for match in EXCLUSION.finditer(text):
        terms = _items(match[1], catalog)
        for key in terms:
            if key not in catalog.ingredient_keys and key not in GROUPS and key not in ALLERGENS:
                raise ValueError(f"Please clarify which ingredient to exclude: '{key}'.")
            exclusions.add(key)
            exclusions.update(ALLERGENS.get(key, ()))
    for match in re.finditer(r"\b(?:allow|include)\s+([^.!?;]+?)\s+again\b", text):
        for key in _items(match[1], catalog):
            exclusions.discard(key)
            exclusions.difference_update(ALLERGENS.get(key, ()))
    allergy = ALLERGY.search(text) or re.search(r"\b(?:have|with) (?:a |an )?([\w -]+?) allergy\b", text)
    if allergy:
        terms = _items(allergy[1], catalog)
        if not terms:
            raise ValueError("Which ingredient or allergen should I screen for?")
        for key in terms:
            if key not in ALLERGENS and key not in catalog.ingredient_keys:
                raise ValueError(f"The catalog cannot verify '{key}'. Specify an ingredient or supported allergen.")
            allergies.update(ALLERGENS.get(key, {key}))
    elif re.search(r"\ballerg(?:y|ies|ic)\b", text):
        raise ValueError("Please name the ingredient or allergen to screen for, or reset the session to clear it.")

    pantry = set(current.pantry)
    only = current.pantry_only
    if re.search(r"\b(?:clear|forget) (?:my |the )?pantry\b", text):
        pantry.clear()
        only = False
    if re.search(r"\b(?:shopping is fine|can buy ingredients|not just my pantry)\b", text):
        only = False
    if (re.search(r"\b(?:only (?:use|using|have)|(?:have|use|using) only|pantry only)\b", text)
            and not re.search(rf"\b(?:only have|have only)\s+{NUMBER}\s*{MAD}\b", text)):
        only = True
    for match in PANTRY.finditer(text):
        fragment = re.sub(r"^only\s+", "", match[1])
        if re.match(rf"{NUMBER}\s*{MAD}\b", fragment):
            continue
        known = {key for key in _items(fragment, catalog)
                 if key in catalog.ingredient_keys or key in GROUPS}
        if known:
            if correction and re.search(r"\b(?:have|got|using)\b", match[0]):
                pantry.clear()
            pantry.update(known)
        elif fragment and re.search(r"\b(?:i have|i've got|we have|using only)\b", match[0]):
            raise ValueError("Which catalog ingredients are available? Name them, including cooked or dry forms.")
    # An ingredient mentioned as an exclusion is never treated as a pantry match.
    pantry -= exclusions
    liked = set(current.liked)
    if match := re.search(r"\b(?:prefer|like|love)\s+([^.!?;]+)", text):
        liked.update(key for key in _items(match[1], catalog) if key in catalog.ingredient_keys)
    minutes = current.max_minutes
    if match := re.search(rf"\b(?:under|within|in|at most)\s+({COUNT})\s*(?:minutes?|mins?)\b", text):
        minutes = _count(match[1])
    if re.search(r"\b(?:clear|remove) (?:my |the )?(?:cooking )?time limit\b", text):
        minutes = None
    prefs = replace(
        current, meal=meal, servings=servings, diets=frozenset(diets),
        exclusions=frozenset(exclusions), allergies=frozenset(allergies),
        pantry=frozenset(pantry), pantry_only=only,
        fast=current.fast or bool(re.search(r"\b(?:quick|fast|short on time|busy weeknight)\b", text)),
        max_minutes=minutes,
        favorite_cuisine="moroccan" if "moroccan" in text else current.favorite_cuisine,
        liked=frozenset(liked),
        budget=_budget(text, weekly or weekly_request, meal, current.budget),
    )
    return Extracted(text, prefs, prices, duration, prefs != current or bool(prices), bool(allergy))
