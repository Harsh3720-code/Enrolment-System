"""Seed the database with a demo admin user, sample programs and courses.

Run with: python -m app.seed
"""

from app.auth import hash_password
from app.database import Base, SessionLocal, engine
from app.models import Course, Program, Role, User

DEMO_ADMIN_EMAIL = "admin@college.edu"
DEMO_ADMIN_PASSWORD = "admin123"


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.email == DEMO_ADMIN_EMAIL).first():
            db.add(
                User(
                    email=DEMO_ADMIN_EMAIL,
                    hashed_password=hash_password(DEMO_ADMIN_PASSWORD),
                    full_name="Admissions Admin",
                    role=Role.admin,
                )
            )
            print(f"Created admin user {DEMO_ADMIN_EMAIL} / {DEMO_ADMIN_PASSWORD}")

        if db.query(Program).count() == 0:
            programs_data = [
                {
                    "code": "CS-BSC",
                    "name": "B.Sc. Computer Science",
                    "description": "Undergraduate program covering algorithms, systems and software engineering.",
                    "total_seats": 3,
                    "min_eligibility_score": 60.0,
                    "fee_amount": 1200.0,
                    "courses": [
                        ("CS101", "Introduction to Programming", 4),
                        ("CS201", "Data Structures & Algorithms", 4),
                        ("CS301", "Databases", 3),
                    ],
                },
                {
                    "code": "AI-MSC",
                    "name": "M.Sc. Artificial Intelligence",
                    "description": "Graduate program in machine learning, NLP, and agentic AI systems.",
                    "total_seats": 2,
                    "min_eligibility_score": 70.0,
                    "fee_amount": 2500.0,
                    "courses": [
                        ("AI501", "Machine Learning Foundations", 4),
                        ("AI502", "Natural Language Processing", 3),
                        ("AI503", "Agentic Systems & LLM Orchestration", 3),
                    ],
                },
                {
                    "code": "BA-BSC",
                    "name": "B.Sc. Business Administration",
                    "description": "Undergraduate program in management, finance and operations.",
                    "total_seats": 2,
                    "min_eligibility_score": 50.0,
                    "fee_amount": 1000.0,
                    "courses": [
                        ("BA101", "Principles of Management", 3),
                        ("BA201", "Financial Accounting", 3),
                    ],
                },
            ]
            for p in programs_data:
                program = Program(
                    code=p["code"],
                    name=p["name"],
                    description=p["description"],
                    total_seats=p["total_seats"],
                    min_eligibility_score=p["min_eligibility_score"],
                    fee_amount=p["fee_amount"],
                )
                db.add(program)
                db.flush()
                for code, name, credits in p["courses"]:
                    db.add(Course(program_id=program.id, code=code, name=name, credits=credits))
            print("Seeded programs and courses")

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed()
