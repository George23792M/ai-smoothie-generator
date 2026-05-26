import logging
from app.constraints.dietary_constraints import FORBIDDEN_NUTS, FORBIDDEN_PHRASES
from app.models.state import SmoothieWorkflowState
from app.utils.text_utils import normalize_text

logger = logging.getLogger(__name__)


def nut_validation_node(state: SmoothieWorkflowState) -> dict:
    """
    Validates that the smoothie plan does not contain any nuts if the user has specified a nut-free preference.
    if the ''nut_free'' setting is enabled, the function checks the smoothie plan for any mentions of nuts. It does this by:
    1. Converting the smoothie plan to lowercase to ensure case-insensitive matching.
    2. Removing punctuation from the smoothie plan to avoid false negatives (e.g., "peanut," vs "peanut").
    3. Checking if any of the forbidden nuts are present in the cleaned smoothie plan.
    If any nuts are found, the function returns a dictionary with a validation error message. If no nuts are found, it returns an empty dictionary, indicating that the validation passed.
    """

    # Access the plan correctly.
    smoothie_plan = state.get("smoothie_plan")
    validation_errors = []
    day_numbers = _format_days(getattr(smoothie_plan, "smoothies", []))
    logger.info(
        f"nut_validation_node started for days={day_numbers}",
        extra={"has_smoothie_plan": smoothie_plan is not None},
    )

    if not smoothie_plan or not hasattr(smoothie_plan, "smoothies"):
        logger.warning(f"nut_validation_node found missing or invalid plan for days={day_numbers}")
        return {
            "validation_passed": True,
            "validation_errors": ["Plan missing or invalid"],
        }

    # Iterate through each smoothie in the state
    for idx, smoothie in enumerate(smoothie_plan.smoothies):

        smoothie_text = normalize_text(
            "".join(
                [
                    smoothie.name,
                    " ".join(smoothie.ingredients),
                    " ".join(smoothie.instructions),
                ]
            )
        )
        tokens = set(smoothie_text.split())

        found_validation = next(
            (nut for nut in FORBIDDEN_NUTS if nut in tokens), None
        ) or next(
            (
                nut_phrase
                for nut_phrase in FORBIDDEN_PHRASES
                if nut_phrase in smoothie_text
            ),
            None,
        )

        if found_validation:
            validation_errors.append(
                {
                    "index": idx,
                    "day": smoothie.day,
                    "smoothie_name": smoothie.name,
                    "invalid_ingredient": found_validation,
                    "error": "nut_violation",
                }
            )

    logger.info(
        f"nut_validation_node completed for days={day_numbers}",
        extra={"validation_error_count": len(validation_errors)},
    )
    return {
        "validation_passed": len(validation_errors) == 0,
        "validation_errors": validation_errors,
    }


def _format_days(recipes) -> str:
    day_values = []
    for recipe in recipes:
        day_value = getattr(recipe, "day", None)
        if day_value is not None:
            day_values.append(str(day_value))
    return "[" + ", ".join(day_values) + "]"
