import asyncio
import logging

from app.models.smoothie import SmoothieRecipe
from app.services.llm_service import llm
from app.utils.prompt_loader import PromptLoader
from app.utils.text_utils import normalize_text
from app.configs.settings import settings
from app.constraints.dietary_constraints import FORBIDDEN_NUTS, FORBIDDEN_PHRASES

logger = logging.getLogger(__name__)

MAX_REPAIR_ATTEMPTS = 3
DEFAULT_MODEL_TEMP = 0


class RecipeRepairAgent:
    def __init__(self):
        # Load the prompt
        self.prompt = PromptLoader.load_prompt("smoothie_repair.md")
        self.chain = self.prompt | llm.with_structured_output(SmoothieRecipe)

    def validate_recipe(
        self, recipe: SmoothieRecipe, existing_names: set[str], max_calories: int
    ) -> bool:

        # 1. Nut Check (Conditional)
        if settings.smoothie.nut_free:
            ingredients_text = normalize_text(recipe.ingredients).lower()
            tokens = set(ingredients_text.split())

            has_forbidden = any(nut in tokens for nut in FORBIDDEN_NUTS) or any(
                phrase in ingredients_text for phrase in FORBIDDEN_PHRASES
            )

            if has_forbidden:
                logger.info(f"REJECTED '{recipe.name}' contains nuts.")
                return False

            if normalize_text(recipe.name) in existing_names:
                logger.info(f"REJECTED '{recipe.name}' is not unique.")
                return False

            if recipe.calories > max_calories:
                logger.info(f"REJECTED '{recipe.name}' exceeds calorie limit.")
                return False
        return True

    async def regenerate_smoothie_async(
        self,
        day_index: int,
        original_smoothie: SmoothieRecipe,
        existing_smoothies: list[SmoothieRecipe],
        invalid_ingredients: str,
        max_calories: int,
    ) -> SmoothieRecipe:

        exisiting_json = "\n\n".join(
            s.model_dump_json(indent=2) for s in existing_smoothies
        )
        exisiting_names = {normalize_text(s.name) for s in existing_smoothies}

        input_data = {
            "day_index": day_index,
            "invalid_ingredients": invalid_ingredients,
            "nut_free_mode": settings.smoothie.nut_free,
            "original_recipe": original_smoothie.model_dump_json(indent=2),
            "existing_recipes": exisiting_json,
            "max_calories": max_calories,
        }

        coros = [self.chain.ainvoke(input_data) for _ in range(MAX_REPAIR_ATTEMPTS)]

        # Fire 3 requests in parallel to increase chances of a valid repair within retry limits
        tasks = [asyncio.create_task(c) for c in coros]

        try:
            for finished_task in asyncio.as_completed(tasks):
                try:
                    repaired_recipe: SmoothieRecipe = await finished_task

                    # If this one is valid, cancel others and return immediately
                    if self.validate_recipe(
                        repaired_recipe, exisiting_names, max_calories
                    ):
                        for task in tasks:
                            if not task.done():
                                task.cancel()
                    return repaired_recipe

                except Exception as e:
                    logger.debug(f"Repair attempt failed with error: {e}")
                    continue
        except Exception as e:
            logger.error(f"All repair attempts failed: {e}")
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()
        return None
