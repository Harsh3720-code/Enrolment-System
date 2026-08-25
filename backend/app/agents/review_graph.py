"""LangGraph workflow that automates application review.

This is the core "reduce manual intervention" piece: instead of an admin
manually reading every application, checking documents, computing
eligibility and typing a decision email, this graph does all of that and
only leaves genuinely borderline/failed cases for a human to double check
(admins can always override via POST /admin/applications/{id}/decision).

Graph:
    load_application -> check_completeness -> verify_documents
        -> eligibility_check -> decide -> persist_and_notify -> END
"""

from typing import Any, TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.agents.llm import invoke_llm
from app.models import (
    Application,
    ApplicationStatus,
    Document,
    DocumentStatus,
    DocumentType,
)
from app.services import notifications, seat_management

REQUIRED_DOCUMENT_TYPES = (DocumentType.transcript, DocumentType.id_proof)


class ReviewState(TypedDict, total=False):
    db: Session
    application_id: int
    application: Application
    missing_items: list[str]
    doc_notes: list[str]
    documents_ok: bool
    eligibility_score: float
    eligible: bool
    reasoning: str
    decision: ApplicationStatus


def _load_application(state: ReviewState) -> ReviewState:
    db = state["db"]
    app_obj = db.query(Application).filter(Application.id == state["application_id"]).first()
    if app_obj is None:
        raise ValueError(f"Application {state['application_id']} not found")
    state["application"] = app_obj
    return state


def _check_completeness(state: ReviewState) -> ReviewState:
    app_obj = state["application"]
    present_types = {d.doc_type for d in app_obj.documents}
    missing = [t.value for t in REQUIRED_DOCUMENT_TYPES if t not in present_types]

    missing_items = list(missing)
    if not app_obj.courses:
        missing_items.append("course_selection")
    if app_obj.previous_score <= 0:
        missing_items.append("previous_score")

    state["missing_items"] = missing_items
    return state


def _verify_documents(state: ReviewState) -> ReviewState:
    app_obj = state["application"]
    db = state["db"]
    notes: list[str] = []
    all_ok = True

    for doc in app_obj.documents:
        if doc.status != DocumentStatus.pending:
            # Already reviewed manually by an admin; don't override.
            if doc.status == DocumentStatus.rejected:
                all_ok = False
                notes.append(f"{doc.doc_type.value}: previously rejected by admin ({doc.verification_notes})")
            continue

        # Heuristic automated check: a real system would run OCR/parsing here.
        # We flag obviously empty/suspicious uploads and otherwise mark verified.
        looks_valid = doc.original_filename.strip() != "" and doc.doc_type is not None
        explanation = invoke_llm(
            system=(
                "You are an admissions document verification assistant. Given a document's "
                "declared type and filename, give a one-sentence plausibility note. Do not "
                "invent facts about the file's contents beyond its name and type."
            ),
            user=f"Document type: {doc.doc_type.value}. Filename: {doc.original_filename}.",
        )
        doc.status = DocumentStatus.verified if looks_valid else DocumentStatus.rejected
        doc.verification_notes = explanation
        db.add(doc)
        notes.append(f"{doc.doc_type.value}: {doc.status.value} - {explanation}")
        if doc.status == DocumentStatus.rejected:
            all_ok = False

    db.commit()
    state["doc_notes"] = notes
    state["documents_ok"] = all_ok
    return state


def _eligibility_check(state: ReviewState) -> ReviewState:
    app_obj = state["application"]
    program = app_obj.program
    score = app_obj.previous_score
    meets_bar = score >= program.min_eligibility_score

    eligible = meets_bar and state["documents_ok"] and not state["missing_items"]

    reasoning = invoke_llm(
        system=(
            "You are an admissions eligibility assistant. Explain briefly and factually why "
            "an applicant is or isn't eligible, referencing the score comparison given."
        ),
        user=(
            f"Applicant score: {score}. Program minimum: {program.min_eligibility_score}. "
            f"Missing items: {state['missing_items']}. Documents ok: {state['documents_ok']}. "
            f"Meets score bar: {meets_bar}."
        ),
    )

    state["eligibility_score"] = score
    state["eligible"] = eligible
    state["reasoning"] = reasoning
    return state


def _decide(state: ReviewState) -> ReviewState:
    app_obj = state["application"]
    db = state["db"]

    if state["missing_items"]:
        state["decision"] = ApplicationStatus.documents_pending
    elif not state["eligible"]:
        state["decision"] = ApplicationStatus.rejected
    else:
        available = seat_management.seats_available(db, app_obj.program)
        state["decision"] = ApplicationStatus.approved if available > 0 else ApplicationStatus.waitlisted

    return state


def _persist_and_notify(state: ReviewState) -> ReviewState:
    db = state["db"]
    app_obj = state["application"]
    decision = state["decision"]

    app_obj.status = decision
    app_obj.eligibility_score = state.get("eligibility_score")
    app_obj.decision_reason = state.get("reasoning", "")
    from datetime import datetime

    app_obj.decided_at = datetime.utcnow()
    db.add(app_obj)
    db.commit()
    db.refresh(app_obj)

    subject_map = {
        ApplicationStatus.documents_pending: "Action needed: missing items on your application",
        ApplicationStatus.rejected: "Update on your application",
        ApplicationStatus.approved: "Congratulations - your application is approved",
        ApplicationStatus.waitlisted: "You've been waitlisted",
    }
    message_parts = [state.get("reasoning", "")]
    if state.get("missing_items"):
        message_parts.append("Missing: " + ", ".join(state["missing_items"]))
    if state.get("doc_notes"):
        message_parts.append("Document review: " + "; ".join(state["doc_notes"]))

    notifications.queue_notification(
        db,
        user=app_obj.student,
        subject=subject_map.get(decision, "Application status update"),
        message="\n".join(p for p in message_parts if p),
        application_id=app_obj.id,
    )

    return state


def build_review_graph():
    graph = StateGraph(ReviewState)
    graph.add_node("load_application", _load_application)
    graph.add_node("check_completeness", _check_completeness)
    graph.add_node("verify_documents", _verify_documents)
    graph.add_node("eligibility_check", _eligibility_check)
    graph.add_node("decide", _decide)
    graph.add_node("persist_and_notify", _persist_and_notify)

    graph.set_entry_point("load_application")
    graph.add_edge("load_application", "check_completeness")
    graph.add_edge("check_completeness", "verify_documents")
    graph.add_edge("verify_documents", "eligibility_check")
    graph.add_edge("eligibility_check", "decide")
    graph.add_edge("decide", "persist_and_notify")
    graph.add_edge("persist_and_notify", END)

    return graph.compile()


_review_graph = build_review_graph()


def run_review(db: Session, application_id: int) -> Application:
    """Runs the automated review workflow for one application and returns
    the refreshed Application row with its updated status."""
    result: ReviewState = _review_graph.invoke({"db": db, "application_id": application_id})
    return result["application"]
