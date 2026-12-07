from __future__ import annotations

import html
import time
from typing import Any, cast

from . import client

# user_id -> (fetched_at, info); simple in-memory cache, TTL 10 minutes.
MOODLE_TTL_SECONDS = 600
_cache: dict[int, tuple[float, dict]] = {}


# used for the home page to retrieve general user information
async def get_user_info(url: str, token: str) -> dict[str, Any]:
    info = cast(
        dict[str, Any], await client._call(url, token, "core_webservice_get_site_info")
    )
    courses = cast(
        list[dict[str, Any]],
        await client._call(
            url, token, "core_enrol_get_users_courses", userid=info["userid"]
        ),
    )
    return {
        "name": info["fullname"],
        "user_id": info["userid"],
        "courses": [
            {
                "id": c["id"],
                "fullname": html.unescape(c["fullname"]),
                "shortname": c["shortname"],
            }
            for c in courses
        ],
    }


# again, im not hammering NCI per page refresh
async def cached_user_info(
    user: dict[str, Any], refresh: bool
) -> tuple[dict[str, Any] | None, str | None]:

    now = time.time()
    if not refresh:
        cached = _cache.get(user["id"])
        if cached and now - cached[0] < MOODLE_TTL_SECONDS:
            return cached[1], None
    try:
        info = await get_user_info(user["moodle_url"], user["moodle_wstoken"])
    except client.MoodleError as exc:
        return None, str(exc)
    _cache[user["id"]] = (now, info)
    return info, None
