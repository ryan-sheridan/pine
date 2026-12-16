from fastapi.testclient import TestClient

from pine.main import app

INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "test", "version": "1"},
    },
}


def test_mcp_server_is_mounted():
    with TestClient(app) as client:
        response = client.post(
            "/mcp",
            json=INITIALIZE,
            headers={"Accept": "application/json, text/event-stream"},
        )

    assert response.status_code == 200
    assert "serverInfo" in response.text
    assert "pine" in response.text
