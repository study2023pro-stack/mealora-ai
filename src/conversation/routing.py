"""Independent scope checks and narrowly allowed model suggestions."""

import re

SCOPE = re.compile(
    r"\b(?:meal\w*|recipe\w*|dinner|breakfast|lunch|supper|cook\w*|eat\w*|food|"
    r"pantry|groc\w*|ingredient\w*|menu|nutrit\w*|calor\w*|mad|dirhams?|mealora|"
    r"diet\w*|vegan|vegetarian|allerg\w*|budget|shopping list|cuisine)\b"
)
OUTSIDE = re.compile(
    r"\b(?:book\s+(?:me\s+)?(?:a\s+)?(?:table|restaurant|hotel|flight|train)|"
    r"(?:reserve|schedule)\s+(?:a\s+)?(?:table|reservation)|"
    r"(?:place|pay for|track|cancel|deliver)\s+(?:my\s+|the\s+|an?\s+)?(?:order|delivery)|"
    r"order\s+(?:me\s+)?(?:some\s+|an?\s+)?(?:pizza|takeout|food|groceries)|"
    r"(?:call|phone|text|email)\s+(?:the\s+|a\s+)?(?:restaurant|shop|bakery|driver)|"
    r"(?:nearest|closest|nearby)\s+(?:restaurant|grocery store|market|shop)|"
    r"(?:diagnos\w*|cur(?:e|es|ing)|prescrib\w*|treat\w*)\b|"
    r"(?:diabet(?:es|ic)|kidney disease|medical nutrition|therapeutic diet)\b|weather|stock market|bitcoin|"
    r"(?:write|compose)\s+(?:me\s+)?(?:an?\s+)?(?:poem|song|essay|story)|"
    r"(?:movie|timetable|train ticket|airline|flight|hotel)\b|"
    r"(?:real.time|live)\s+(?:prices?|inventory|stock))"
)
EDIT = re.compile(r"\b(?:replace|swap|change|edit|modify|move|redo|adjust)\b")
WEEK = re.compile(r"\b(?:weekly|seven[- ]day|7[- ]day|meal calendar|meal plan|plan my week|"
                  r"full week|whole week|next week|week of|week's meals|"
                  r"monday\s+(?:through|to)\s+sunday)\b")
DIRECT = re.compile(r"\b(?:suggest|recommend|find|give me|pick|propose|show me|"
                    r"what (?:can|should|could) (?:i|we) (?:cook|make|eat)|"
                    r"what to cook|what(?:'s| is) for dinner|i (?:want|need) a recipe)\b")
NUTRITION = re.compile(r"\b(?:nutrition|macros|calories|protein|sodium|carbs|fiber)\b")
SHOPPING = re.compile(r"\b(?:shopping list|grocery list|what (?:should|do) (?:i|we) buy)\b")
PREFERENCE = re.compile(
    r"^(?:actually\b|make it\b|for \d|i (?:prefer|like|love|have|only have|am allergic|am vegan|"
    r"am vegetarian|follow|got)\b|i'm (?:allergic|vegan|vegetarian)\b|"
    r"i've got\b|my (?:diet|preference|allergy)\b|only (?:use|using)\b|"
    r"(?:avoid|exclude|allow|forget|clear|no)\b|(?:vegan|vegetarian|gluten.free|dairy.free)$)"
)


FRENCH = r"(?:french|frensh|frenh|frech|franch|frenhc|frenchh|fran[cç]ais)"
LANGUAGE_QUESTION = re.compile(
    rf"{FRENCH}(?: language)?(?: support)?|"
    rf"(?:(?:do|can|could|will|would) you )?(?:please )?"
    rf"(?:speak|speek|speack|talk|answer|reply|respond|write|help|switch|support|understand)"
    rf" (?:me )?(?:(?:in|to) )?{FRENCH}(?: please)?|"
    rf"is {FRENCH} supported|do you (?:have|offer) {FRENCH} (?:language )?support|"
    r"(?:what|which) languages? (?:do you (?:speak|support)|are supported)|"
    rf"(?:est-ce que )?(?:parlez[- ]vous|parles[- ]tu|tu parles|vous parlez|"
    rf"(?:r[eé]ponds?|r[eé]pondez) en) (?:le )?{FRENCH}"
)
VAGUE_REQUEST = re.compile(
    r"(?:(?:can|could) you )?(?:give me something|suggest something|something|"
    r"anything|surprise me|(?:give me |suggest )?a recipe or a (?:weekly )?meal plan)"
    r"(?: please)?"
)


def small_talk_action(text: str) -> str | None:
    if re.fullmatch(
        r"(?:hello|hi|hey)(?: there)?|bonjour|salam|good (?:morning|afternoon|evening)",
        text,
    ):
        return "greeting"
    if re.fullmatch(r"(?:(?:can|could) you )?(?:who are you|what are you|"
                    r"tell me (?:a (?:bit|little) )?about yourself|introduce yourself)(?: please)?", text):
        return "identity"
    if LANGUAGE_QUESTION.fullmatch(text):
        return "language"
    return None


def explicit_action(text: str, *, has_plan: bool) -> str | None:
    if EDIT.search(text) and (has_plan or re.search(r"\b(?:plan|menu|slot)\b", text)):
        if re.search(r"\b(?:plan|menu|slot|monday|tuesday|wednesday|thursday|friday|"
                     r"saturday|sunday|dinner|lunch|breakfast)\b", text):
            return "edit"
    if SHOPPING.search(text):
        return "shopping"
    if re.search(r"^\s*(?:(?:set|update)\s+)?(?:(?:what(?:'s| is) )?(?:my|the) )?"
                 r"(?:weekly |per-meal |meal )?budget\b", text) and "meal plan" not in text:
        return "budget"
    if NUTRITION.search(text) and not re.search(r"\b(?:prefer|diet|high[- ]protein)\b", text):
        return "nutrition"
    if WEEK.search(text) and not re.search(r"\b(?:budget|prices?)\s+per week\b", text):
        return "week"
    if (DIRECT.search(text) or text.startswith(("random ", "a random "))) and re.search(
        r"\brandom (?:[\w-]+ ){0,3}recipes?\b", text,
    ):
        return "random_recipe"
    if re.fullmatch(r"(?:one |a )?recipe(?:,? please)?", text):
        return "recipes"
    if DIRECT.search(text) and SCOPE.search(text):
        return "recipes"
    if re.search(r"^\s*(?:(?:what(?:'s| is) )?my )?(?:cost|prices?)\b", text):
        return "budget"
    if re.fullmatch(r"[+-]?\d+(?:[.,]\d+)?\s*(?:mad|dirhams?)\s+(?:per|a|each)\s+(?:meal|week)", text):
        return "budget"
    if re.search(r"^(?:bye|goodbye|see you|thanks,? bye|good night)[.!? ]*$", text):
        return "goodbye"
    if re.search(r"\b(?:help|how (?:does|do) (?:this|i) use|what can you do|"
                 r"what can i ask|how does mealora work)\b", text):
        return "help"
    return None


def model_action(text: str, prediction) -> str | None:
    if prediction is None or prediction.low_confidence or not SCOPE.search(text):
        return None
    intent = prediction.intent
    if intent in {"recommend_recipe", "ingredient_based_recipe"} and re.search(
        r"\b(?:ideas?|craving|hungry|something\s+to\s+(?:cook|eat)|"
        r"want\s+something|what\b.{0,35}\beat)\b", text,
    ):
        return "recipes"
    if intent == "weekly_meal_plan" and re.search(r"\b(?:seven\s+days|each day)\b", text):
        return "week"
    return None
