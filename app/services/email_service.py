from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from app.configs.settings import settings


class EmailService:

    def __init__(self):
        self.sendgrid_client = SendGridAPIClient(settings.email.sendgrid_api_key)

    def send_email(self, recipient_email: str, subject: str, html_content: str) -> bool:

        if not settings.email.enabled:
            print("Email sending is disabled in settings.")
            return False

        try:
            message = Mail(
                from_email=settings.email.sender_email,
                to_emails=recipient_email,
                subject=subject,
                html_content=html_content,
            )
            response = self.sendgrid_client.send(message)
            print(
                f"Email sent to {recipient_email} with status code {response.status_code}"
            )
            return True
        except Exception as e:
            print(f"Error sending email to {recipient_email}: {e}")
            return False


# Create a singleton instance of the EmailService
email_service = EmailService()
