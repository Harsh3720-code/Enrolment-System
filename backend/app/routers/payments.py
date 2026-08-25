import secrets
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Application, Payment, PaymentStatus, Role, User
from app.schemas import PaymentOut
from app.services import notifications

router = APIRouter(tags=["payments"])


def _get_owned_application(db: Session, application_id: int, user: User) -> Application:
    app_obj = db.query(Application).filter(Application.id == application_id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")
    if user.role != Role.admin and app_obj.student_id != user.id:
        raise HTTPException(status_code=403, detail="Not your application")
    return app_obj


@router.post("/applications/{application_id}/payments", response_model=PaymentOut)
def create_payment(
    application_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    app_obj = _get_owned_application(db, application_id, user)
    payment = Payment(
        application_id=application_id,
        amount=app_obj.program.fee_amount,
        status=PaymentStatus.pending,
        reference=secrets.token_hex(8),
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


@router.get("/applications/{application_id}/payments", response_model=list[PaymentOut])
def list_payments(application_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    app_obj = _get_owned_application(db, application_id, user)
    return app_obj.payments


@router.post("/payments/{payment_id}/confirm", response_model=PaymentOut)
def confirm_payment(payment_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Mock payment confirmation (stands in for a real gateway webhook,
    e.g. Stripe/Razorpay). Marks the payment paid and queues a receipt
    notification for n8n to deliver."""
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    app_obj = _get_owned_application(db, payment.application_id, user)

    if payment.status == PaymentStatus.paid:
        return payment

    payment.status = PaymentStatus.paid
    payment.paid_at = datetime.utcnow()
    db.add(payment)
    db.commit()
    db.refresh(payment)

    notifications.queue_notification(
        db,
        user=app_obj.student,
        subject="Payment received",
        message=f"We received your payment of {payment.amount} (ref {payment.reference}) for {app_obj.program.name}.",
        application_id=app_obj.id,
    )
    return payment
