"""Async client for the subset of the REST API the MCP tools need.

Responses are parsed with the shared ``responses`` models — the same ones
the API serialises with — so a contract change fails loudly here instead of
surfacing as a confusing answer from the agent.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal
from urllib.parse import quote

import httpx2
from inky_image_display_shared.schemas.responses import (
    DeviceResponse,
    GridResponse,
    ImageBookResponse,
    ImageResponse,
    NextImageResponse,
)

if TYPE_CHECKING:
    from uuid import UUID

    from inky_image_display_mcp.config import MCPSettings


class APIError(Exception):
    """A non-2xx answer from the API, carrying its ``detail`` for the agent."""

    def __init__(self, status_code: int, detail: str) -> None:
        """Keep status and detail separately so callers can branch on the status."""
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail


def _detail(response: httpx2.Response) -> str:
    """Extract FastAPI's ``detail`` message, falling back to the raw body."""
    try:
        body = response.json()
    except ValueError:
        return response.text or response.reason_phrase
    if isinstance(body, dict) and "detail" in body:
        return str(body["detail"])
    return str(body)


class InkyAPIClient:
    """Thin typed wrapper around the API's device, image and grid endpoints."""

    def __init__(self, http: httpx2.AsyncClient) -> None:
        """Wrap a preconfigured client; tests pass one with a mock transport."""
        self._http = http

    @classmethod
    def from_settings(cls, settings: MCPSettings) -> InkyAPIClient:
        """Build a client with the machine token as ``x-api-key``.

        The API ignores the header while its auth is disabled, so sending it
        unconditionally keeps one code path for both modes.
        """
        headers = {"x-api-key": settings.api_token.get_secret_value()} if settings.api_token else {}
        return cls(
            httpx2.AsyncClient(
                base_url=str(settings.api_url).rstrip("/"),
                timeout=httpx2.Timeout(settings.timeout_seconds),
                headers=headers,
            )
        )

    @property
    def base_url(self) -> str:
        """API base URL, used to build browser-openable media links."""
        return str(self._http.base_url).rstrip("/")

    async def aclose(self) -> None:
        """Close the underlying HTTP client."""
        await self._http.aclose()

    async def _request(self, method: str, path: str, **kwargs: Any) -> httpx2.Response:
        try:
            response = await self._http.request(method, path, **kwargs)
        except httpx2.HTTPError as exc:
            # Transport failures (DNS, refused, timeout) become the same error
            # type as HTTP failures so tools report them per frame instead of
            # aborting a multi-frame operation halfway through.
            raise APIError(0, f"API unreachable: {exc}") from exc
        if response.is_error:
            raise APIError(response.status_code, _detail(response))
        return response

    # --- Devices ---

    async def list_devices(self) -> list[DeviceResponse]:
        """Every registered device with its current image summary."""
        response = await self._request("GET", "/api/devices")
        return [DeviceResponse.model_validate(d) for d in response.json()]

    async def update_device(self, device_id: str, patch: dict[str, Any]) -> DeviceResponse:
        """PATCH editable device fields (pin flag, rotation interval)."""
        response = await self._request("PATCH", f"/api/devices/{quote(device_id, safe='')}", json=patch)
        return DeviceResponse.model_validate(response.json())

    async def next_image(self, device_id: str) -> NextImageResponse:
        """Advance the device to the next image in its rotation."""
        response = await self._request("POST", f"/api/devices/{quote(device_id, safe='')}/next")
        return NextImageResponse.model_validate(response.json())

    async def display_image(self, device_id: str, image_id: UUID, fit: Literal["exact", "auto"]) -> None:
        """Push a specific image to the device."""
        await self._request(
            "POST",
            f"/api/devices/{quote(device_id, safe='')}/display",
            json={"image_id": str(image_id), "fit": fit},
        )

    async def clear(self, device_id: str) -> None:
        """Blank the panel."""
        await self._request("POST", f"/api/devices/{quote(device_id, safe='')}/clear")

    # --- Grids ---

    async def list_grids(self) -> list[GridResponse]:
        """Grids, only needed to name the grid a frame is claimed by."""
        response = await self._request("GET", "/api/grids")
        return [GridResponse.model_validate(g) for g in response.json()]

    # --- Images ---

    async def get_image(self, image_id: UUID) -> ImageResponse:
        """Full metadata of one image."""
        response = await self._request("GET", f"/api/images/{image_id}")
        return ImageResponse.model_validate(response.json())

    async def image_books(self, image_id: UUID) -> list[ImageBookResponse]:
        """Books shown on an image (empty for non-bookcase images)."""
        response = await self._request("GET", f"/api/images/{image_id}/books")
        return [ImageBookResponse.model_validate(b) for b in response.json()]

    async def search_images(
        self, search: str | None, *, is_portrait: bool | None, limit: int, offset: int
    ) -> tuple[list[ImageResponse], int]:
        """One page of matching images plus the total match count."""
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if search:
            params["search"] = search
        if is_portrait is not None:
            params["is_portrait"] = is_portrait
        response = await self._request("GET", "/api/images", params=params)
        images = [ImageResponse.model_validate(i) for i in response.json()]
        total = int(response.headers.get("X-Total-Count", len(images)))
        return images, total

    def media_path(self, storage_path: str) -> str:
        """Path of the media proxy for an object key (slashes kept as path separators)."""
        return f"/media/{quote(storage_path)}"

    async def thumbnail(self, storage_path: str, width: int) -> tuple[bytes, str]:
        """Downscaled JPEG of an image via the API's media proxy."""
        response = await self._request("GET", self.media_path(storage_path), params={"w": width})
        return response.content, response.headers.get("content-type", "image/jpeg")
