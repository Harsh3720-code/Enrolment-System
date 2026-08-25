"""Conversational enrollment assistant, built as a small LangGraph.

Two nodes: gather_context (pull relevant DB facts - programs, and the
student's own application status/requirements if application_id is given)
and generate_response (LLM call grounded in that context). Keeping this as
a graph rather than a single prompt makes it easy to extend later (e.g. add
a routing node that decides which tools/context to fetch).
"""

from typing import TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.agents.llm import invoke_llm
from app.models import Application, Program
from app.services import seat_management

SYSTEM_PROMPT = (
    "You are the enrollment assistant for a college's automated admissions system. "
    "Answer the student's question using ONLY the context provided below. Be concise, "
    "friendly, and precise about deadlines, required documents, and status. If the "
    "context doesn't contain the answer, say you don't have that information and "
    "suggest contacting admissions."
)


class ChatState(TypedDict, total=False):
    db: Session
    student_id: int
    application_id: int | None
    message: str
    context: str
    reply: str


def _gather_context(state: ChatState) -> ChatState:
    db = state["db"]
    lines: list[str] = []

    programs = db.query(Program).all()
    lines.append("Available programs:")
    for p in programs:
        available = seat_management.seats_available(db, p)
        lines.append(
            f"- {p.name} ({p.code}): min eligibility score {p.min_eligibility_score}, "
            f"fee {p.fee_amount}, seats available {available}/{p.total_seats}"
        )

    app_id = state.get("application_id")
    if app_id:
        app_obj = (
            db.query(Application)
            .filter(Application.id == app_id, Application.student_id == state["student_id"])
            .first()
        )
        if app_obj:
            doc_types_present = {d.doc_type.value for d in app_obj.documents}
            lines.append("")
            lines.append(f"Student's application #{app_obj.id}:")
            lines.append(f"- Program: {app_obj.program.name}")
            lines.append(f"- Status: {app_obj.status.value}")
            lines.append(f"- Eligibility score: {app_obj.eligibility_score}")
            lines.append(f"- Decision reason / notes: {app_obj.decision_reason or 'none yet'}")
            lines.append(f"- Documents uploaded: {sorted(doc_types_present) or 'none'}")
            lines.append(
                "- Required document types: transcript, id_proof "
                "(optional: certificate, photo)"
            )
            payments = app_obj.payments
            lines.append(
                f"- Payment status: {payments[-1].status.value if payments else 'no payment record yet'}"
            )

    state["context"] = "\n".join(lines)
    return state


def _generate_response(state: ChatState) -> ChatState:
    user_prompt = f"Context:\n{state['context']}\n\nStudent question: {state['message']}"
    state["reply"] = invoke_llm(system=SYSTEM_PROMPT, user=user_prompt)
    return state


def build_chat_graph():
    graph = StateGraph(ChatState)
    graph.add_node("gather_context", _gather_context)
    graph.add_node("generate_response", _generate_response)
    graph.set_entry_point("gather_context")
    graph.add_edge("gather_context", "generate_response")
    graph.add_edge("generate_response", END)
    return graph.compile()


_chat_graph = build_chat_graph()


def run_chat(db: Session, student_id: int, message: str, application_id: int | None = None) -> str:
    result: ChatState = _chat_graph.invoke(
        {"db": db, "student_id": student_id, "message": message, "application_id": application_id}
    )
    return result["reply"]
