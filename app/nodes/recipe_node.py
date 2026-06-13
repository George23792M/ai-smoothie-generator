import logging
import random
from typing import List, Optional, TypedDict

from app.constraints.dietary_constraints import FORBIDDEN_NUTS, FORBIDDEN_NUT_PHRASES, FORBIDDEN_GLUTEN, FORBIDDEN_GLUTEN_PHRASES, FORBIDDEN_DAIRY, FORBIDDEN_DAIRY_PHRASES, FORBIDDEN_SOY, FORBIDDEN_SOY_PHRASES
from app.agents.recipe_agent import RecipeAgent
from app.configs.settings import settings
from app.models.state import SmoothieWorkflowState, SmoothieRecipe
from app.utils.text_utils import normalize_text
from langgraph.constants import Send

logger = logging.getLogger(__name__)

# ==========================================
# GLOBAL MODULE CONSTANTS
# ==========================================
DAILY_PROMPT_MATRICES = {
    1: "Focus on a 'Green Detox' profile. Heavily incorporate leafy greens like spinach or kale, paired with green apples or cucumber.",
    2: "Focus on a 'Berry Antioxidant' profile. Use a mix of strawberries, blueberries, or raspberries with a Greek yogurt base.",
    3: "Focus on a 'Tropical Paradise' profile. Incorporate flavors like pineapple, mango, or coconut water, ensuring protein levels remain high.",
    4: "Focus on an 'Oat & Fiber Booster' profile. Use rolled oats, chia seeds, or flaxseeds to ensure exceptionally high fiber and texture.",
    5: "Focus on a 'Creamy Chocolate & Banana' profile. Use unsweetened cocoa powder, banana, and a strong plant-based protein isolate.",
    6: "Focus on an 'Orange Citrus Energy' profile. Incorporate citrus elements like orange zest or grapefruit combined with a ginger kick.",
    7: "Focus on a 'Superfood Dessert Blend' profile. Make a dessert-inspired but healthy smoothie using vanilla, avocado for creaminess, and cinnamon.",
}

NAME_STYLE_HINTS = [
    "Name the smoothie with a fresh, original title that evokes energy, flavor, or mood. Avoid generic labels like 'Detox' unless it truly fits the recipe.",
    "Use a playful, premium-sounding name that feels unique and memorable. Do not reuse common template names.",
    "Create a vivid, appetizing name inspired by the ingredients and texture. Keep it short and distinctive.",
    "Give the smoothie a polished wellness-style name that sounds fresh and modern, but not repetitive.",
]

MAX_LOCAL_GENERATION_ATTEMPTS = 3


class DailyWorkerInput(TypedDict):
    day_number: int
    dietary_preferences: Optional[str]
    daily_focus_instruction: str
    name_style_hint: str
    validation_feedback: str


# =====================================================================
# 1. THE COORDINATOR NODE (The standard state graph node)
# =====================================================================
def recipe_coordinator_node(state: SmoothieWorkflowState) -> dict:
    """
    Standard graph node. Executes sequentially and returns an empty
    dictionary to safely satisfy LangGraph state update requirements.
    """
    logger.info(
        "recipe_coordinator_node started",
        extra={
            "days": state.get("days"),
            "recipient_email": state.get("recipient_email"),
        },
    )
    logger.info("recipe_coordinator_node completed with empty update")
    return {}


# ==========================================
# 1. THE COORDINATOR NODE (Replaces start of recipe_node)
# ==========================================


def route_coordinator_node(state: SmoothieWorkflowState) -> list[Send]:
    """
    Map-phase: Reads validation errors from previous attempts,
    and spins up parallel worker nodes for each day.
    """
    total_days = state.get("days", 1)
    logger.info(
        "route_coordinator_node started",
        extra={
            "days": total_days,
            "validation_error_count": len(state.get("validation_errors", [])),
        },
    )

    validation_feedback = _format_validation_feedback_prompt(state)
    shuffled_theme_instructions = _generate_shuffled_theme_instructions(state)
    shuffled_name_styles = _generate_shuffled_name_styles(state)

    parallel_payload_calls: List[Send] = []

    for index in range(total_days):
        day = index + 1
        assigned_theme_instruction = shuffled_theme_instructions[
            index % len(shuffled_theme_instructions)
        ]
        assigned_name_style = shuffled_name_styles[index % len(shuffled_name_styles)]

        parallel_payload_calls.append(
            Send(
                "daily_recipe_worker",
                {
                    "day_number": day,
                    "dietary_preferences": state.get("dietary_preferences", "None"),
                    "daily_focus_instruction": assigned_theme_instruction,
                    "name_style_hint": assigned_name_style,
                    "validation_feedback": validation_feedback,
                },
            )
        )

    logger.info(
        "route_coordinator_node completed",
        extra={"worker_count": len(parallel_payload_calls)},
    )
    return parallel_payload_calls


# ==========================================
# 2. THE DAILY WORKER NODE (Parallel Worker)
# ==========================================


def daily_recipe_worker(state: DailyWorkerInput) -> dict:
    """
    Worker-phase: Executes in parallel. Generates EXACTLY ONE smoothie
    recipe for its assigned day using your existing RecipeAgent.
    """
    logger.info(
        "daily_recipe_worker started",
        extra={
            "day_number": state.get("day_number"),
            "dietary_preferences": state.get("dietary_preferences"),
        },
    )

    validation_feedback = state.get("validation_feedback", "")
    recipe = None

    for attempt in range(1, MAX_LOCAL_GENERATION_ATTEMPTS + 1):
        single_day_recipe = RecipeAgent.generate_smoothie_plan(
            days=1,
            max_calories=settings.smoothie.max_calories,
            dietary_preferences=state.get("dietary_preferences", "None"),
            nut_free=settings.smoothie.nut_free,
            gluten_free=settings.smoothie.gluten_free,
            dairy_free=settings.smoothie.dairy_free,
            soy_free=settings.smoothie.soy_free,
            daily_focus_instruction=state.get("daily_focus_instruction", ""),
            name_style_hint=state.get("name_style_hint", ""),
            validation_feedback=validation_feedback,
        )

        if not single_day_recipe.smoothies:
            logger.warning(
                "daily_recipe_worker attempt produced no recipe",
                extra={
                    "day_number": state.get("day_number"),
                    "attempt": attempt,
                },
            )
            validation_feedback = (
                f"The previous attempt failed to generate a valid recipe for day {state.get('day_number')}. "
                "Please produce exactly one complete smoothie recipe."
            )
            continue

        candidate_recipe: SmoothieRecipe = single_day_recipe.smoothies[0]
        candidate_recipe.day = state.get("day_number")

        is_violating, violation_reason = _check_local_dietary_compliance(candidate_recipe)
        if is_violating:
            logger.warning(
                "daily_recipe_worker generated restricted recipe; retrying locally",
                extra={
                    "day_number": state.get("day_number"),
                    "attempt": attempt,
                    "recipe_name": candidate_recipe.name,
                    "reason": violation_reason,
                },
            )
            validation_feedback = (
                f"The previous attempt for day {state.get('day_number')} failed validation: {violation_reason} Please ensure the recipe fully complies with the specified dietary restrictions. "
                "Produce a new recipe that meets all requirements and does not include any restricted ingredients or phrases."
            )
            continue

        recipe = candidate_recipe
        break

    if recipe is None:
        logger.error(
            "daily_recipe_worker failed to generate a valid recipe",
            extra={"day_number": state.get("day_number")},
        )
        return {
            "raw_recipes": [],
            "completed_workers": 1,
        }

    result = {
        "raw_recipes": [recipe],
        "completed_workers": 1,
    }
    logger.info(
        "daily_recipe_worker completed",
        extra={
            "day_number": state.get("day_number"),
            "recipe_name": recipe.name,
            "completed_workers_increment": 1,
        },
    )
    return result


# =====================================================================
# PRIVATE CLEAN CODE ARCHITECTURE HELPER FUNCTIONS
# =====================================================================
def _generate_shuffled_theme_instructions(state: SmoothieWorkflowState) -> List[str]:
    """
    Extracts global theme profiles and scrambles their sequence using a session-stable
    deterministic seed, ensuring retries retain their designated daily flavor context.
    """
    theme_profile_prompts = list(DAILY_PROMPT_MATRICES.values())

    # Session state seed binds random profiles stably to preventing shifting themes on retry
    session_stable_identifier = (
        f"{state.get('recipient_name', '')}_{state.get('recipient_email', '')}"
    )

    random.seed(session_stable_identifier)
    random.shuffle(theme_profile_prompts)
    random.seed(None)  # Reset system randomizer context globally immediately

    return theme_profile_prompts


# ==========================================
# 3. HELPER: FORMAT VALIDATION FEEDBACK PROMPT
# ==========================================
def _format_validation_feedback_prompt(state: SmoothieWorkflowState) -> str:
    """Composes history context context feedback string injected directly into the LLM system prompt layers."""
    errors = state.get("validation_errors", [])
    if errors:
        error_strings = [
            (
                f"[{err.get('error', 'error')}] {err.get('detail', str(err))}"
                if isinstance(err, dict)
                else str(err)
            )
            for err in errors
        ]
        return f"The previous recipe failed with these errors: {', '.join(error_strings)}. Please fix these issues in the new recipe."
    return "This is the first attempt. Create a fresh plan, creative recipe."


def _generate_shuffled_name_styles(state: SmoothieWorkflowState) -> List[str]:
    """
    Create a randomized set of naming styles for this workflow run.
    """

    style_hints = list(NAME_STYLE_HINTS)
    random.shuffle(style_hints)

    return style_hints


def _check_local_dietary_compliance(recipe: SmoothieRecipe) -> tuple[bool, str]:
    """
    Fast local dietary compliance check to keep obviously invalid recipes out of the graph.
    """
    name_clean = normalize_text(recipe.name)
    ingredients_clean = normalize_text(" ".join(recipe.ingredients))
    
    instruction_raw =" ".join(recipe.instructions) if isinstance(recipe.instructions, list) else (recipe.instructions or "")
    instruction_clean = normalize_text(instruction_raw)
    
    benefits_clean = normalize_text(" ".join(recipe.weight_loss_benefits or ""))
    
    recipe_text = f"{name_clean} | {ingredients_clean} | {instruction_clean} | {benefits_clean}"

    tokens = set(recipe_text.split())
    
    # 1. Nut check:
    if settings.smoothie.nut_free:
        if any(nut in tokens for nut in FORBIDDEN_NUTS) or any(phrase in recipe_text for phrase in FORBIDDEN_NUT_PHRASES):
            return True, "Recipe contains forbidden nut ingredients or phrases."
    
    #2. Gluten check:
    if settings.smoothie.gluten_free:
        if any(gluten in tokens for gluten in FORBIDDEN_GLUTEN) or any(phrase in recipe_text for phrase in FORBIDDEN_GLUTEN_PHRASES):
            return True, "Recipe contains forbidden gluten ingredients or phrases."
        
    #3. Dairy check:
    if settings.smoothie.dairy_free:
        if any(dairy in tokens for dairy in FORBIDDEN_DAIRY) or any(phrase in recipe_text for phrase in FORBIDDEN_DAIRY_PHRASES):
            return True, "Recipe contains forbidden dairy ingredients or phrases."
    
    #4. Soy check:
    if settings.smoothie.soy_free:
        if any(soy in tokens for soy in FORBIDDEN_SOY) or any(phrase in recipe_text for phrase in FORBIDDEN_SOY_PHRASES):
            return True, "Recipe contains forbidden soy ingredients or phrases."        
    
    return False, ""
