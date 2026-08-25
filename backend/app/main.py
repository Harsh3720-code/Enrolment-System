from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import Base, engine
from app.routers import admin, agent, applications, auth, documents, payments, programs, webhooks

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(settings.upload_dir)), name="uploads")

app.include_router(auth.router)
app.include_router(programs.router)
app.include_router(applications.router)
app.include_router(documents.router)
app.include_router(payments.router)
app.include_router(admin.router)
app.include_router(agent.router)
app.include_router(webhooks.router)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}
