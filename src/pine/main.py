from fastapi import FastAPI

from pine.api.routes import router
from pine.web import router as web_router

app = FastAPI(
    title="pine",
    description="a moodle and personal notes rag thing",
    version="0.1.0",
)

app.include_router(router)
app.include_router(web_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
