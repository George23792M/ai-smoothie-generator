import asyncio
import logging

from copy import deepcopy
from typing import Any


from app.agents.recipe_repair_agent import RecipeRepairAgent
from app.configs.settings import settings
from app.models.state import SmoothieWorkflowState

logger = logging.getLogger(__name__)

repair_agent = RecipeRepairAgent()


async def smoothie_repair_node(state: SmoothieWorkflowState) -> dict[str, Any]:
    """
    Repairs the smoothie plan by regenerating specific invalid recipes.

    This node uses feedback from the validation node to target and fix only the
    smoothies that failed checks (e.g., nut violations or calorie limits).

    Steps:
    1. Extracts the current plan and validation errors from the state.
    2. Returns the plan as-is if no errors are present.
    3. For each error, calls the RecipeRepairAgent to regenerate that specific day.
    4. Returns the updated plan and repair metadata for the next workflow step.
    """

    smoothie_plan = deepcopy(state.get("smoothie_plan"))
    validation_errors = state.get("validation_errors", [])
    repair_attempts = state.get("repair_attempts", 0)

    if not validation_errors or repair_attempts >= settings.smoothie.max_retries:
        return {
            "repaired_applied": False,
            "repair_attempts": repair_attempts,
            "repair_failed": bool(validation_errors),
        }

    # 1. Prepare a list of repair tasks
    repair_tasks = []
    task_mapping = []  # To keep track of which task belongs to which day

    repaired_days: set[int] = set()

    for error in validation_errors:
        day_index = error.get("index")

        if day_index is None or day_index in repaired_days:
            continue

        original_smoothie = smoothie_plan.get_by_day(error.get("day"))

        if original_smoothie is None:
            logger.error(
                f"Invalid day index in validation error: {day_index} to repair."
            )
            continue

        # Contextual Awareness:
        # Provide the agent with all OTHER smoothies to ensure variety in the repair
        existing_smoothies = [
            smoothie
            for idx, smoothie in enumerate(smoothie_plan.smoothies)
            if idx != day_index
        ]

        repair_tasks.append(
            repair_agent.regenerate_smoothie_async(
                day_index=day_index,
                original_smoothie=original_smoothie,
                existing_smoothies=existing_smoothies,
                invalid_ingredients=error.get("invalid_ingredient"),
                max_calories=settings.smoothie.max_calories,
            )
        )
        task_mapping.append(day_index)
        repaired_days.add(day_index)

    results = await asyncio.gather(*repair_tasks)

    applied_count = 0
    for i, repaired_smoothie in enumerate(results):
        if repaired_smoothie:
            day_index = task_mapping[i]
            smoothie_plan.smoothies[day_index] = repaired_smoothie
            applied_count += 1

    return {
        "smoothie_plan": smoothie_plan,
        "repair_applied": len(repaired_days) > 0,
        "repaired_days": sorted(list(repaired_days)),
        "repair_attempts": repair_attempts + 1,
    }
