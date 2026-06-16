import logging
import re
from typing import Any

from app.models.grocery import GroceryItem, GroceryList
from app.models.state import SmoothieWorkflowState
from app.utils.text_utils import normalize_text

logger = logging.getLogger(__name__)

_CATEGORY_ORDER = {
    "produce": 0,
    "frozen": 1,
    "liquids": 2,
    "protein": 3,
    "seeds": 4,
    "pantry": 5,
    "other": 6,
}

_PRODUCE_KEYWORDS = {
    "apple",
    "banana",
    "berry",
    "blueberry",
    "blackberry",
    "cucumber",
    "grapefruit",
    "ginger",
    "grapes",
    "kale",
    "kiwi",
    "lemon",
    "lime",
    "mango",
    "orange",
    "peach",
    "pineapple",
    "raspberry",
    "spinach",
    "strawberry",
    "avocado",
    "carrot",
}

_PANTRY_KEYWORDS = {
    "cinnamon",
    "cocoa",
    "extract",
    "vanilla",
    "powder",
    "flour",
    "quinoa",
    "oat",
    "granola",
}

_SEED_KEYWORDS = {"chia", "flax", "seed", "hemp"}
_PROTEIN_KEYWORDS = {"protein", "collagen", "powder"}
_LIQUID_KEYWORDS = {"water", "milk", "juice", "tea", "coffee"}
_FROZEN_KEYWORDS = {"frozen", "ice"}

_LEADING_QUANTITY_RE = re.compile(
    r"^\s*(?:\d+\s+\d+/\d+|\d+(?:/\d+)?(?:\.\d+)?)\s+",
    re.IGNORECASE,
)
_PARENTHETICAL_RE = re.compile(r"\s*\([^)]*\)\s*$")
_MEASUREMENT_WORDS = {
    "cup",
    "cups",
    "tbsp",
    "tablespoon",
    "tablespoons",
    "tsp",
    "teaspoon",
    "teaspoons",
    "oz",
    "ounce",
    "ounces",
    "ml",
    "l",
    "liter",
    "liters",
    "litre",
    "litres",
    "g",
    "gram",
    "grams",
    "kg",
    "lb",
    "lbs",
    "pound",
    "pounds",
    "scoop",
    "scoops",
    "slice",
    "slices",
    "piece",
    "pieces",
    "handful",
    "handfuls",
    "dash",
    "pinch",
}
_TRAILING_FILLER_WORDS = {"of", "freshly"}
_CONNECTOR_PREFIXES = (
    "fresh ",
    "ripe ",
    "plain ",
    "unsweetened ",
    "organic ",
    "frozen ",
    "large ",
    "medium ",
    "small ",
)


def grocery_list_node(state: SmoothieWorkflowState) -> dict[str, Any]:
    """
    Derive a grocery list from the validated smoothie plan.
    """

    smoothie_plan = state.get("smoothie_plan")
    if not smoothie_plan or not getattr(smoothie_plan, "smoothies", None):
        logger.info("grocery_list_node skipped - no smoothie plan available")
        empty_list = GroceryList(items=[])
        return {
            "grocery_list": empty_list,
            "grocery_sections": [],
            "grocery_day_sections": [],
        }

    logger.info(
        "grocery_list_node started",
        extra={"recipe_count": len(smoothie_plan.smoothies)},
    )

    grouped_items: dict[str, dict[str, Any]] = {}

    for recipe in sorted(smoothie_plan.smoothies, key=lambda item: item.day):
        for ingredient_text in recipe.ingredients:
            cleaned_name = _normalize_ingredient_name(ingredient_text)
            if not cleaned_name:
                continue

            normalized_key = normalize_text(cleaned_name)
            category = _categorize_ingredient(cleaned_name)
            group = grouped_items.setdefault(
                normalized_key,
                {
                    "name": cleaned_name,
                    "category": category,
                    "source_days": [],
                    "source_recipes": [],
                    "source_ingredients": [],
                },
            )

            group["source_days"].append(recipe.day)
            group["source_recipes"].append(recipe.name)
            group["source_ingredients"].append(ingredient_text)

            if _CATEGORY_ORDER[category] < _CATEGORY_ORDER[group["category"]]:
                group["category"] = category

    grocery_items = [
        GroceryItem(
            name=entry["name"],
            category=entry["category"],
            quantity=None,
            source_days=sorted(set(entry["source_days"])),
            source_recipes=list(dict.fromkeys(entry["source_recipes"])),
            source_ingredients=list(dict.fromkeys(entry["source_ingredients"])),
        )
        for entry in sorted(
            grouped_items.values(),
            key=lambda item: (
                _CATEGORY_ORDER.get(item["category"], _CATEGORY_ORDER["other"]),
                item["name"],
            ),
        )
    ]

    grocery_list = GroceryList(items=grocery_items)
    grocery_sections = [
        {
            "category": category,
            "grocery_items": [
                item
                for item in grocery_items
                if item.category == category
            ],
        }
        for category in _CATEGORY_ORDER
        if any(item.category == category for item in grocery_items)
    ]
    grocery_day_sections = [
        {
            "day": day,
            "grocery_items": [
                item for item in grocery_items if day in item.source_days
            ],
        }
        for day in range(1, len(smoothie_plan.smoothies) + 1)
        if any(day in item.source_days for item in grocery_items)
    ]
    logger.info(
        "grocery_list_node completed",
        extra={"item_count": len(grocery_list.items)},
    )
    return {
        "grocery_list": grocery_list,
        "grocery_sections": grocery_sections,
        "grocery_day_sections": grocery_day_sections,
    }


def _normalize_ingredient_name(ingredient_text: str) -> str:
    cleaned = _PARENTHETICAL_RE.sub("", ingredient_text).strip()
    cleaned = _LEADING_QUANTITY_RE.sub("", cleaned).strip()
    cleaned = _strip_leading_measurement_words(cleaned)
    for prefix in _CONNECTOR_PREFIXES:
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix) :]
            break
    return cleaned.strip(" ,;:-")


def _strip_leading_measurement_words(text: str) -> str:
    tokens = text.split()
    index = 0

    while index < len(tokens):
        normalized = normalize_text(tokens[index]).strip()

        if normalized in _TRAILING_FILLER_WORDS:
            index += 1
            continue

        if normalized in _MEASUREMENT_WORDS:
            index += 1
            continue

        if re.fullmatch(r"\d+(?:/\d+)?(?:\.\d+)?", normalized):
            index += 1
            continue

        break

    return " ".join(tokens[index:])


def _categorize_ingredient(ingredient_name: str) -> str:
    normalized = normalize_text(ingredient_name)

    if any(keyword in normalized for keyword in _FROZEN_KEYWORDS):
        return "frozen"
    if any(keyword in normalized for keyword in _LIQUID_KEYWORDS):
        return "liquids"
    if any(keyword in normalized for keyword in _PROTEIN_KEYWORDS):
        return "protein"
    if any(keyword in normalized for keyword in _SEED_KEYWORDS):
        return "seeds"
    if any(keyword in normalized for keyword in _PRODUCE_KEYWORDS):
        return "produce"
    if any(keyword in normalized for keyword in _PANTRY_KEYWORDS):
        return "pantry"

    return "other"
