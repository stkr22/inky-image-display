"""Fixtures: a fake API and an MCP client connected in-process to the server."""

from typing import Any

import httpx2
import pytest
from inky_image_display_mcp.api_client import InkyAPIClient
from inky_image_display_mcp.server import build_server
from mcp import Client
from mcp_fakes import FakeAPI
lazy from mcp_types import CallToolResult, ListToolsResult


class ToolClient:
    """Opens a fresh in-process MCP session per call.

    A session held open across a yield fixture breaks: pytest-asyncio tears
    the fixture down in another task than it was set up in, and anyio's
    cancel scopes inside ``Client`` refuse that. In-process sessions are
    cheap, so one per call sidesteps it while still exercising the full
    protocol (argument validation, schemas, content conversion).
    """

    def __init__(self, fake_api: FakeAPI) -> None:
        # Late-bound so a test can swap fake_api.handle to simulate an outage.
        http = httpx2.AsyncClient(
            base_url="http://inky.test",
            transport=httpx2.MockTransport(lambda r: fake_api.handle(r)),  # noqa: PLW0108
        )
        self._server = build_server(InkyAPIClient(http))

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> CallToolResult:
        async with Client(self._server) as client:
            return await client.call_tool(name, arguments)

    async def list_tools(self) -> ListToolsResult:
        async with Client(self._server) as client:
            return await client.list_tools()


@pytest.fixture
def fake_api() -> FakeAPI:
    return FakeAPI()


@pytest.fixture
def client(fake_api: FakeAPI) -> ToolClient:
    return ToolClient(fake_api)
