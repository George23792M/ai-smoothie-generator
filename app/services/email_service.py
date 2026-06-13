import logging
import resend
from app.configs.settings import settings

logger = logging.getLogger(__name__)


class EmailService:

    def __init__(self):
        resend.api_key = settings.email.api_key

    def send_email(self, recipient_email: str, subject: str, html_content: str) -> bool:

        if not settings.email.enabled:
            logger.warning("Email sending is disabled in settings.")
            return False

        try:
            params: resend.Emails.SendParams = {
                "from": f"{settings.email.coach_name} <{settings.email.sender_email}>",
                "to": recipient_email,
                "subject": subject,
                "html": html_content,
            }

            response = resend.Emails.send(params)
            logger.info(f"Email sent to {recipient_email}: {response}")
            return True
        except Exception as e:
            logger.error(f"Error sending email to {recipient_email}: {e}")
            logger.error("Full exception traceback:", exc_info=True)
            return False


# Create a singleton instance of the EmailService
email_service = EmailService()
