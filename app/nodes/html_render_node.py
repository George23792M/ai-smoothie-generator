import logging
from typing import Any, Dict
from app.configs.settings import settings
from app.models.state import SmoothieWorkflowState
from app.services.template_service import TemplateService

# Intialize the template service
template_service = TemplateService()
logger = logging.getLogger(__name__)


def html_render_node(state: SmoothieWorkflowState) -> Dict[str, Any]:
    logger.info(
        "html_render_node started",
        extra={
            "recipient_name": state.get("recipient_name"),
            "has_coach_email": state.get("coach_email") is not None,
        },
    )

    context = {
        "recipient_name": state["recipient_name"],
        "coach_email": state["coach_email"],
        "smoothie_plan": state["smoothie_plan"],
        "grocery_list": state.get("grocery_list"),
        "grocery_sections": state.get("grocery_sections", []),
        "grocery_day_sections": state.get("grocery_day_sections", []),
        "coach_name": settings.email.coach_name,
    }

    html_content = template_service.render_template(
        template_name="smoothie_email.html", context=context
    )

    logger.info(
        "html_render_node completed",
        extra={"html_length": len(html_content) if html_content else 0},
    )
    return {
        "html_content": html_content,
    }
