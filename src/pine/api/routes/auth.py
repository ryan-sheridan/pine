from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response

from ...api.schemas.auth import AuthOut, LoginIn, SignupIn, UserOut
from ...config import settings
from ...services import sessions as sessions_service
from ...services import users as users_service

router = APIRouter(tags=["auth"])


# private method to recieve bearer for request
def _bearer(request: Request) -> str | None:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth.removeprefix("Bearer ")
    return request.cookies.get(settings.session_cookie)


@router.post("/auth/signup", response_model=AuthOut, status_code=201)
async def signup(body: SignupIn) -> AuthOut:
    if body.password != body.confirm:
        raise HTTPException(status_code=422, detail="passwords do not match")
    try:
        user = await users_service.create_user(body.email, body.password)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except users_service.EmailTaken as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    token = await sessions_service.start_session(user["id"], settings.session_ttl_hours)
    return AuthOut(token=token, user=UserOut(**user))


@router.post("/auth/login", response_model=AuthOut)
async def login(body: LoginIn) -> AuthOut:
    user = await users_service.authenticate(body.email, body.password)
    if user is None:
        raise HTTPException(status_code=401, detail="wrong email or password")
    token = await sessions_service.start_session(user["id"], settings.session_ttl_hours)
    return AuthOut(token=token, user=UserOut(**user))


@router.post("/auth/logout")
async def logout(request: Request, response: Response) -> dict[str, Any]:
    token = _bearer(request)
    if token:
        await sessions_service.end_session(token)
    response.delete_cookie(settings.session_cookie, path="/")
    return {"ok": True}
