from fastapi import APIRouter, Request

from pine.web import _current_user, _moodle_info

router = APIRouter(prefix="/api/v1")


@router.get("/")
async def root():
    return {"message": "Hello, World!"}


@router.get("/moodle/info")
async def moodle_info(request: Request) -> dict:
    user = await _current_user(request)
    if user is None:
        return {"error": "not logged in"}
    if not user.get("moodle_url") or not user.get("moodle_wstoken"):
        return {"error": "no moodle account connected"}
    info, error = await _moodle_info(user, refresh=True)
    if error:
        return {"error": error}
    return info
