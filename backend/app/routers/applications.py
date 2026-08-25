from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.review_graph import run_review
from app.auth import get_current_user
from app.database import get_db
from app.models import Application, ApplicationStatus, Course, Program, Role, User
from app.schemas import ApplicationCreate, ApplicationOut, ApplicationUpdate

router = APIRouter(prefix="/applications", tags=["applications"])


def _get_owned_application(db: Session, application_id: int, user: User) -> Application:
    app_obj = db.query(Application).filter(Application.id == application_id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")
    if user.role != Role.admin and app_obj.student_id != user.id:
        raise HTTPException(status_code=403, detail="Not your application")
    return app_obj


@router.post("", response_model=ApplicationOut)
def create_application(
    payload: ApplicationCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    program = db.query(Program).filter(Program.id == payload.program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")

    courses = []
    if payload.course_ids:
        courses = db.query(Course).filter(Course.id.in_(payload.course_ids), Course.program_id == program.id).all()
        if len(courses) != len(set(payload.course_ids)):
            raise HTTPException(status_code=400, detail="One or more courses are invalid for this program")

    app_obj = Application(
        student_id=user.id,
        program_id=program.id,
        previous_school=payload.previous_school,
        previous_score=payload.previous_score,
        courses=courses,
    )
    db.add(app_obj)
    db.commit()
    db.refresh(app_obj)
    return app_obj


@router.get("/me", response_model=list[ApplicationOut])
def list_my_applications(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Application).filter(Application.student_id == user.id).all()


@router.get("/{application_id}", response_model=ApplicationOut)
def get_application(application_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _get_owned_application(db, application_id, user)


@router.patch("/{application_id}", response_model=ApplicationOut)
def update_application(
    application_id: int,
    payload: ApplicationUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    app_obj = _get_owned_application(db, application_id, user)
    if app_obj.status != ApplicationStatus.draft:
        raise HTTPException(status_code=400, detail="Only draft applications can be edited")

    if payload.previous_school is not None:
        app_obj.previous_school = payload.previous_school
    if payload.previous_score is not None:
        app_obj.previous_score = payload.previous_score
    if payload.course_ids is not None:
        courses = (
            db.query(Course)
            .filter(Course.id.in_(payload.course_ids), Course.program_id == app_obj.program_id)
            .all()
        )
        if len(courses) != len(set(payload.course_ids)):
            raise HTTPException(status_code=400, detail="One or more courses are invalid for this program")
        app_obj.courses = courses

    db.add(app_obj)
    db.commit()
    db.refresh(app_obj)
    return app_obj


@router.post("/{application_id}/submit", response_model=ApplicationOut)
def submit_application(application_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    app_obj = _get_owned_application(db, application_id, user)
    if app_obj.status != ApplicationStatus.draft:
        raise HTTPException(status_code=400, detail="Application already submitted")

    app_obj.status = ApplicationStatus.submitted
    app_obj.submitted_at = datetime.utcnow()
    db.add(app_obj)
    db.commit()

    # Hand off to the LangGraph automated review workflow right away so the
    # student gets a decision (or a clear "here's what's missing") without
    # an admin having to manually pick up every submission.
    reviewed = run_review(db, application_id)
    return reviewed
