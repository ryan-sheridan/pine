"""Simple Moodle web service REST client.

Every call is just a GET to <moodle_url>/webservice/rest/server.php with the
token, a function name, and JSON format. Nothing clever.
"""

from __future__ import annotations

import html

import httpx


class MoodleError(Exception):
    pass


# every call is a GET to <moodle_url>/webservice/rest/server.php with wstoken, a function name and json format
async def _call(
    url: str, token: str, wsfunction: str, **params: str | int
) -> list | dict:
    query = {
        "wstoken": token,
        "wsfunction": wsfunction,
        "moodlewsrestformat": "json",
        **params,
    }
    full_url = url.rstrip("/") + "/webservice/rest/server.php"
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(full_url, params=query)
            data = response.json()
    except (httpx.HTTPError, ValueError) as exc:  # network err or bad json
        raise MoodleError("could not reach the Moodle site") from exc
    if isinstance(data, dict) and "exception" in data:
        raise MoodleError("Moodle rejected the request (check URL and token)")
    return data


# used for the home page to retrieve general user information
async def get_user_info(url: str, token: str) -> dict:
    info = await _call(url, token, "core_webservice_get_site_info")
    courses = await _call(
        url, token, "core_enrol_get_users_courses", userid=info["userid"]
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
