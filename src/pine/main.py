import logging
from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import FastAPI
from starlette.middleware import Middleware

from pine import db
from pine.api.routes import router
from pine.config import settings
from pine.mcp_server import PineKeyAuth, mcp
from pine.web import router as web_router

log = logging.getLogger("pine")

# streamable http transport, served at exactly /mcp (mounted last in app)
mcp_app = mcp.http_app(
    path="/mcp",
    stateless_http=True,
    middleware=[Middleware(PineKeyAuth)],
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncExitStack() as stack:
        await stack.enter_async_context(mcp_app.lifespan(app))
        try:
            await db.init_db()
        except Exception:
            log.warning("database not reachable at startup", exc_info=True)
        yield


app = FastAPI(
    title="pine",
    description="MCP as a service for moodle",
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


app.mount("/", mcp_app)
