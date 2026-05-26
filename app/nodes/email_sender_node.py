import logging
from app.models.state import SmoothieWorkflowState
from app.services.email_service import EmailService

email_service = EmailService()
logger = logging.getLogger(__name__)


def email_sender_node(state: SmoothieWorkflowState) -> dict:
    logger.info(
        "email_sender_node started",
        extra={
            "recipient_email": state.get("recipient_email"),
            "has_coach_email": state.get("coach_email") is not None,
            "has_html_content": bool(state.get("html_content")),
        },
    )

    recipient = state.get("recipient_email")
    email_metadata = state.get("coach_email")
    html_body = state.get("html_content")

    if not recipient or not email_metadata or not html_body:
        logger.warning(
            "email_sender_node missing required data",
            extra={
                "recipient_present": bool(recipient),
                "email_metadata_present": bool(email_metadata),
                "html_body_present": bool(html_body),
            },
        )
        return {"email_status": "FAILED_MISSING_DATA"}

    success = email_service.send_email(
        recipient_email=recipient,
        subject=email_metadata.subject,
        html_content=html_body,
    )

    status = "SENT" if success else "FAILED_SENDING_EMAIL"
    logger.info(
        "email_sender_node completed",
        extra={"email_status": status, "recipient_email": recipient},
    )
    return {"email_status": status}
