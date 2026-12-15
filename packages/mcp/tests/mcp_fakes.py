"""In-process fake of the REST API plus helpers for calling MCP tools.

The fake implements just the endpoints the tools call, with enough state
(current image, pin flag, online) that tests assert on outcomes rather than
on the exact requests made.
"""

import json
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

import httpx2

NOW = "2026-12-15T10:00:00+00:00"
LATER = "2026-12-15T11:00:00+00:00"


def make_image(title: str, **overrides: Any) -> dict[str, Any]:
    image = {
        "id": str(uuid4()),
        "source_name": "immich",
        "source_id": None,
        "sync_job_name": None,
        "storage_path": f"immich/{title.replace(' ', '_')}.jpg",
        "source_url": None,
        "title": title,
        "description": f"A photo of {title}",
        "author": "Ansel",
        "original_width": 800,
        "original_height": 480,
        "is_portrait": False,
        "display_duration_seconds": None,
        "priority": 0,
        "excluded_from_rotation": False,
        "last_displayed_at": None,
        "expires_at": None,
        "created_at": NOW,
        "tags": "beach, summer",
    }
    image.update(overrides)
    return image


def make_device(device_id: str, room: str | None = None, **overrides: Any) -> dict[str, Any]:
    device = {
        "id": str(uuid4()),
        "device_id": device_id,
        "name": None,
        "room": room,
        "device_profile_id": str(uuid4()),
        "display_orientation": "landscape",
        "is_online": True,
        "current_image_id": None,
        "claimed_by_grid_id": None,
        "displayed_since": None,
        "scheduled_next_at": LATER,
        "last_seen": NOW,
        "refresh_state": "ok",
        "refresh_interval_seconds": None,
        "is_pinned": False,
        "current_image": None,
    }
    device.update(overrides)
    return device


@dataclass
class FakeAPI:
    devices: list[dict[str, Any]] = field(default_factory=list)
    images: list[dict[str, Any]] = field(default_factory=list)
    grids: list[dict[str, Any]] = field(default_factory=list)
    books: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    requests: list[httpx2.Request] = field(default_factory=list)

    def add_device(self, device_id: str, room: str | None = None, **overrides: Any) -> dict[str, Any]:
        device = make_device(device_id, room, **overrides)
        self.devices.append(device)
        return device

    def add_image(self, title: str, **overrides: Any) -> dict[str, Any]:
        image = make_image(title, **overrides)
        self.images.append(image)
        return image

    def show(self, device: dict[str, Any], image: dict[str, Any]) -> None:
        device["current_image_id"] = image["id"]
        device["current_image"] = {"id": image["id"], "storage_path": image["storage_path"], "title": image["title"]}
        device["displayed_since"] = NOW

    def device(self, device_id: str) -> dict[str, Any] | None:
        return next((d for d in self.devices if d["device_id"] == device_id), None)

    def image(self, image_id: str) -> dict[str, Any] | None:
        return next((i for i in self.images if i["id"] == image_id), None)

    def mutations(self) -> list[tuple[str, str]]:
        return [(r.method, r.url.path) for r in self.requests if r.method != "GET"]

    def handle(self, request: httpx2.Request) -> httpx2.Response:  # noqa: PLR0911, PLR0912
        self.requests.append(request)
        parts = request.url.path.strip("/").split("/")
        method = request.method
        match parts:
            case ["api", "devices"] if method == "GET":
                return httpx2.Response(200, json=self.devices)
            case ["api", "devices", device_id, *action]:
                device = self.device(device_id)
                if device is None:
                    return httpx2.Response(404, json={"detail": "Device not found"})
                if method == "PATCH":
                    body = json.loads(request.content)
                    if body.get("clear_name"):
                        device["name"] = None
                    elif body.get("name") is not None:
                        taken = [
                            d
                            for d in self.devices
                            if d is not device
                            and body["name"].casefold() in {(d["name"] or "").casefold(), d["device_id"]}
                        ]
                        if taken:
                            detail = f"'{body['name']}' is already used by device {taken[0]['device_id']}"
                            return httpx2.Response(409, json={"detail": detail})
                        device["name"] = body["name"]
                    if "is_pinned" in body:
                        device["is_pinned"] = body["is_pinned"]
                    if body.get("clear_refresh_interval"):
                        device["refresh_interval_seconds"] = None
                    elif body.get("refresh_interval_seconds") is not None:
                        device["refresh_interval_seconds"] = body["refresh_interval_seconds"]
                    return httpx2.Response(200, json=device)
                if not device["is_online"]:
                    return httpx2.Response(404, json={"detail": "Device not connected"})
                if action == ["next"]:
                    candidates = [i for i in self.images if i["id"] != device["current_image_id"]]
                    if not candidates:
                        return httpx2.Response(404, json={"detail": "No suitable image available"})
                    image = candidates[0]
                    self.show(device, image)
                    return httpx2.Response(
                        200,
                        json={
                            "status": "ok",
                            "image_id": image["id"],
                            "title": image["title"],
                            "description": image["description"],
                            "source_name": image["source_name"],
                            "author": image["author"],
                        },
                    )
                if action == ["display"]:
                    image = self.image(json.loads(request.content)["image_id"])
                    if image is None:
                        return httpx2.Response(404, json={"detail": "Image not found"})
                    self.show(device, image)
                    return httpx2.Response(200, json={"status": "ok"})
                if action == ["clear"]:
                    return httpx2.Response(200, json={"status": "ok"})
            case ["api", "grids"]:
                return httpx2.Response(200, json=self.grids)
            case ["api", "images"]:
                search = request.url.params.get("search", "").casefold()
                found = [
                    i
                    for i in self.images
                    if search in f"{i['title']} {i['description']} {i['tags']}".casefold()
                    and request.url.params.get("is_portrait", str(i["is_portrait"]).lower())
                    == str(i["is_portrait"]).lower()
                ]
                limit = int(request.url.params["limit"])
                offset = int(request.url.params["offset"])
                return httpx2.Response(
                    200, json=found[offset : offset + limit], headers={"X-Total-Count": str(len(found))}
                )
            case ["api", "images", image_id, *rest]:
                image = self.image(image_id)
                if image is None:
                    return httpx2.Response(404, json={"detail": "Image not found"})
                if rest == ["books"]:
                    return httpx2.Response(200, json=self.books.get(image_id, []))
                return httpx2.Response(200, json=image)
            case ["media", *_]:
                return httpx2.Response(200, content=b"\xff\xd8jpeg-bytes", headers={"content-type": "image/jpeg"})
        return httpx2.Response(500, json={"detail": f"fake API has no route for {method} {request.url.path}"})


async def call(client: Any, tool: str, **arguments: Any) -> Any:
    """Call a tool and return its structured result, failing loudly on tool errors."""
    result = await client.call_tool(tool, arguments)
    assert not result.is_error, result.content
    return result.structured_content


async def call_error(client: Any, tool: str, **arguments: Any) -> str:
    """Call a tool expected to fail and return its error text."""
    result = await client.call_tool(tool, arguments)
    assert result.is_error
    return " ".join(getattr(block, "text", "") for block in result.content)
