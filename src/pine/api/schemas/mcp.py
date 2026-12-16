from datetime import datetime

from pydantic import BaseModel


class McpKeyCreateIn(BaseModel):
    name: str = ""


class McpKeyOut(BaseModel):
    id: int
    name: str
    key_hint: str
    created_at: datetime
    last_used_at: datetime | None
    active: bool


class McpKeyCreatedOut(McpKeyOut):
    key: str
