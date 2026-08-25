from sqlalchemy.orm import Session

from app.models import Application, ApplicationStatus, Program

OCCUPIED_STATUSES = (ApplicationStatus.approved, ApplicationStatus.enrolled)


def seats_taken(db: Session, program_id: int) -> int:
    return (
        db.query(Application)
        .filter(Application.program_id == program_id, Application.status.in_(OCCUPIED_STATUSES))
        .count()
    )


def seats_available(db: Session, program: Program) -> int:
    return max(program.total_seats - seats_taken(db, program.id), 0)


def promote_next_waitlisted(db: Session, program_id: int) -> Application | None:
    """Called when a seat frees up (e.g. an approved applicant is rejected/withdrawn).

    Picks the oldest waitlisted application for the program and promotes it
    to approved, if a seat is now free. Returns the promoted application, if any.
    """
    program = db.query(Program).filter(Program.id == program_id).first()
    if program is None or seats_available(db, program) <= 0:
        return None

    next_app = (
        db.query(Application)
        .filter(Application.program_id == program_id, Application.status == ApplicationStatus.waitlisted)
        .order_by(Application.submitted_at.asc())
        .first()
    )
    if next_app is None:
        return None

    next_app.status = ApplicationStatus.approved
    next_app.decision_reason = (next_app.decision_reason + " | Promoted from waitlist: a seat became available.").strip(" |")
    db.commit()
    db.refresh(next_app)
    return next_app
