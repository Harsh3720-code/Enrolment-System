from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.models import (
    ApplicationStatus,
    DocumentStatus,
    DocumentType,
    NotificationStatus,
    PaymentStatus,
    Role,
)


# ---------- Auth ----------


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: str


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: Role

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Programs / Courses ----------


class CourseOut(BaseModel):
    id: int
    code: str
    name: str
    credits: int

    class Config:
        from_attributes = True


class ProgramOut(BaseModel):
    id: int
    code: str
    name: str
    description: str
    total_seats: int
    min_eligibility_score: float
    fee_amount: float
    courses: list[CourseOut] = []
    seats_taken: int = 0

    class Config:
        from_attributes = True


# ---------- Applications ----------


class ApplicationCreate(BaseModel):
    program_id: int
    course_ids: list[int] = []
    previous_school: str = ""
    previous_score: float = 0.0


class ApplicationUpdate(BaseModel):
    course_ids: list[int] | None = None
    previous_school: str | None = None
    previous_score: float | None = None


class DocumentVerifyRequest(BaseModel):
    status: DocumentStatus
    notes: str = ""


class DocumentOut(BaseModel):
    id: int
    doc_type: DocumentType
    original_filename: str
    status: DocumentStatus
    verification_notes: str
    uploaded_at: datetime

    class Config:
        from_attributes = True


class PaymentOut(BaseModel):
    id: int
    amount: float
    status: PaymentStatus
    reference: str
    created_at: datetime
    paid_at: datetime | None

    class Config:
        from_attributes = True


class ApplicationOut(BaseModel):
    id: int
    student_id: int
    student: UserOut
    program: ProgramOut
    status: ApplicationStatus
    previous_school: str
    previous_score: float
    eligibility_score: float | None
    decision_reason: str
    created_at: datetime
    submitted_at: datetime | None
    decided_at: datetime | None
    courses: list[CourseOut] = []
    documents: list[DocumentOut] = []
    payments: list[PaymentOut] = []

    class Config:
        from_attributes = True


class ApplicationListItem(BaseModel):
    id: int
    student_id: int
    student_name: str | None = None
    program_id: int
    program_name: str
    status: ApplicationStatus
    eligibility_score: float | None
    created_at: datetime
    submitted_at: datetime | None

    class Config:
        from_attributes = True


class AdminDecision(BaseModel):
    decision: ApplicationStatus
    reason: str = ""


# ---------- Notifications ----------


class NotificationOut(BaseModel):
    id: int
    user_id: int
    application_id: int | None
    channel: str
    subject: str
    message: str
    status: NotificationStatus
    created_at: datetime
    sent_at: datetime | None

    class Config:
        from_attributes = True


# ---------- Agent chat ----------


class ChatRequest(BaseModel):
    message: str
    application_id: int | None = None


class ChatResponse(BaseModel):
    reply: str


# ---------- Admin stats ----------


class ProgramStat(BaseModel):
    program_id: int
    program_name: str
    total_seats: int
    seats_taken: int
    pending: int


class AdminStats(BaseModel):
    total_applications: int
    by_status: dict[str, int]
    programs: list[ProgramStat]
