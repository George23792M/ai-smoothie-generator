from app.utils.logging_filters import setup_logging_filters
setup_logging_filters()

import logging
import sys
from flask import Flask
from app.configs.settings import settings
from app.scheduler.scheduler import SchedulerManager
from app.scheduler.api import api_blueprint


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)


def create_app() -> Flask: 
    """Application factory to create and configure the Flask app."""
    app = Flask(__name__)
    
    try:
        scheduler_manager = SchedulerManager(settings)
        scheduler_manager.start()
        logger.info("Scheduler initialized and started")
        
        # Attach to the application context
        app.extensions["scheduler_manager"] = scheduler_manager

    except Exception as e:
        logger.error(f"Failed to initialize scheduler: {e}", exc_info=True)
        sys.exit(1)

    app.register_blueprint(api_blueprint)
    
    return app
    
def shutdown_scheduler(exception=None):
    """Ensure scheduler shuts down safely when the application context tears down"""
    manager = app.extensions.get("scheduler_manager")
    if manager:
        logger.info("Shutting down scheduler due to application context teardown")
        try:
            manager.stop()
            logger.info("Scheduler shutdown complete")
        except Exception as e:
            logger.error(f"Error during scheduler shutdown: {e}", exc_info=True)
    


if __name__ == "__main__":
    logger.info("Starting Smoothie AI Generator with Flask + APScheduler")
    logger.info(f"Schedule enabled: {settings.schedule.enabled}")
    logger.info(
     f"Scheduled for: {SchedulerManager._get_day_name(settings.schedule.day_of_week)} at {settings.schedule.time} {settings.schedule.timezone}"
)
    app = create_app()

    # Run the Flask app
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
