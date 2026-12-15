"""Settings for the MCP server, read from ``INKY_MCP_*`` environment variables."""

from typing import Literal, Self

from pydantic import Field, HttpUrl, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class MCPSettings(BaseSettings):
    """Connection and transport settings.

    The server is a thin client of the REST API rather than a module inside
    it, so it needs the API's address and — once the API enforces auth — the
    full-access machine token (``API_SYNC_TOKEN``). Device tokens are not
    enough: they only grant registration.
    """

    model_config = SettingsConfigDict(env_prefix="INKY_MCP_")

    api_url: HttpUrl = Field(description="Base URL of the Inky Image Display API, e.g. http://inky.lan:8000")
    api_token: SecretStr | None = Field(
        default=None, description="Machine token sent as x-api-key (the API's API_SYNC_TOKEN)"
    )
    timeout_seconds: float = Field(default=30.0, gt=0, description="HTTP timeout per API request")

    transport: Literal["stdio", "streamable-http"] = Field(
        default="stdio", description="stdio for local agents; streamable-http to serve agents over the network"
    )
    host: str = Field(default="127.0.0.1", description="Bind address for streamable-http")
    port: int = Field(default=8100, ge=1, le=65535, description="Bind port for streamable-http")
    http_bearer_token: SecretStr | None = Field(
        default=None, description="Bearer token every streamable-http client must present"
    )

    @model_validator(mode="after")
    def _http_needs_bearer(self) -> Self:
        """Refuse to serve HTTP without a bearer token.

        The server holds a full-access API token, so an unauthenticated HTTP
        endpoint would let anyone who can reach the port bypass the API's
        OIDC login. stdio is exempt: only the local process that spawned the
        server can talk to it.
        """
        if self.transport == "streamable-http" and self.http_bearer_token is None:
            msg = "INKY_MCP_HTTP_BEARER_TOKEN is required when INKY_MCP_TRANSPORT=streamable-http"
            raise ValueError(msg)
        return self
