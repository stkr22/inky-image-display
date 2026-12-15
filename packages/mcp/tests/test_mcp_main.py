"""Settings guard rails and the HTTP bearer gate."""

import httpx2
import pytest
from inky_image_display_mcp.api_client import InkyAPIClient
from inky_image_display_mcp.config import MCPSettings
from inky_image_display_mcp.main import BearerTokenMiddleware
from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route


def test_http_transport_requires_a_bearer_token(monkeypatch):
    monkeypatch.setenv("INKY_MCP_API_URL", "http://inky.test")
    monkeypatch.setenv("INKY_MCP_TRANSPORT", "streamable-http")

    with pytest.raises(ValidationError, match="INKY_MCP_HTTP_BEARER_TOKEN"):
        MCPSettings()


def test_stdio_needs_no_bearer_token(monkeypatch):
    monkeypatch.setenv("INKY_MCP_API_URL", "http://inky.test")

    assert MCPSettings().transport == "stdio"


def test_api_token_is_sent_as_x_api_key(monkeypatch):
    monkeypatch.setenv("INKY_MCP_API_URL", "http://inky.test/")
    monkeypatch.setenv("INKY_MCP_API_TOKEN", "sync-key")

    api = InkyAPIClient.from_settings(MCPSettings())

    assert api._http.headers["x-api-key"] == "sync-key"
    assert api.base_url == "http://inky.test"


def _gated_app() -> BearerTokenMiddleware:
    inner = Starlette(routes=[Route("/mcp", lambda _r: PlainTextResponse("ok"))])
    return BearerTokenMiddleware(inner, "s3cret")


@pytest.mark.parametrize("header", [None, "Bearer wrong", "s3cret", "Bearer s3cret "])
async def test_bearer_gate_rejects_missing_or_wrong_tokens(header):
    headers = {"authorization": header} if header else {}
    async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=_gated_app()), base_url="http://t") as http:
        response = await http.get("/mcp", headers=headers)
    assert response.status_code == 401


async def test_bearer_gate_passes_the_right_token():
    async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=_gated_app()), base_url="http://t") as http:
        response = await http.get("/mcp", headers={"authorization": "Bearer s3cret"})
    assert response.status_code == 200
    assert response.text == "ok"
