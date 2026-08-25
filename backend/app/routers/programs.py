from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Program
from app.schemas import ProgramOut
from app.services import seat_management

router = APIRouter(prefix="/programs", tags=["programs"])


@router.get("", response_model=list[ProgramOut])
def list_programs(db: Session = Depends(get_db)):
    programs = db.query(Program).all()
    out = []
    for p in programs:
        item = ProgramOut.model_validate(p)
        item.seats_taken = seat_management.seats_taken(db, p.id)
        out.append(item)
    return out


@router.get("/{program_id}", response_model=ProgramOut)
def get_program(program_id: int, db: Session = Depends(get_db)):
    program = db.query(Program).filter(Program.id == program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    item = ProgramOut.model_validate(program)
    item.seats_taken = seat_management.seats_taken(db, program.id)
    return item
