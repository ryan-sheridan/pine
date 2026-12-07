from __future__ import annotations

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


# this file will be huge man
