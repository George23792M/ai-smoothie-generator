import logging
from typing import Any, Dict
from app.agents.coach_email_agent import CoachEmailAgent
from app.configs.settings import settings
from app.models.state import SmoothieWorkflowState
from app.utils.text_utils import strip_markdown_text

logger = logging.getLogger(__name__)


def coach_email_node(state: SmoothieWorkflowState) -> Dict[str, Any]:
    logger.info(
        "coach_email_node started",
        extra={
            "recipient_name": state.get("recipient_name"),
            "has_smoothie_plan": state.get("smoothie_plan") is not None,
        },
    )

    recipient = state.get("recipient_name")
    plan = state.get("smoothie_plan")

    if not recipient or not plan:
        raise ValueError(
            "Recipient name and smoothie plan must be provided in the state."
        )

    formatted_plan = plan.model_dump_json(indent=2)

    email_agent = CoachEmailAgent()
    email_content = email_agent.generate_email(
        recipient_name=recipient,
        smoothie_plan=formatted_plan,
        coach_name=settings.email.coach_name,
    )

    cleaned_email_content = email_content.model_copy(
        update={
            "subject": strip_markdown_text(email_content.subject),
            "body": strip_markdown_text(email_content.body),
            "greeting": strip_markdown_text(email_content.greeting),
            "motivational_quote": strip_markdown_text(
                email_content.motivational_quote
            ),
            "closing_message": strip_markdown_text(email_content.closing_message),
        }
    )

    logger.info(
        "coach_email_node completed",
        extra={"subject": getattr(cleaned_email_content, "subject", None)},
    )
    return {
        "coach_email": cleaned_email_content,
    }
