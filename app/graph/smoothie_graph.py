from langgraph.graph import StateGraph, START, END
from app.models.state import SmoothieWorkflowState
from app.configs.settings import settings
from app.nodes import (
    recipe_coordinator_node,
    route_coordinator_node,
    daily_recipe_worker,
    nut_validation_node,
    coach_email_node,
    html_render_node,
    email_sender_node,
    smoothie_repair_node,
)


def validation_router(state: SmoothieWorkflowState) -> str:
    """
    Routes the workflow based on validation results and
    environment-configurable retry limits.
    """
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

    # workflow.add_node("validate", nut_validation_node)
    # workflow.add_node("repair", smoothie_repair_node)
    # workflow.add_node("coach_email", coach_email_node)
    # workflow.add_node("render_html", html_render_node)
    # workflow.add_node("send_email", email_sender_node)

    # 2. Define Execution Path
    workflow.add_edge(START, "coordinator")

    workflow.add_conditional_edges(
        "coordinator",
        route_coordinator_node,
        {
            "daily_recipe_worker": "daily_recipe_worker",
        },
    )

    # if settings.smoothie.nut_free:
    #     workflow.add_edge("coordinator", "validate")
    #     workflow.add_edge("repair", "validate")
    #     workflow.add_conditional_edges(
    #         "coordinator",
    #         validation_router,
    #         {
    #             "success": "coach_email",
    #             "repair": "repair",
    #             "failed": END,
    #         },
    #     )
    # else:
    #     workflow.add_edge("coordinator", "coach_email")

    workflow.add_edge("daily_recipe_worker", END)

    # 4. Final Processing Sequence
    # workflow.add_edge("coach_email", "render_html")
    # workflow.add_edge("render_html", "send_email")
    # workflow.add_edge("send_email", END)

    return workflow.compile()
