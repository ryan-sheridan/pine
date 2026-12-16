from datetime import datetime
from typing import Any

from pydantic import BaseModel


# schemas
# response for account endpoint
class AccountOut(BaseModel):
    id: int
    email: str
    created_at: datetime
    moodle_url: str | None
    moodle_connected: bool

    @classmethod
    def from_user(cls, user: dict[str, Any]) -> AccountOut:
        return cls(
            id=user["id"],
            email=user["email"],
            created_at=user["created_at"],
            moodle_url=user.get("moodle_url"),
            moodle_connected=bool(user.get("moodle_wstoken")),
        )


# response for account update
class AccountUpdateIn(BaseModel):
    email: str
    current_password: str
    new_password: str = ""
    confirm: str = ""
    moodle_url: str = ""
    moodle_wstoken: str = ""
    moodle_disconnect: bool = False
