"""MCP tools for controlling frames and reading what they show.

Every tool that acts on frames takes a list of frame names, resolves *all*
of them first (see :mod:`inky_image_display_mcp.frames`) and only then acts,
one frame at a time. Per-frame failures (offline panel, empty rotation) are
reported in the result instead of aborting, because "next picture on frames
1-3" with frame 2 unplugged should still advance frames 1 and 3.
"""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 -- pydantic needs it at runtime
from typing import TYPE_CHECKING, Annotated, Literal
from uuid import UUID  # noqa: TC003 -- tool signatures are resolved at runtime

from mcp.server.mcpserver import Image, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations
from pydantic import BaseModel, Field

from inky_image_display_mcp.api_client import APIError
from inky_image_display_mcp.frames import FrameResolutionError, frame_label, resolve_frames

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from inky_image_display_shared.schemas.responses import DeviceResponse, ImageResponse

    from inky_image_display_mcp.api_client import InkyAPIClient

INSTRUCTIONS = """\
Controls Inky e-ink picture frames. Frames are addressed by name: pass the
names the user used ("frame 3", "hallway", "kitchen") — a frame's friendly
name and its device id both work, matching ignores case, spaces and
punctuation, and a room name selects every frame in that room. Pass
"all" for every frame. Expand ranges yourself ("frames 1-3" -> ["1","2","3"]).
Call list_frames when unsure which frames exist.

E-ink panels take ~30 s to repaint, so a frame's reported picture changes
immediately but the physical panel lags. Pinning holds the current picture
until unpinned; unpinned frames rotate on their own schedule.
"""

FrameNames = Annotated[
    list[str],
    Field(
        min_length=1,
        description='Frame names as the user said them, e.g. ["frame 3", "kitchen"], or ["all"].',
    ),
]

_READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
_ACTS_ON_FRAMES = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False)


class PictureRef(BaseModel):
    """A picture's id and title — enough to name it and act on it again."""

    id: UUID
    title: str | None


class PictureSummary(PictureRef):
    """Search-result view of a picture."""

    author: str | None
    source: str = Field(description="Where it came from: immich, gemini, calibre, manual, ...")
    tags: list[str]
    orientation: Literal["portrait", "landscape"]
    width: int | None
    height: int | None
    excluded_from_rotation: bool


class Picture(PictureSummary):
    """Full metadata of a picture."""

    description: str | None
    created_at: datetime
    last_displayed_at: datetime | None
    hold_seconds: int | None = Field(description="How long it stays up once shown; null = frame's interval")
    books: list[str] = Field(description="Titles of the books shown, for bookcase pictures")
    media_url: str = Field(description="Full-size image via the API's media proxy (needs API auth if enabled)")


class FrameSummary(BaseModel):
    """A frame's state at a glance."""

    name: str = Field(description="What to call the frame: its friendly name, or its device id when unnamed")
    device_id: str = Field(description="Technical id; also accepted as a frame name")
    room: str | None
    online: bool
    pinned: bool
    grid: str | None = Field(description="Grid this frame is currently part of, if any")
    showing: PictureRef | None
    showing_since: datetime | None
    next_change_at: datetime | None = Field(description="When rotation will change the picture; null when pinned")
    rotation_interval_seconds: int | None = Field(description="Per-frame override; null = global default")
    refresh_state: str | None = Field(description="Last panel refresh: ok / failed_retrying / failed_stale")
    last_error: str | None


class FrameDetails(FrameSummary):
    """A frame plus everything known about the picture it shows."""

    picture: Picture | None


class FrameList(BaseModel):
    """Result of list_frames."""

    frames: list[FrameSummary]


class FrameDetailsList(BaseModel):
    """Result of describe_frames."""

    frames: list[FrameDetails]


class FrameActionResult(BaseModel):
    """Outcome of an action on one frame."""

    frame: str
    ok: bool
    detail: str
    picture: PictureRef | None = None


class ActionReport(BaseModel):
    """Outcome of an action on several frames."""

    summary: str
    results: list[FrameActionResult]


class PictureSearchResult(BaseModel):
    """Result of search_pictures."""

    total: int = Field(description="Total matches; page with offset when larger than the returned list")
    pictures: list[PictureSummary]


def _tags(raw: str | None) -> list[str]:
    return [t.strip() for t in (raw or "").split(",") if t.strip()]


def _summary_fields(image: ImageResponse) -> dict:
    return {
        "id": image.id,
        "title": image.title,
        "author": image.author,
        "source": image.source_name,
        "tags": _tags(image.tags),
        "orientation": "portrait" if image.is_portrait else "landscape",
        "width": image.original_width,
        "height": image.original_height,
        "excluded_from_rotation": image.excluded_from_rotation,
    }


def _explain(error: APIError) -> str:
    """Turn API errors into something an agent can relay or act on."""
    if error.status_code == 404 and error.detail == "Device not connected":  # noqa: PLR2004
        return "frame is offline"
    if error.status_code == 404 and error.detail == "No suitable image available":  # noqa: PLR2004
        return "no picture available for this frame's rotation"
    return error.detail


def _display_name(device: DeviceResponse) -> str:
    return device.name or device.device_id


def _report(verb: str, results: list[FrameActionResult]) -> ActionReport:
    done = sum(r.ok for r in results)
    return ActionReport(summary=f"{verb} {done} of {len(results)} frame(s)", results=results)


def build_server(api: InkyAPIClient) -> MCPServer:  # noqa: PLR0915 -- one closure per tool
    """Create the MCP server with its tools bound to ``api``."""
    server = MCPServer(name="inky-image-display", instructions=INSTRUCTIONS)

    async def frames_for(names: list[str]) -> list[DeviceResponse]:
        try:
            devices = await api.list_devices()
        except APIError as exc:
            raise ToolError(f"Could not list frames: {exc.detail}") from exc
        try:
            return resolve_frames(names, devices)
        except FrameResolutionError as exc:
            raise ToolError(str(exc)) from exc

    async def grid_names(devices: list[DeviceResponse]) -> dict[UUID, str]:
        # Grids are fetched only when a frame is in one: most calls never need them.
        if not any(d.claimed_by_grid_id for d in devices):
            return {}
        try:
            return {g.id: g.name for g in await api.list_grids()}
        except APIError:
            return {}

    def summarize(device: DeviceResponse, grids: dict[UUID, str]) -> dict:
        current = device.current_image
        return {
            "name": _display_name(device),
            "device_id": device.device_id,
            "room": device.room,
            "online": device.is_online,
            "pinned": device.is_pinned,
            "grid": grids.get(device.claimed_by_grid_id, "unnamed grid") if device.claimed_by_grid_id else None,
            "showing": PictureRef(id=current.id, title=current.title) if current else None,
            "showing_since": device.displayed_since,
            "next_change_at": None if device.is_pinned else device.scheduled_next_at,
            "rotation_interval_seconds": device.refresh_interval_seconds,
            "refresh_state": device.refresh_state,
            "last_error": device.last_error,
        }

    async def picture(image_id: UUID) -> Picture:
        image = await api.get_image(image_id)
        books = await api.image_books(image_id)
        return Picture(
            **_summary_fields(image),
            description=image.description,
            created_at=image.created_at,
            last_displayed_at=image.last_displayed_at,
            hold_seconds=image.display_duration_seconds,
            books=[b.title for b in books],
            media_url=api.base_url + api.media_path(image.storage_path),
        )

    async def for_each(
        devices: list[DeviceResponse], action: Callable[[DeviceResponse], Awaitable[FrameActionResult]]
    ) -> list[FrameActionResult]:
        # Sequential on purpose: "next" picks from a shared FIFO, and parallel
        # picks for several frames could hand them the same picture.
        results = []
        for device in devices:
            try:
                results.append(await action(device))
            except APIError as exc:
                results.append(FrameActionResult(frame=_display_name(device), ok=False, detail=_explain(exc)))
        return results

    @server.tool(annotations=_READ_ONLY)
    async def list_frames() -> FrameList:
        """List all frames with what they show, whether they are online/pinned, and when they change next."""
        try:
            devices = await api.list_devices()
        except APIError as exc:
            raise ToolError(f"Could not list frames: {exc.detail}") from exc
        grids = await grid_names(devices)
        return FrameList(frames=[FrameSummary(**summarize(d, grids)) for d in devices])

    @server.tool(annotations=_READ_ONLY)
    async def describe_frames(frames: FrameNames) -> FrameDetailsList:
        """Describe what is on these frames: state plus full metadata of each current picture.

        Answers "what am I seeing on frame 2?". To actually look at the
        picture, use view_frames.
        """
        devices = await frames_for(frames)
        grids = await grid_names(devices)
        details = []
        for device in devices:
            current = None
            if device.current_image_id is not None:
                try:
                    current = await picture(device.current_image_id)
                except APIError as exc:
                    if exc.status_code != 404:  # noqa: PLR2004 -- 404: picture deleted since
                        raise ToolError(f"Could not load picture of {_display_name(device)}: {exc.detail}") from exc
            details.append(FrameDetails(**summarize(device, grids), picture=current))
        return FrameDetailsList(frames=details)

    @server.tool(annotations=_READ_ONLY, structured_output=False)
    async def view_frames(
        frames: FrameNames,
        width: Annotated[
            Literal[240, 480, 960], Field(description="Thumbnail width in px; larger shows more detail")
        ] = 480,
    ) -> list[str | Image]:
        """Return a thumbnail of the picture each frame shows, so you can see and describe it."""
        devices = await frames_for(frames)
        content: list[str | Image] = []
        for device in devices:
            current = device.current_image
            if current is None:
                content.append(f"{frame_label(device)}: showing nothing")
                continue
            try:
                data, mime = await api.thumbnail(current.storage_path, width)
            except APIError as exc:
                content.append(f"{frame_label(device)}: '{current.title}' (preview unavailable: {exc.detail})")
                continue
            content.append(f"{frame_label(device)}: '{current.title or 'untitled'}' ({current.id})")
            content.append(Image(data=data, format=mime.removeprefix("image/").split(";")[0]))
        return content

    @server.tool(annotations=_ACTS_ON_FRAMES)
    async def next_picture(frames: FrameNames) -> ActionReport:
        """Advance frames to the next picture in their rotation.

        Works on pinned frames too; they stay pinned on the new picture.
        """
        devices = await frames_for(frames)

        async def advance(device: DeviceResponse) -> FrameActionResult:
            shown = await api.next_image(device.device_id)
            return FrameActionResult(
                frame=_display_name(device),
                ok=True,
                detail="now showing the next picture",
                picture=PictureRef(id=shown.image_id, title=shown.title),
            )

        return _report("Advanced", await for_each(devices, advance))

    @server.tool(annotations=_ACTS_ON_FRAMES)
    async def show_picture(
        frames: FrameNames,
        picture_id: Annotated[UUID, Field(description="Picture id from search_pictures or describe_frames")],
        pin: Annotated[bool, Field(description="Also pin, so rotation does not replace it")] = False,
    ) -> ActionReport:
        """Show a specific picture on frames, cropping it to each panel's size when needed."""
        devices = await frames_for(frames)
        try:
            image = await api.get_image(picture_id)
        except APIError as exc:
            raise ToolError(f"Picture {picture_id}: {exc.detail}") from exc
        ref = PictureRef(id=image.id, title=image.title)

        async def show(device: DeviceResponse) -> FrameActionResult:
            await api.display_image(device.device_id, image.id, fit="auto")
            detail = "showing the picture"
            if pin and not device.is_pinned:
                await api.update_device(device.device_id, {"is_pinned": True})
                detail += " (pinned)"
            return FrameActionResult(frame=_display_name(device), ok=True, detail=detail, picture=ref)

        return _report("Updated", await for_each(devices, show))

    @server.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True, open_world_hint=False))
    async def clear_frames(frames: FrameNames) -> ActionReport:
        """Blank the panels. The picture returns on the next rotation (unless the frame is pinned)."""
        devices = await frames_for(frames)

        async def clear(device: DeviceResponse) -> FrameActionResult:
            await api.clear(device.device_id)
            return FrameActionResult(frame=_display_name(device), ok=True, detail="cleared")

        return _report("Cleared", await for_each(devices, clear))

    async def set_pinned(frames: list[str], pinned: bool) -> ActionReport:
        devices = await frames_for(frames)

        async def update(device: DeviceResponse) -> FrameActionResult:
            updated = await api.update_device(device.device_id, {"is_pinned": pinned})
            current = updated.current_image
            return FrameActionResult(
                frame=_display_name(device),
                ok=True,
                detail="pinned" if pinned else "unpinned; rotation resumes",
                picture=PictureRef(id=current.id, title=current.title) if current else None,
            )

        return _report("Pinned" if pinned else "Unpinned", await for_each(devices, update))

    @server.tool(annotations=_ACTS_ON_FRAMES)
    async def pin_frames(frames: FrameNames) -> ActionReport:
        """Pin frames so they keep their current picture until unpinned."""
        return await set_pinned(frames, pinned=True)

    @server.tool(annotations=_ACTS_ON_FRAMES)
    async def unpin_frames(frames: FrameNames) -> ActionReport:
        """Unpin frames so they rotate pictures on their schedule again."""
        return await set_pinned(frames, pinned=False)

    @server.tool(annotations=_ACTS_ON_FRAMES)
    async def set_rotation_interval(
        frames: FrameNames,
        seconds: Annotated[
            int | None,
            Field(description="How often to change pictures, in seconds; null resets to the global default"),
        ],
    ) -> ActionReport:
        """Set how often frames change pictures."""
        devices = await frames_for(frames)
        patch = {"clear_refresh_interval": True} if seconds is None else {"refresh_interval_seconds": seconds}

        async def update(device: DeviceResponse) -> FrameActionResult:
            updated = await api.update_device(device.device_id, patch)
            interval = updated.refresh_interval_seconds
            detail = f"rotates every {interval} s" if interval else "rotates on the global default"
            return FrameActionResult(frame=_display_name(device), ok=True, detail=detail)

        return _report("Updated", await for_each(devices, update))

    @server.tool(annotations=_ACTS_ON_FRAMES)
    async def rename_frame(
        frame: Annotated[str, Field(description="The frame to rename, by its current name, id or a unique match")],
        name: Annotated[
            str | None, Field(description="New friendly name; null removes it so the device id is shown again")
        ],
    ) -> FrameActionResult:
        """Give one frame a friendly name (or remove it). Names are unique across frames."""
        devices = await frames_for([frame])
        if len(devices) != 1:
            names = ", ".join(frame_label(d) for d in devices)
            raise ToolError(f"'{frame}' matches several frames ({names}); rename them one at a time.")
        device = devices[0]
        patch = {"clear_name": True} if name is None else {"name": name}
        try:
            updated = await api.update_device(device.device_id, patch)
        except APIError as exc:
            raise ToolError(f"Could not rename {_display_name(device)}: {exc.detail}") from exc
        detail = f"renamed to '{updated.name}'" if updated.name else f"name removed; shown as {updated.device_id}"
        return FrameActionResult(frame=_display_name(updated), ok=True, detail=detail)

    @server.tool(annotations=_READ_ONLY)
    async def search_pictures(
        query: Annotated[str | None, Field(description="Matches title, description or tags; omit to browse")] = None,
        orientation: Literal["portrait", "landscape"] | None = None,
        limit: Annotated[int, Field(ge=1, le=100)] = 20,
        offset: Annotated[int, Field(ge=0)] = 0,
    ) -> PictureSearchResult:
        """Find pictures in the library, e.g. to pick one for show_picture."""
        is_portrait = None if orientation is None else orientation == "portrait"
        try:
            images, total = await api.search_images(query, is_portrait=is_portrait, limit=limit, offset=offset)
        except APIError as exc:
            raise ToolError(f"Search failed: {exc.detail}") from exc
        return PictureSearchResult(total=total, pictures=[PictureSummary(**_summary_fields(i)) for i in images])

    @server.tool(annotations=_READ_ONLY)
    async def get_picture(picture_id: UUID) -> Picture:
        """Full metadata of one picture by id."""
        try:
            return await picture(picture_id)
        except APIError as exc:
            raise ToolError(f"Picture {picture_id}: {exc.detail}") from exc

    return server
