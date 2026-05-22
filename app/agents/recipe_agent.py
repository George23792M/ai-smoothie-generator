import logging

from langchain_core.prompts import PromptTemplate

from app.models.smoothie import SmoothiePlan
from app.services.llm_service import llm
from app.utils.prompt_loader import PromptLoader

logger = logging.getLogger(__name__)


class RecipeAgent:

    @staticmethod
    def generate_smoothie_plan(
        days: int,
        max_calories: int,
        dietary_preferences: str | None,
        nut_free: bool,
        daily_focus_instruction: str,
        validation_feedback: str | None = None,
    ) -> SmoothiePlan:

        # Load the prompt
        prompt_text = PromptLoader.load_prompt("smoothie_plan.md")

        # Configure the structured output chain
        strcutured_output = llm.with_structured_output(SmoothiePlan)
        chain = prompt_text | strcutured_output

        # Check for nut-free instructions
        nut_free_insructions = (
            "Ensure that the recipe does not include any nuts."
            if nut_free
            else "Nut allergy is not a concern, you can include nuts in the recipe if it fits the dietary preferences."
        )

        try:
            return chain.invoke(
                {
                    "days": days,
                    "max_calories": max_calories,
                    "dietary_preferences": dietary_preferences or "None specified",
                    "nut_free_instruction": nut_free_insructions,
                    "validation_feedback": validation_feedback or "None",
                    "daily_focus_instruction": daily_focus_instruction,
                }
            )
        except Exception as e:
            logger.error(f"Error generating smoothie plan: {e}")
            return None
