import logging
from datetime import datetime
from typing import Optional
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz
from app.configs.settings import Settings
from app.scheduler.workflow_executor import WorkflowExecutor

logger = logging.getLogger(__name__)


class SchedulerManager:
    """Manages APScheduler for scheduling workflow execution."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.scheduler = BackgroundScheduler()
        self.job_id = "smoothie_workflow_job"
        self.executor = WorkflowExecutor(settings)

    def start(self) -> None:
        """Start the scheduler and schedule the workflow job."""
        if self.settings.schedule.enabled:
            self._schedule_workflow()
            if not self.scheduler.running:
                self.scheduler.start()
                logger.info("APScheduler started")
        else:
            logger.info("Scheduler is disabled in settings")

    def stop(self) -> None:
        """Stop the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("APScheduler stopped")

    def _schedule_workflow(self) -> None:
        """Schedule the workflow to run at the configured day and time."""
        try:
            # Parse time string (HH:MM format)
            hours, minutes = map(int, self.settings.schedule.time.split(":"))

            # Create timezone object
            tz = pytz.timezone(self.settings.schedule.timezone)

            # Create cron trigger
            # day_of_week: 0=Monday, 6=Sunday
            trigger = CronTrigger(
                day_of_week=self.settings.schedule.day_of_week,
                hour=hours,
                minute=minutes,
                timezone=tz,
            )

            # Remove existing job if it exists
            try:
                self.scheduler.remove_job(self.job_id)
            except Exception:
                pass

            # Add the job
            self.scheduler.add_job(
                self.executor.run,
                trigger=trigger,
                id=self.job_id,
                name="Smoothie Workflow",
                misfire_grace_time=60,
                coalesce=True,
            )

            logger.info(
                f"Workflow scheduled for {self._get_day_name(self.settings.schedule.day_of_week)} "
                f"at {self.settings.schedule.time} {self.settings.schedule.timezone}"
            )
        except Exception as e:
            logger.error(f"Error scheduling workflow: {e}", exc_info=True)
            raise

    def get_next_run_time(self) -> Optional[datetime]:
        """Get the next scheduled run time."""
        job = self.scheduler.get_job(self.job_id)
        return job.next_run_time if job else None

    def trigger_now(self) -> None:
        """Manually trigger the workflow immediately."""
        try:
            logger.info("Manually triggering workflow")
            self.executor.run()
        except Exception as e:
            logger.error(f"Error manually triggering workflow: {e}", exc_info=True)
            raise

    def get_status(self) -> dict:
        """Get current scheduler status."""
        # Reload settings from environment to get latest values
        from app.configs.settings import Settings
        current_settings = Settings()
        
        next_run = self.get_next_run_time()
        return {
            "enabled": current_settings.schedule.enabled,
            "running": self.scheduler.running,
            "next_run_time": next_run.isoformat() if next_run else None,
            "scheduled_day": self._get_day_name(current_settings.schedule.day_of_week),
            "scheduled_time": current_settings.schedule.time,
            "timezone": current_settings.schedule.timezone,
        }

    @staticmethod
    def _get_day_name(day_of_week: int) -> str:
        """Convert day of week number to name."""
        days = [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        ]
        return days[day_of_week] if 0 <= day_of_week <= 6 else "Unknown"
