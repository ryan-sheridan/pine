from fastmcp import FastMCP

# da real mcp
mcp = FastMCP("pine")


@mcp.tool
def ping() -> str:
    return "pong"
