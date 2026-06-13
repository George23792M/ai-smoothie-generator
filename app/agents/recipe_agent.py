import logging
from typing import Optional

from langchain_core.prompts import PromptTemplate

from app.constraints.dietary_constraints import FORBIDDEN_NUTS, FORBIDDEN_NUT_PHRASES, FORBIDDEN_GLUTEN, FORBIDDEN_GLUTEN_PHRASES, FORBIDDEN_DAIRY, FORBIDDEN_DAIRY_PHRASES, FORBIDDEN_SOY, FORBIDDEN_SOY_PHRASES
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

        # Check for nut-free instructions
        nut_free_insructions = (
            "STRICT NUT-FREE MODE: do not include any nuts, nut butter, nut milks, or nut-derived ingredients. "
            f"Avoid these specific items: {', '.join(sorted(FORBIDDEN_NUTS | FORBIDDEN_NUT_PHRASES))}. "
            "Use safe alternatives like oat milk, coconut milk, dairy milk, water, seeds, or yogurt instead."
            if nut_free
            else "Nut allergy is not a concern, but still prioritize clean, balanced nutrition."
        )
        
        gluten_free_instructions = (
            "STRICT GLUTEN-FREE MODE: do not include any gluten-containing grains or ingredients. "
            f"Avoid these specific items: {', '.join(sorted(FORBIDDEN_GLUTEN | FORBIDDEN_GLUTEN_PHRASES))}. "
            "Use safe alternatives like gluten-free oats, rice milk, or other gluten-free grains and thickeners."
            if gluten_free
            else "Gluten is not a concern, but still prioritize clean, balanced nutrition."
        )
        
        dairy_free_instructions = (
            "STRICT DAIRY-FREE MODE: do not include any dairy products or ingredients. "
            f"Avoid these specific items: {', '.join(sorted(FORBIDDEN_DAIRY | FORBIDDEN_DAIRY_PHRASES))}. "
            "Use safe alternatives like oat milk, coconut milk, almond milk, or other plant-based milks."
            if dairy_free
            else "Dairy is not a concern, but still prioritize clean, balanced nutrition."
        )
        
        soy_free_instructions = (
            "STRICT SOY-FREE MODE: do not include any soy products or ingredients. "
            f"Avoid these specific items: {', '.join(sorted(FORBIDDEN_SOY | FORBIDDEN_SOY_PHRASES))}. "
            "Use safe alternatives like oat milk, coconut milk, almond milk, or other plant-based milks."
            if soy_free
            else "Soy is not a concern, but still prioritize clean, balanced nutrition."
        )

        try:
            return chain.invoke(
                {
                    "days": days,
                    "max_calories": max_calories,
                    "dietary_preferences": dietary_preferences or "None specified",
                    
                    "nut_free_instruction": nut_free_insructions,
                    "gluten_free_instruction": gluten_free_instructions,
                    "dairy_free_instruction": dairy_free_instructions,
                    "soy_free_instruction": soy_free_instructions,
                    
                    "validation_feedback": validation_feedback or "None",
                    "daily_focus_instruction": daily_focus_instruction,
                    "name_style_hint": name_style_hint or "Name the smoothie creatively and uniquely.",
                }
            )
        except Exception as e:
            logger.error(f"Error generating smoothie plan for day focus '{daily_focus_instruction}': {e}")
            return SmoothiePlan(smoothies=[])
