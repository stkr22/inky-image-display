"""Entry point: ``inky-image-display-mcp`` (stdio by default)."""

from __future__ import annotations

import hmac
import logging
from typing import TYPE_CHECKING

import anyio
import uvicorn

from inky_image_display_mcp.api_client import InkyAPIClient
from inky_image_display_mcp.config import MCPSettings
from inky_image_display_mcp.server import build_server

if TYPE_CHECKING:
    from starlette.types import ASGIApp, Receive, Scope, Send

logger = logging.getLogger(__name__)


class BearerTokenMiddleware:
    """Reject HTTP requests without the configured bearer token.

    A static token instead of the SDK's OAuth resource-server support: the
    API already keeps Zitadel for humans and static tokens for machines (see
    docs/auth.md), and an agent config can carry a header but not an OAuth
    dance against an IdP this server doesn't know about.
    """

    def __init__(self, app: ASGIApp, token: str) -> None:
        """Wrap ``app``; ``token`` is compared in constant time."""
        self._app = app
        self._expected = f"Bearer {token}".encode()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Pass lifespan events through; gate every HTTP request."""
        if scope["type"] == "http":
            supplied = dict(scope["headers"]).get(b"authorization", b"")
            if not hmac.compare_digest(supplied, self._expected):
                await send(
                    {"type": "http.response.start", "status": 401, "headers": [(b"content-type", b"text/plain")]}
                )
                await send({"type": "http.response.body", "body": b"Unauthorized"})
                return
        await self._app(scope, receive, send)


async def serve(settings: MCPSettings) -> None:
    """Run the server on the configured transport until it exits."""
    api = InkyAPIClient.from_settings(settings)
    server = build_server(api)
    try:
        if settings.transport == "stdio":
            await server.run_stdio_async()
            return
        token = settings.http_bearer_token
        if token is None:  # guarded by MCPSettings; re-checked so the type narrows
            msg = "http_bearer_token is required for streamable-http"
            raise RuntimeError(msg)
        app = BearerTokenMiddleware(server.streamable_http_app(host=settings.host), token.get_secret_value())
        logger.info("Serving MCP over streamable-http on %s:%d/mcp", settings.host, settings.port)
        await uvicorn.Server(uvicorn.Config(app, host=settings.host, port=settings.port)).serve()
    finally:
        await api.aclose()


def main() -> None:
    """Load settings from the environment and serve."""
    # No shared setup_logging() here: its handler writes to stdout, which
    # stdio uses for the protocol itself. MCPServer configures stderr logging.
    anyio.run(serve, MCPSettings())
