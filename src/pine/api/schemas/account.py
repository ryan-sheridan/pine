from datetime import datetime

from pydantic import BaseModel


# schemas
# response for account endpoint
class AccountOut(BaseModel):
    id: int
    email: str
    created_at: datetime
    moodle_url: str | None
    moodle_wstoken: str | None


# response for account update
class AccountUpdateIn(BaseModel):
    email: str
    current_password: str
    new_password: str = ""
    confirm: str = ""
    moodle_url: str = ""
    moodle_wstoken: str = ""
