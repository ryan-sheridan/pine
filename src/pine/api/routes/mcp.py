from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response

from ...api.deps import current_user
from ...api.schemas.mcp import McpKeyCreatedOut, McpKeyCreateIn, McpKeyOut
from ...services import mcp as mcp_service

router = APIRouter(tags=["mcp"])


async def _require_user(request: Request) -> dict[str, Any]:
    user = await current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="not logged in")
    return user


@router.get("/mcp/keys", response_model=list[McpKeyOut])
async def list_keys(request: Request) -> list[McpKeyOut]:
    user = await _require_user(request)
    rows = await mcp_service.list_keys(user["id"])
    return [McpKeyOut(**row) for row in rows]


@router.post("/mcp/keys", response_model=McpKeyCreatedOut, status_code=201)
async def create_key(body: McpKeyCreateIn, request: Request) -> McpKeyCreatedOut:
    user = await _require_user(request)
    row, raw = await mcp_service.create_key(user["id"], body.name)
    return McpKeyCreatedOut(**row, key=raw)


@router.post("/mcp/keys/{key_id}/toggle", response_model=McpKeyOut)
async def toggle_key(key_id: int, request: Request) -> McpKeyOut:
    user = await _require_user(request)
    row = await mcp_service.toggle_key(user["id"], key_id)
    if row is None:
        raise HTTPException(status_code=404, detail="key not found")
    return McpKeyOut(**row)


@router.delete("/mcp/keys/{key_id}", status_code=204)
async def delete_key(key_id: int, request: Request) -> Response:
    user = await _require_user(request)
    if not await mcp_service.delete_key(user["id"], key_id):
        raise HTTPException(status_code=404, detail="key not found")
    return Response(status_code=204)
