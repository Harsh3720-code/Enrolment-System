import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_admin
from app.config import settings
from app.database import get_db
from app.models import Application, Document, DocumentStatus, DocumentType, Role, User
from app.schemas import DocumentOut, DocumentVerifyRequest

router = APIRouter(tags=["documents"])

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".txt"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def _get_owned_application(db: Session, application_id: int, user: User) -> Application:
    app_obj = db.query(Application).filter(Application.id == application_id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")
    if user.role != Role.admin and app_obj.student_id != user.id:
        raise HTTPException(status_code=403, detail="Not your application")
    return app_obj


@router.post("/applications/{application_id}/documents", response_model=DocumentOut)
async def upload_document(
    application_id: int,
    doc_type: DocumentType = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    app_obj = _get_owned_application(db, application_id, user)

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type '{ext}'")

    contents = await file.read()
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="File too large (max 10MB)")

    stored_name = f"{application_id}_{doc_type.value}_{uuid.uuid4().hex}{ext}"
    dest = settings.upload_dir / stored_name
    dest.write_bytes(contents)

    document = Document(
        application_id=application_id,
        doc_type=doc_type,
        file_path=str(dest),
        original_filename=file.filename or stored_name,
        status=DocumentStatus.pending,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.get("/applications/{application_id}/documents", response_model=list[DocumentOut])
def list_documents(application_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    app_obj = _get_owned_application(db, application_id, user)
    return app_obj.documents


@router.patch("/documents/{document_id}/verify", response_model=DocumentOut)
def verify_document(
    document_id: int,
    payload: DocumentVerifyRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    document.status = payload.status
    document.verification_notes = payload.notes
    db.add(document)
    db.commit()
    db.refresh(document)
    return document
