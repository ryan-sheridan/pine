from fastapi import APIRouter, HTTPException, Request

from ...api.deps import current_user
from ...api.schemas.account import AccountOut, AccountUpdateIn
from ...services import users as users_service

router = APIRouter(tags=["account"])


# front end /account route
@router.get("/account", response_model=AccountOut)
async def account(request: Request) -> AccountOut:
    user = await current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="not logged in")
    return AccountOut.from_user(user)


# front end account update returns new -> AccountOut
@router.put("/account", response_model=AccountOut)
async def account_update(body: AccountUpdateIn, request: Request) -> AccountOut:
    user = await current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="not logged in")
    updated, error = await users_service.update_account(
        user,
        body.email,
        body.current_password,
        body.new_password,
        body.confirm,
        body.moodle_url.strip(),
        body.moodle_wstoken.strip(),
        body.moodle_disconnect,
    )
    if error:
        raise HTTPException(status_code=422, detail=error)
    assert updated is not None
    return AccountOut.from_user(updated)
