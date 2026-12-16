from fastapi import APIRouter

from . import account, auth, mcp, moodle

router = APIRouter(prefix="/api/v1")


@router.get("/")
async def root():
    return {"message": "Hello, World!"}


router.include_router(auth.router)
router.include_router(account.router)
router.include_router(mcp.router)
router.include_router(moodle.router)
