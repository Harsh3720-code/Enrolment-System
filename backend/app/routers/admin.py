from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.review_graph import run_review
from app.auth import require_admin
from app.database import get_db
from app.models import Application, ApplicationStatus, Notification, Program, User
from app.schemas import AdminDecision, AdminStats, ApplicationListItem, ApplicationOut, NotificationOut, ProgramStat
from app.services import notifications, seat_management

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/applications", response_model=list[ApplicationListItem])
def list_applications(
    status: ApplicationStatus | None = None,
    program_id: int | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    query = db.query(Application)
    if status is not None:
        query = query.filter(Application.status == status)
    if program_id is not None:
        query = query.filter(Application.program_id == program_id)

    results = []
    for a in query.order_by(Application.created_at.desc()).all():
        results.append(
            ApplicationListItem(
                id=a.id,
                student_id=a.student_id,
                student_name=a.student.full_name if a.student else None,
                program_id=a.program_id,
                program_name=a.program.name if a.program else "",
                status=a.status,
                eligibility_score=a.eligibility_score,
                created_at=a.created_at,
                submitted_at=a.submitted_at,
            )
        )
    return results


@router.get("/applications/{application_id}", response_model=ApplicationOut)
def get_application(application_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    app_obj = db.query(Application).filter(Application.id == application_id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")
    return app_obj


@router.post("/applications/{application_id}/run-agent", response_model=ApplicationOut)
def run_agent(application_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """Re-runs the automated LangGraph review (e.g. after an admin manually
    verifies a document that the agent had questions about)."""
    app_obj = db.query(Application).filter(Application.id == application_id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")
    return run_review(db, application_id)


@router.post("/applications/{application_id}/decision", response_model=ApplicationOut)
def override_decision(
    application_id: int,
    payload: AdminDecision,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Manual override for cases the automated agent got wrong or flagged
    as borderline. Also handles freeing a seat -> promoting the next
    waitlisted applicant when an approved application is overturned."""
    app_obj = db.query(Application).filter(Application.id == application_id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")

    was_occupying_seat = app_obj.status in seat_management.OCCUPIED_STATUSES
    app_obj.status = payload.decision
    app_obj.decision_reason = payload.reason or app_obj.decision_reason
    from datetime import datetime

    app_obj.decided_at = datetime.utcnow()
    db.add(app_obj)
    db.commit()
    db.refresh(app_obj)

    notifications.queue_notification(
        db,
        user=app_obj.student,
        subject="Your application status has been updated",
        message=f"An admissions officer set your application status to '{payload.decision.value}'. {payload.reason}".strip(),
        application_id=app_obj.id,
    )

    if was_occupying_seat and payload.decision not in seat_management.OCCUPIED_STATUSES:
        seat_management.promote_next_waitlisted(db, app_obj.program_id)

    return app_obj


@router.get("/stats", response_model=AdminStats)
def stats(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    all_apps = db.query(Application).all()
    by_status: dict[str, int] = {}
    for a in all_apps:
        by_status[a.status.value] = by_status.get(a.status.value, 0) + 1

    program_stats = []
    for p in db.query(Program).all():
        taken = seat_management.seats_taken(db, p.id)
        pending = (
            db.query(Application)
            .filter(
                Application.program_id == p.id,
                Application.status.in_(
                    [ApplicationStatus.submitted, ApplicationStatus.under_review, ApplicationStatus.documents_pending]
                ),
            )
            .count()
        )
        program_stats.append(
            ProgramStat(program_id=p.id, program_name=p.name, total_seats=p.total_seats, seats_taken=taken, pending=pending)
        )

    return AdminStats(total_applications=len(all_apps), by_status=by_status, programs=program_stats)


@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return db.query(Notification).order_by(Notification.created_at.desc()).limit(200).all()
