import random
from typing import List, Optional, TypedDict
from app.agents.recipe_agent import RecipeAgent
from app.configs.settings import settings
from app.models import state
from app.models.state import SmoothieWorkflowState, SmoothieRecipe
from langgraph.constants import Send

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


class DailyWorkerInput(TypedDict):
    day_number: int
    dietary_preferences: Optional[str]
    daily_focus_instruction: str
    validation_feedback: str


# =====================================================================
# 1. THE COORDINATOR NODE (The standard state graph node)
# =====================================================================
def recipe_coordinator_node(state: SmoothieWorkflowState) -> dict:
    """
    Standard graph node. Executes sequentially and returns an empty
    dictionary to safely satisfy LangGraph state update requirements.
    """
    return {}


# ==========================================
# 1. THE COORDINATOR NODE (Replaces start of recipe_node)
# ==========================================


def route_coordinator_node(state: SmoothieWorkflowState) -> list[Send]:
    """
    Map-phase: Reads validation errors from previous attempts,
    and spins up parallel worker nodes for each day.
    """

    validation_feedback = _format_validation_feedback_prompt(state)
    shuffled_theme_instructions = _generate_shuffled_theme_instructions(state)

    total_days = state.get("days", 1)
    parallel_payload_calls: List[Send] = []

    for index in range(total_days):
        day = index + 1
        assigned_theme_instruction = shuffled_theme_instructions[
            index % len(shuffled_theme_instructions)
        ]

        parallel_payload_calls.append(
            Send(
                "daily_recipe_worker",
                {
                    "day_number": day,
                    "dietary_preferences": state.get("dietary_preferences", "None"),
                    "daily_focus_instruction": assigned_theme_instruction,
                    "validation_feedback": validation_feedback,
                },
            )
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

    # Invoke llm agent
    single_day_recipe = RecipeAgent.generate_smoothie_plan(
        days=1,
        max_calories=settings.smoothie.max_calories,
        dietary_preferences=state.get("dietary_preferences", "None"),
        nut_free=settings.smoothie.nut_free,
        daily_focus_instruction=state.get("daily_focus_instruction", ""),
        validation_feedback=state.get("validation_feedback", ""),
    )

    if not single_day_recipe.smoothies:
        raise ValueError(
            f"RecipeAgent failed to generate a recipe for day {state.get('day_number')}"
        )

    recipe: SmoothieRecipe = single_day_recipe.smoothies[0]
    recipe.day = state.get("day_number")  # Ensure the day is set correctly

    return {
        "raw_recipes": [recipe],
    }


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
        return (
            f"The previous recipe failed validation with these errors: {', '.join(errors)}. "
            "Please adjust the ingredients to meet the requirements."
        )
    return "This is the first attempt. Create a fresh plan, creative recipe."
