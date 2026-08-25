"""Endpoints n8n calls. n8n owns actual message delivery (email/SMS); the
backend only exposes what needs to be sent and lets n8n confirm delivery.

Two integration directions:
  - Backend -> n8n: services/notifications.py pings N8N_WEBHOOK_URL whenever
    a notification is queued, so n8n can react immediately.
  - n8n -> Backend (this file): scheduled n8n workflows poll these GET
    endpoints (incomplete applications, payments due) and mark notifications
    sent once delivered.

All endpoints require a shared secret (header X-N8N-Secret or query param
`secret`) matching N8N_SHARED_SECRET, since they expose student emails.
"""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Application, ApplicationStatus, Notification, NotificationStatus, PaymentStatus

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


def verify_n8n_secret(
    x_n8n_secret: str | None = Header(default=None),
    secret: str | None = Query(default=None),
):
    provided = x_n8n_secret or secret
    if provided != settings.n8n_shared_secret:
        raise HTTPException(status_code=401, detail="Invalid or missing n8n secret")


@router.get("/pending-notifications", dependencies=[Depends(verify_n8n_secret)])
def pending_notifications(db: Session = Depends(get_db)):
    queued = db.query(Notification).filter(Notification.status == NotificationStatus.queued).all()
    return [
        {
            "id": n.id,
            "to_email": n.user.email,
            "to_name": n.user.full_name,
            "channel": n.channel,
            "subject": n.subject,
            "message": n.message,
            "application_id": n.application_id,
            "created_at": n.created_at.isoformat(),
        }
        for n in queued
    ]


@router.post("/notifications/{notification_id}/mark-sent", dependencies=[Depends(verify_n8n_secret)])
def mark_notification_sent(notification_id: int, success: bool = True, db: Session = Depends(get_db)):
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    notification.status = NotificationStatus.sent if success else NotificationStatus.failed
    notification.sent_at = datetime.utcnow()
    db.add(notification)
    db.commit()
    return {"ok": True}


@router.get("/reminders/incomplete-applications", dependencies=[Depends(verify_n8n_secret)])
def incomplete_application_reminders(hours: int = 48, db: Session = Depends(get_db)):
    """Applications still in draft, or missing documents, N+ hours after
    creation/submission - used by a scheduled n8n workflow to nudge students
    who started but never finished, without any admin having to track it."""
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    stale_drafts = (
        db.query(Application)
        .filter(Application.status == ApplicationStatus.draft, Application.created_at <= cutoff)
        .all()
    )
    docs_pending = (
        db.query(Application)
        .filter(Application.status == ApplicationStatus.documents_pending, Application.submitted_at <= cutoff)
        .all()
    )
    apps = stale_drafts + docs_pending
    return [
        {
            "application_id": a.id,
            "to_email": a.student.email,
            "to_name": a.student.full_name,
            "program_name": a.program.name,
            "status": a.status.value,
        }
        for a in apps
    ]


@router.get("/reminders/payment-due", dependencies=[Depends(verify_n8n_secret)])
def payment_due_reminders(db: Session = Depends(get_db)):
    """Approved applications with no successful payment yet."""
    approved = db.query(Application).filter(Application.status == ApplicationStatus.approved).all()
    out = []
    for a in approved:
        paid = any(p.status == PaymentStatus.paid for p in a.payments)
        if not paid:
            out.append(
                {
                    "application_id": a.id,
                    "to_email": a.student.email,
                    "to_name": a.student.full_name,
                    "program_name": a.program.name,
                    "amount_due": a.program.fee_amount,
                }
            )
    return out
