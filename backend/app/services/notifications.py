"""Notification creation + handoff to n8n for actual delivery.

The backend never sends email/SMS itself. It writes a Notification row
(status=queued) and, if N8N_WEBHOOK_URL is configured, pings n8n so it can
pick the message up immediately via its own HTTP node calling back into
GET /webhooks/pending-notifications. If n8n isn't configured (e.g. running
the API standalone for grading/demo) the notification simply sits queued
in the database and is visible in the admin dashboard.
"""

import requests
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Notification, User


def queue_notification(
    db: Session,
    user: User,
    subject: str,
    message: str,
    application_id: int | None = None,
    channel: str = "email",
) -> Notification:
    notification = Notification(
        user_id=user.id,
        application_id=application_id,
        channel=channel,
        subject=subject,
        message=message,
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)

    _ping_n8n()
    return notification


def _ping_n8n() -> None:
    if not settings.n8n_webhook_url:
        return
    try:
        requests.post(
            f"{settings.n8n_webhook_url}/enrollment-notification",
            json={"secret": settings.n8n_shared_secret},
            timeout=3,
        )
    except requests.RequestException:
        # n8n being unreachable must never break the enrollment workflow.
        # The notification stays queued and is picked up on the next poll.
        pass
