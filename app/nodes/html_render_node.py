from typing import Dict
from app.models.state import SmoothieWorkflowState
from app.services.template_service import TemplateService

# Intialize the template service
template_service = TemplateService()


def html_render_node(state: SmoothieWorkflowState) -> str:

    context = {
        "recipient_name": state["recipient_name"],
        "coach_email": state["coach_email"],
        "smoothie_plan": state["smoothie_plan"],
    }

    html_content = template_service.render_template(
        template_name="smoothie_plan.html", context=context
    )

    return html_content
