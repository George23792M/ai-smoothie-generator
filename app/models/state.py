import operator

from typing import Annotated, List, Optional, TypedDict

from app.models.grocery import GroceryList
from app.models.email import CoachEmailContent
from app.models.smoothie import SmoothiePlan, SmoothieRecipe


class SmoothieWorkflowState(TypedDict):
    """
    Represents the state of the smoothie generation workflow.
    Using TypedDict ensures compatibility with LangGraph and similar frameworks.
    """

    # input:
    days: int
    dietary_preferences: Optional[str]
    recipient_name: str
    recipient_email: str

    raw_recipes: Annotated[List[SmoothieRecipe], operator.add]
    completed_workers: Annotated[int, operator.add]

    # output:
    smoothie_plan: Optional[SmoothiePlan]
    grocery_list: Optional[GroceryList]
    grocery_sections: List[dict]
    grocery_day_sections: List[dict]
    coach_email: CoachEmailContent
    html_content: Optional[str]
    email_status: Optional[str]

    # validation:
    validation_ready: bool
    validation_errors: List[dict]
    validation_passed: bool

    # control:
    repair_attempts: int
    nut_free: bool
