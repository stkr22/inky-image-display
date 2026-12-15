"""End-to-end tool behaviour through a real MCP client against the fake API."""

import base64

import httpx2
import pytest
from mcp_fakes import FakeAPI, call, call_error


@pytest.fixture
def three_frames(fake_api: FakeAPI) -> FakeAPI:
    beach = fake_api.add_image("beach")
    fake_api.add_image("mountain")
    fake_api.add_image("forest", is_portrait=True, tags="trees")
    for n in (1, 2, 3):
        fake_api.add_device(f"frame-{n}", "Kitchen" if n > 1 else "Hallway")
    fake_api.show(fake_api.devices[0], beach)
    return fake_api


async def test_tools_are_annotated_read_only_or_not(client):
    tools = {t.name: t for t in (await client.list_tools()).tools}
    assert tools["describe_frames"].annotations.read_only_hint is True
    assert tools["next_picture"].annotations.read_only_hint is False
    assert tools["clear_frames"].annotations.destructive_hint is True


async def test_list_frames_reports_state(client, three_frames):
    three_frames.devices[2]["is_pinned"] = True

    frames = (await call(client, "list_frames"))["frames"]

    assert [f["name"] for f in frames] == ["frame-1", "frame-2", "frame-3"]
    assert frames[0]["showing"]["title"] == "beach"
    assert frames[0]["next_change_at"] is not None
    # A pinned frame never changes on its own, so no next change is reported.
    assert frames[2]["pinned"] is True
    assert frames[2]["next_change_at"] is None


async def test_list_frames_names_the_grid_a_frame_belongs_to(client, three_frames):
    grid_id = "11111111-1111-1111-1111-111111111111"
    three_frames.grids.append(
        {
            "id": grid_id,
            "name": "Living room wall",
            "width_cm": 100,
            "height_cm": 50,
            "current_image_id": None,
            "displayed_since": None,
            "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00",
        }
    )
    three_frames.devices[1]["claimed_by_grid_id"] = grid_id

    frames = (await call(client, "list_frames"))["frames"]

    assert [f["grid"] for f in frames] == [None, "Living room wall", None]


async def test_describe_frames_includes_picture_metadata_and_books(client, three_frames):
    beach = three_frames.images[0]
    three_frames.books[beach["id"]] = [{"position": 0, "book_id": 7, "title": "Moby Dick"}]

    frames = (await call(client, "describe_frames", frames=["frame 1", "2"]))["frames"]

    shown = frames[0]["picture"]
    assert shown["title"] == "beach"
    assert shown["description"] == "A photo of beach"
    assert shown["tags"] == ["beach", "summer"]
    assert shown["books"] == ["Moby Dick"]
    assert shown["media_url"] == "http://inky.test/media/immich/beach.jpg"
    assert frames[1]["name"] == "frame-2"
    assert frames[1]["picture"] is None


async def test_describe_frames_tolerates_a_deleted_current_picture(client, three_frames):
    three_frames.images.pop(0)  # frame-1 still points at it

    frames = (await call(client, "describe_frames", frames=["frame-1"]))["frames"]

    assert frames[0]["picture"] is None
    assert frames[0]["showing"]["title"] == "beach"


async def test_view_frames_returns_a_thumbnail_per_frame(client, three_frames):
    result = await client.call_tool("view_frames", {"frames": ["frame-1", "frame-2"], "width": 240})

    assert not result.is_error
    kinds = [block.type for block in result.content]
    assert kinds == ["text", "image", "text"]
    assert base64.b64decode(result.content[1].data) == b"\xff\xd8jpeg-bytes"
    assert result.content[1].mime_type == "image/jpeg"
    assert "showing nothing" in result.content[2].text
    media = [r for r in three_frames.requests if r.url.path.startswith("/media/")]
    assert media[0].url.params["w"] == "240"


async def test_next_picture_on_several_frames(client, three_frames):
    report = await call(client, "next_picture", frames=["frame 1", "frame 2"])

    assert report["summary"] == "Advanced 2 of 2 frame(s)"
    assert report["results"][0]["picture"]["title"] == "mountain"
    assert three_frames.devices[0]["current_image"]["title"] == "mountain"


async def test_an_offline_frame_does_not_stop_the_others(client, three_frames):
    three_frames.devices[1]["is_online"] = False

    report = await call(client, "next_picture", frames=["all"])

    assert report["summary"] == "Advanced 2 of 3 frame(s)"
    failed = report["results"][1]
    assert failed == {"frame": "frame-2", "ok": False, "detail": "frame is offline", "picture": None}


async def test_unknown_frame_changes_nothing(client, three_frames):
    error = await call_error(client, "next_picture", frames=["frame 1", "garage"])

    assert "No frame matches 'garage'" in error
    assert three_frames.mutations() == []


async def test_ambiguous_frame_is_reported_not_guessed(client, three_frames):
    error = await call_error(client, "pin_frames", frames=["frame"])

    assert "ambiguous" in error
    assert three_frames.mutations() == []


async def test_pin_and_unpin_by_room(client, three_frames):
    report = await call(client, "pin_frames", frames=["kitchen"])

    assert [r["frame"] for r in report["results"]] == ["frame-2", "frame-3"]
    assert [d["is_pinned"] for d in three_frames.devices] == [False, True, True]

    await call(client, "unpin_frames", frames=["frame-3"])
    assert [d["is_pinned"] for d in three_frames.devices] == [False, True, False]


async def test_show_picture_with_pin(client, three_frames):
    forest = three_frames.images[2]

    report = await call(client, "show_picture", frames=["2", "3"], picture_id=forest["id"], pin=True)

    assert report["summary"] == "Updated 2 of 2 frame(s)"
    assert all(d["current_image_id"] == forest["id"] and d["is_pinned"] for d in three_frames.devices[1:])
    display = next(r for r in three_frames.requests if r.url.path.endswith("/display"))
    # The agent cannot know panel sizes, so the API is asked to crop to fit.
    assert b'"fit":"auto"' in display.content


async def test_show_unknown_picture_changes_nothing(client, three_frames):
    error = await call_error(
        client, "show_picture", frames=["frame-1"], picture_id="00000000-0000-0000-0000-000000000000"
    )

    assert "Image not found" in error
    assert three_frames.mutations() == []


async def test_clear_frames(client, three_frames):
    report = await call(client, "clear_frames", frames=["frame-1"])

    assert report["results"][0]["detail"] == "cleared"
    assert three_frames.mutations() == [("POST", "/api/devices/frame-1/clear")]


async def test_set_and_reset_rotation_interval(client, three_frames):
    report = await call(client, "set_rotation_interval", frames=["frame-1"], seconds=900)
    assert report["results"][0]["detail"] == "rotates every 900 s"

    report = await call(client, "set_rotation_interval", frames=["frame-1"], seconds=None)
    assert report["results"][0]["detail"] == "rotates on the global default"
    assert three_frames.devices[0]["refresh_interval_seconds"] is None


@pytest.mark.usefixtures("three_frames")
async def test_search_pictures_filters_and_pages(client):
    result = await call(client, "search_pictures", query="TREES", orientation="portrait")

    assert result["total"] == 1
    assert result["pictures"][0]["title"] == "forest"
    assert result["pictures"][0]["orientation"] == "portrait"

    page = await call(client, "search_pictures", limit=1, offset=1)
    assert page["total"] == 3
    assert [p["title"] for p in page["pictures"]] == ["mountain"]


async def test_get_picture(client, three_frames):
    mountain = three_frames.images[1]

    result = await call(client, "get_picture", picture_id=mountain["id"])

    assert result["title"] == "mountain"
    assert result["books"] == []


async def test_api_unreachable_is_a_tool_error(fake_api, client):
    def down(_request):
        raise httpx2.ConnectError("connection refused")

    fake_api.handle = down

    error = await call_error(client, "list_frames")

    assert "API unreachable" in error


async def test_named_frames_are_listed_and_addressed_by_name(client, three_frames):
    three_frames.devices[0]["name"] = "Hallway frame"

    frames = (await call(client, "list_frames"))["frames"]
    assert (frames[0]["name"], frames[0]["device_id"]) == ("Hallway frame", "frame-1")
    assert frames[1]["name"] == "frame-2"

    report = await call(client, "pin_frames", frames=["hallway frame"])
    assert report["results"][0]["frame"] == "Hallway frame"
    assert three_frames.devices[0]["is_pinned"] is True


async def test_rename_frame_sets_and_clears(client, three_frames):
    result = await call(client, "rename_frame", frame="frame 2", name="Fridge")
    assert result["detail"] == "renamed to 'Fridge'"
    assert three_frames.devices[1]["name"] == "Fridge"

    result = await call(client, "rename_frame", frame="fridge", name=None)
    assert result["detail"] == "name removed; shown as frame-2"
    assert three_frames.devices[1]["name"] is None


async def test_rename_frame_reports_a_taken_name(client, three_frames):
    error = await call_error(client, "rename_frame", frame="frame 2", name="frame-1")

    assert "already used by device frame-1" in error
    assert three_frames.devices[1]["name"] is None


async def test_rename_frame_refuses_a_whole_room(client, three_frames):
    error = await call_error(client, "rename_frame", frame="kitchen", name="Fridge")

    assert "one at a time" in error
    assert three_frames.mutations() == []
