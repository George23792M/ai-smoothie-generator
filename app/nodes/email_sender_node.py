from app.models.state import SmoothieWorkflowState
from app.services.email_service import EmailService

email_service = EmailService()


def email_sender_node(state: SmoothieWorkflowState) -> dict:

    recipient = state.get("recipient_email")
    email_metadata = state.get("coach_email")
    html_body = state.get("html_content")

    if not recipient or not email_metadata or not html_body:
        return {"email_status": "FAILED_MISSING_DATA"}

    success = email_service.send_email(
        recipient_email=recipient,
        subject=email_metadata.subject,
        html_content=html_body,
    )

    return {"email_status": "SENT" if success else "FAILED_SENDING_EMAIL"}
