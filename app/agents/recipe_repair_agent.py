from dataclasses import dataclass
import asyncio
import logging
from typing import Any, Optional

from app.models.smoothie import SmoothieRecipe
from app.services.llm_service import llm
from app.utils.prompt_loader import PromptLoader
from app.utils.text_utils import normalize_text
from app.configs.settings import settings
from app.constraints.dietary_constraints import FORBIDDEN_NUTS, FORBIDDEN_PHRASES

logger = logging.getLogger(__name__)

MAX_REPAIR_ATTEMPTS = 3
DEFAULT_MODEL_TEMP = 0


@dataclass(frozen=True)
class RepairRequest:
    day_index: int
    original_recipe: SmoothieRecipe
    existing_recipes: tuple[SmoothieRecipe, ...]
    invalid_ingredients: Optional[str]
    max_calories: int

    @property
    def existing_recipe_names(self) -> frozenset[str]:
        return frozenset(
            normalize_text(recipe.name) for recipe in self.existing_recipes
        )

    @property
    def existing_recipes_json(self) -> str:
        return "\n\n".join(
            recipe.model_dump_json(indent=2) for recipe in self.existing_recipes
        )

    def to_prompt_input(self) -> dict[str, Any]:
        original_smoothie_json = self.original_recipe.model_dump_json(indent=2)
        existing_smoothies_json = self.existing_recipes_json
        nut_free_instruction = (
            "STRICT NUT-FREE: ZERO nuts or nut-derivatives allowed (No almond milk, peanut butter, etc.)."
            if settings.smoothie.nut_free
            else "ALLERGY AWARE: Nuts are permitted, but prioritize nutrient density."
        )
        invalid_ingredient = self.invalid_ingredients or "validation issue"
        return {
            "day_index": self.day_index,
            "invalid_ingredient": invalid_ingredient,
            "invalid_ingredients": invalid_ingredient,
            "nut_free_mode": settings.smoothie.nut_free,
            "nut_free_instruction": nut_free_instruction,
            "original_smoothie": original_smoothie_json,
            "existing_smoothies": existing_smoothies_json,
            "original_recipe": original_smoothie_json,
            "existing_recipes": existing_smoothies_json,
            "max_calories": self.max_calories,
        }


class RecipeRepairAgent:
    def __init__(self):
        # Load the prompt
        self.prompt = PromptLoader.load_prompt("smoothie_repair.md")
        self.chain = self.prompt | llm.with_structured_output(SmoothieRecipe)

    def validate_recipe(
        self,
        recipe: SmoothieRecipe,
        existing_names: frozenset[str],
        max_calories: int,
    ) -> bool:
        if not self._passes_nut_free_check(recipe):
            return False

        if not self._passes_uniqueness_check(recipe, existing_names):
            return False

        if not self._passes_calorie_check(recipe, max_calories):
            return False

        return True

    def _passes_nut_free_check(self, recipe: SmoothieRecipe) -> bool:
        if not settings.smoothie.nut_free:
            return True

        ingredients_text = normalize_text(" ".join(recipe.ingredients))
        tokens = set(ingredients_text.split())

        has_forbidden = any(nut in tokens for nut in FORBIDDEN_NUTS) or any(
            phrase in ingredients_text for phrase in FORBIDDEN_PHRASES
        )

        if has_forbidden:
            logger.info(f"REJECTED '{recipe.name}' contains nuts.")
            return False

        return True

    def _passes_uniqueness_check(
        self, recipe: SmoothieRecipe, existing_names: frozenset[str]
    ) -> bool:
        if normalize_text(recipe.name) in existing_names:
            logger.info(f"REJECTED '{recipe.name}' is not unique.")
            return False
        return True

    def _passes_calorie_check(self, recipe: SmoothieRecipe, max_calories: int) -> bool:
        if recipe.calories > max_calories:
            logger.info(f"REJECTED '{recipe.name}' exceeds calorie limit.")
            return False
        return True

    async def regenerate_smoothie_async(
        self, request: RepairRequest
    ) -> Optional[SmoothieRecipe]:

        input_data = request.to_prompt_input()
        existing_names = request.existing_recipe_names
        logger.info(
            f"regenerate_smoothie_async started for day={request.day_index}",
            extra={
                "day_index": request.day_index,
                "existing_recipe_count": len(request.existing_recipes),
            },
        )

        try:
            self.prompt.format(**input_data)
        except Exception:
            logger.exception(
                "Repair prompt rendering failed for day=%s",
                request.day_index,
                extra={"day_index": request.day_index},
            )
            return None

        coros = [self.chain.ainvoke(input_data) for _ in range(MAX_REPAIR_ATTEMPTS)]

        # Fire 3 requests in parallel to increase chances of a valid repair within retry limits
        tasks = [asyncio.create_task(c) for c in coros]

        try:
            for finished_task in asyncio.as_completed(tasks):
                try:
                    repaired_recipe: SmoothieRecipe = await finished_task

                    # If this one is valid, cancel others and return immediately
                    if self.validate_recipe(
                        repaired_recipe, existing_names, request.max_calories
                    ):
                        for task in tasks:
                            if not task.done():
                                task.cancel()
                        logger.info(
                            f"regenerate_smoothie_async completed for day={request.day_index}",
                            extra={
                                "day_index": request.day_index,
                                "recipe_name": repaired_recipe.name,
                            },
                        )
                        return repaired_recipe

                except Exception as e:
                    logger.debug(
                        "Repair attempt failed with error: %s",
                        e,
                        extra={"day_index": request.day_index},
                    )
                    continue
        except Exception as e:
            logger.error(
                "All repair attempts failed for day=%s: %s",
                request.day_index,
                e,
            )
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()
        logger.warning(
            f"regenerate_smoothie_async failed for day={request.day_index}",
            extra={"day_index": request.day_index},
        )
        return None
