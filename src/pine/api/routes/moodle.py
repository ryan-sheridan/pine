from fastapi import APIRouter, Request

from ...api.deps import current_user
from ...api.schemas.moodle import MoodleInfo
from ...services.moodle import service

router = APIRouter(tags=["moodle"])


@router.get("/moodle/info")
async def moodle_info(request: Request) -> MoodleInfo | dict:
    user = await current_user(request)
    if user is None:
        return {"error": "not logged in"}
    if not user.get("moodle_url") or not user.get("moodle_wstoken"):
        return {"error": "no moodle account connected"}
    info, error = await service.cached_user_info(user, refresh=True)
    if error:
        return {"error": error}
    assert info is not None
    return MoodleInfo(**info)
