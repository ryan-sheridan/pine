from fastapi import APIRouter, Request
from pydantic import BaseModel

from pine.web import _current_user, _moodle_info

router = APIRouter(prefix="/api/v1")


class Course(BaseModel):
    id: int
    fullname: str
    shortname: str


class MoodleInfo(BaseModel):
    name: str
    user_id: int
    courses: list[Course]


@router.get("/")
async def root():
    return {"message": "Hello, World!"}


@router.get("/moodle/info")
async def moodle_info(request: Request) -> MoodleInfo | dict:
    user = await _current_user(request)
    if user is None:
        return {"error": "not logged in"}
    if not user.get("moodle_url") or not user.get("moodle_wstoken"):
        return {"error": "no moodle account connected"}
    info, error = await _moodle_info(user, refresh=True)
    if error:
        return {"error": error}
    return MoodleInfo(**info)
