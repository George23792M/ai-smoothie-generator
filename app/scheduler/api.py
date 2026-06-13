"""Flask API endpoints for scheduler operations."""

import logging
import threading
from flask import Blueprint, jsonify, current_app
from app.configs.settings import settings

logger = logging.getLogger(__name__)


api_blueprint = Blueprint("scheduler_api", __name__, url_prefix="/api/schedule")


@api_blueprint.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    scheduler_manager = current_app.extensions.get("scheduler_manager")
    
    is_running = False
    if scheduler_manager and hasattr(scheduler_manager, "scheduler"):
        is_running = scheduler_manager.scheduler.running
    
    return (
        jsonify(
            {
                "status": "ok",
                "scheduler": {
                    "running": is_running,
                    "enabled": settings.schedule.enabled,
                },
            }
        ),
        200,
    )

@api_blueprint.route("/status", methods=["GET"])
def schedule_status():
    """Get current scheduler status and next run time."""
    scheduler_manager = current_app.extensions.get("scheduler_manager")
    
    
    if scheduler_manager is None:
        return jsonify({"error": "Scheduler not initialized"}), 503

    status = scheduler_manager.get_status()
    return jsonify(status), 200


@api_blueprint.route("/trigger", methods=["POST"])
def trigger_workflow():
    """Manually trigger the workflow immediately (non-blocking)."""
    scheduler_manager = current_app.extensions.get("scheduler_manager")
    
    if scheduler_manager is None:
        return jsonify({"error": "Scheduler not initialized"}), 503

    try:
        logger.info("Manual workflow trigger requested via API")
        # Execute workflow in background thread to avoid blocking the response
        thread = threading.Thread(
            target=lambda: _execute_workflow_with_logging(scheduler_manager),
            daemon=True
        )
        thread.start()

        return (
            jsonify(
                {
                    "status": "success",
                    "message": "Workflow queued for execution in background"
                }
            ),
            202,
        )
    except Exception as e:
        logger.error(f"Error queuing workflow: {e}", exc_info=True)
        return jsonify({"status": "error", "message": str(e)}), 500


def _execute_workflow_with_logging(scheduler_manager):
    """Execute workflow in background with error handling."""
    try:
        logger.info("Background workflow execution started")
        scheduler_manager.trigger_now()
        logger.info("Background workflow execution completed")
    except Exception as e:
        logger.error(f"Error in background workflow execution: {e}", exc_info=True)
