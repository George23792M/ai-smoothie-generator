import asyncio
import logging
from app.graph.smoothie_graph import build_graph
from app.configs.settings import Settings

logger = logging.getLogger(__name__)


class WorkflowExecutor:
    """Handles execution of the smoothie workflow."""

    def __init__(self, settings: Settings):
        self.settings = settings

    async def execute(self) -> dict:
        """Execute the smoothie workflow with settings from configuration.

        Returns:
            dict: Final state from the workflow execution
        """
        try:
            logger.info("Starting workflow execution")
            graph = build_graph()

            result = await graph.ainvoke(
                {
                    "days": self.settings.smoothie.days,
                    "max_calories": self.settings.smoothie.max_calories,
                    "dietary_preferences": self.settings.smoothie.dietary_preferences,
                    "nut_free": self.settings.smoothie.nut_free,
                    "recipient_email": self.settings.schedule.recipient_email,
                    "recipient_name": self.settings.schedule.recipient_name,
                    "completed_workers": 0,
                }
            )

            logger.info("Workflow execution completed successfully")
            return result
        except Exception as e:
            logger.error(f"Error executing workflow: {e}", exc_info=True)
            raise

    def run(self) -> dict:
        """Synchronous wrapper to run async workflow in a new event loop.

        This is used by APScheduler which expects synchronous job functions.

        Returns:
            dict: Final state from the workflow execution
        """
        try:
            # Create or get the event loop
            try:
                loop = asyncio.get_event_loop()
                if loop.is_closed():
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            return loop.run_until_complete(self.execute())
        except Exception as e:
            logger.error(f"Error in synchronous workflow runner: {e}", exc_info=True)
            raise
