import logging
from typing import Optional

from app.constraints.dietary_constraints import (
    DIETARY_RESTRICTION_PROFILES,
    DietaryRestrictionProfile,
)
from app.models.smoothie import SmoothiePlan
from app.services.llm_service import llm
from app.utils.prompt_loader import PromptLoader

logger = logging.getLogger(__name__)


class RecipeAgent:

    @staticmethod
    def generate_smoothie_plan(
        days: int,
        max_calories: int,
        dietary_preferences: Optional[str],
        nut_free: bool,
        gluten_free: bool,
        dairy_free: bool,
        soy_free: bool,
        daily_focus_instruction: str,
        name_style_hint: str = "",
        validation_feedback: Optional[str] = None,
    ) -> SmoothiePlan:

        # Load the prompt
        prompt_text = PromptLoader.load_prompt("smoothie_plan.md")

        # Configure the structured output chain
        strcutured_output = llm.with_structured_output(SmoothiePlan)
        chain = prompt_text | strcutured_output

        restriction_flags = {
            "nut_free": nut_free,
            "gluten_free": gluten_free,
            "dairy_free": dairy_free,
            "soy_free": soy_free,
        }
        restriction_instructions = {
            f"{key}_instruction": _build_restriction_instruction(
                active=active,
                profile=DIETARY_RESTRICTION_PROFILES[key],
            )
            for key, active in restriction_flags.items()
        }

        try:
            prompt_inputs = {
                "days": days,
                "max_calories": max_calories,
                "dietary_preferences": dietary_preferences or "None specified",
                "validation_feedback": validation_feedback or "None",
                "daily_focus_instruction": daily_focus_instruction,
                "name_style_hint": name_style_hint or "Name the smoothie creatively and uniquely.",
            }
            prompt_inputs.update(restriction_instructions)
            return chain.invoke(prompt_inputs)
        except Exception as e:
            logger.error(f"Error generating smoothie plan for day focus '{daily_focus_instruction}': {e}")
            return SmoothiePlan(smoothies=[])


def _build_restriction_instruction(
    *,
    active: bool,
    profile: DietaryRestrictionProfile,
) -> str:
    if not active:
        return f"{profile.label} is not a concern, but still prioritize clean, balanced nutrition."

    safe_text = ", ".join(profile.safe_examples)
    forbidden_text = ", ".join(profile.forbidden_items)
    return (
        f"STRICT {profile.label.upper()} MODE: do not include any of these ingredients or phrases: "
        f"{forbidden_text}. "
        f"Use only compatible alternatives such as {safe_text}. "
        "Never suggest ingredients that belong to a different active restriction."
    )
