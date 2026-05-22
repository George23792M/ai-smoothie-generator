from typing import Any, Dict
from app.agents.coach_email_agent import CoachEmailAgent
from app.models.state import SmoothieWorkflowState


def coach_email_node(state: SmoothieWorkflowState) -> Dict[str, Any]:

    recipient = state.get("recipient_name")
    plan = state.get("smoothie_plan")

    if not recipient or not plan:
        raise ValueError(
            "Recipient name and smoothie plan must be provided in the state."
        )

    formatted_plan = plan.model_dump_json(indent=2)

    email_content = CoachEmailAgent.generate_email(
        recipient=state.get("recipient_name"),
        smoothie_plan=formatted_plan,
        feedback=state.get("validation_errors", []),
    )
    return {
        "coach_email": email_content,
    }
