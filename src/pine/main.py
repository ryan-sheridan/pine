import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from pine import db
from pine.api.routes import router
from pine.config import settings
from pine.web import router as web_router

log = logging.getLogger("pine")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await db.init_db()
    except Exception:
        log.warning("database not reachable at startup", exc_info=True)
    yield


app = FastAPI(
    title="pine",
    description="a moodle and personal notes rag thing",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None,
)

app.include_router(router)
app.include_router(web_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
