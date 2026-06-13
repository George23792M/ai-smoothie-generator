import asyncio
import logging

from copy import deepcopy
from typing import Any


from app.agents.recipe_repair_agent import RepairRequest, RecipeRepairAgent
from app.configs.settings import settings
from app.models.smoothie import SmoothiePlan, SmoothieRecipe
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

    validation_errors = state.get("validation_errors", [])
    repair_attempts = state.get("repair_attempts", 0)
    requested_days = _extract_days_from_errors(validation_errors)
    
    logger.info(
        f"smoothie_repair_node started for days={requested_days}",
        extra={
            "validation_error_count": len(validation_errors),
            "repair_attempts": repair_attempts,
        },
    )

    if not validation_errors or repair_attempts >= settings.smoothie.max_retries:
        logger.info(
            f"smoothie_repair_node skipped for days={requested_days}",
            extra={
                "has_validation_errors": bool(validation_errors),
                "repair_attempts": repair_attempts,
            },
        )
        return {
            "repaired_applied": False,
            "repair_attempts": repair_attempts,
            "repair_failed": bool(validation_errors),
        }
        
    state_plan = state.get("smoothie_plan")
    if state_plan is not None:
        smoothie_plan = deepcopy(state_plan)
    else:
        raw_recipes = state.get("raw_recipes") or []
        coerced_raw = [
            r for r in raw_recipes 
            if isinstance(r, SmoothieRecipe) or (isinstance(r, dict) and "day" in r)
        ]
        smoothie_plan = SmoothiePlan(smoothies=coerced_raw)

    repair_jobs = _build_repair_jobs(smoothie_plan, validation_errors)

    if not repair_jobs:
        logger.info(
            f"smoothie_repair_node found no repairable validation errors for days={requested_days}",
            extra={"validation_error_count": len(validation_errors)},
        )
        return {
            "smoothie_plan": smoothie_plan,
            "repaired_applied": False,
            "repair_failed": True,
            "repair_attempts": repair_attempts + 1,
        }

    repair_tasks = [
        repair_agent.regenerate_smoothie_async(job) for job in repair_jobs
    ]

    results = await asyncio.gather(*repair_tasks)

    applied_days: set[int] = set()
    for job, repaired_smoothie in zip(repair_jobs, results):
        if not repaired_smoothie:
            continue

        if smoothie_plan.replace_by_day(job.day_index, repaired_smoothie):
            applied_days.add(job.day_index)

    logger.info(
        f"smoothie_repair_node completed for days={sorted(applied_days)}",
        extra={
            "repaired_days": sorted(applied_days),
            "applied_count": len(applied_days),
        },
    )
    return {
        "smoothie_plan": smoothie_plan,
        "repair_applied": bool(applied_days),
        "repaired_days": sorted(applied_days),
        "repair_attempts": repair_attempts + 1,
    }


def _build_repair_jobs(
    smoothie_plan: SmoothiePlan, validation_errors: list[dict]
) -> list[RepairRequest]:
    """
    Convert validation errors into unique repair jobs keyed by day number.

    We use a day lookup map for O(1) recipe access instead of repeatedly scanning
    the plan for every validation error.
    """

    recipes_by_day = {recipe.day: recipe for recipe in smoothie_plan.smoothies}
    scheduled_days: set[int] = set()
    repair_jobs: list[RepairRequest] = []

    for error in validation_errors:
        day_number = error.get("day")

        if not isinstance(day_number, int) or day_number in scheduled_days:
            continue

        original_smoothie = recipes_by_day.get(day_number)
        if original_smoothie is None:
            logger.error(
                "smoothie_repair_node could not find smoothie for repair",
                extra={"day_number": day_number, "error": error.get("error")},
            )
            continue

        existing_smoothies = [
            smoothie
            for smoothie in smoothie_plan.smoothies
            if smoothie.day != day_number
        ]

        repair_jobs.append(
            RepairRequest(
                day_index=day_number,
                original_recipe=original_smoothie,
                existing_recipes=tuple(existing_smoothies),
                invalid_ingredients=error.get("detail"),
                max_calories=settings.smoothie.max_calories,
            )
        )
        scheduled_days.add(day_number)

    return repair_jobs


def _extract_days_from_errors(validation_errors: list[dict]) -> str:
    day_values = []
    for error in validation_errors:
        day_value = error.get("day")
        if day_value is not None:
            day_values.append(str(day_value))
    return "[" + ", ".join(day_values) + "]"
