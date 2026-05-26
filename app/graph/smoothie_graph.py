import logging

from langgraph.graph import StateGraph, START, END
from app.models.state import SmoothieWorkflowState
from app.configs.settings import settings
from app.nodes import (
    recipe_coordinator_node,
    route_coordinator_node,
    daily_recipe_worker,
    duplicate_validation_node,
    nut_validation_node,
    smoothie_repair_node,
    html_render_node,
    coach_email_node,
    email_sender_node,
)

logger = logging.getLogger(__name__)


def validation_router(state: SmoothieWorkflowState) -> str:
    """
    Routes the workflow based on validation results and
    environment-configurable retry limits.
    """
    logger.info(
        "validation_router evaluated",
        extra={
            "validation_ready": state.get("validation_ready"),
            "validation_passed": state.get("validation_passed"),
            "repair_attempts": state.get("repair_attempts", 0),
            "validation_error_count": len(state.get("validation_errors", [])),
        },
    )
    if not state.get("validation_ready", True):
        return "wait"
    if state.get("validation_passed"):
        return "success"

    # Access max_retries directly from the settings object
    if state.get("repair_attempts", 0) >= settings.smoothie.max_retries:
        return "failed"

    return "repair"


def build_graph():
    """
    Compiles the Smoothie Workflow State Machine.
    """
    workflow = StateGraph(SmoothieWorkflowState)

    # 1. Define Nodes
    workflow.add_node("coordinator", recipe_coordinator_node)
    workflow.add_node("daily_recipe_worker", daily_recipe_worker)
    workflow.add_node("duplicate_validation", duplicate_validation_node)
    workflow.add_node("repair", smoothie_repair_node)
    workflow.add_node("coach_email", coach_email_node)
    workflow.add_node("render_html", html_render_node)
    workflow.add_node("send_email", email_sender_node)

    # 2. Define Execution Path
    workflow.add_edge(START, "coordinator")

    # 3. Adding Conditional Edge for parallel execution of daily recipe worker using Send object from langgraph
    workflow.add_conditional_edges(
        "coordinator",
        route_coordinator_node,
        {
            "daily_recipe_worker": "daily_recipe_worker",
        },
    )

    workflow.add_edge("daily_recipe_worker", "duplicate_validation")

    workflow.add_conditional_edges(
        "duplicate_validation",
        validation_router,
        {
            "success": (
                "nut_validation" if settings.smoothie.nut_free else "coach_email"
            ),
            "repair": "repair",
            "wait": END,
            "failed": END,
        },
    )

    if settings.smoothie.nut_free:
        workflow.add_node("nut_validation", nut_validation_node)
        workflow.add_conditional_edges(
            "nut_validation",
            validation_router,
            {
                "success": "coach_email",
                "repair": "repair",
                "wait": END,
                "failed": END,
            },
        )

    workflow.add_edge("repair", "duplicate_validation")
    workflow.add_edge("coach_email", "render_html")
    workflow.add_edge("render_html", "send_email")
    workflow.add_edge("send_email", END)

    # 4. Final Processing Sequence
    return workflow.compile()
