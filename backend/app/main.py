from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import docs, status, upload
from app.config import settings
from app.db.database import init_db

app = FastAPI(title="Video2Docs API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


app.include_router(upload.router, tags=["upload"])
app.include_router(status.router, tags=["status"])
app.include_router(docs.router, tags=["docs"])


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
