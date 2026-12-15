"""Frame-name resolution: forgiving about spelling, never guessing between frames."""

import pytest
from inky_image_display_mcp.frames import FrameResolutionError, resolve_frames
from inky_image_display_shared.schemas.responses import DeviceResponse
from mcp_fakes import make_device


def _devices(*specs: tuple[str, str | None], names: dict[str, str] | None = None) -> list[DeviceResponse]:
    names = names or {}
    return [
        DeviceResponse.model_validate(make_device(device_id, room, name=names.get(device_id)))
        for device_id, room in specs
    ]


def _names(devices: list[DeviceResponse]) -> list[str]:
    return [d.device_id for d in devices]


FRAMES = _devices(("frame-1", "Hallway"), ("frame-2", "Kitchen"), ("frame-3", "Kitchen"), ("frame-13", "Office"))


@pytest.mark.parametrize("selector", ["frame-3", "FRAME-3", "Frame 3", "frame3", "frame_3", "3"])
def test_spellings_of_one_frame_resolve_to_it(selector):
    assert _names(resolve_frames([selector], FRAMES)) == ["frame-3"]


def test_digit_token_does_not_match_a_longer_number():
    """'1' means frame-1, not frame-13."""
    assert _names(resolve_frames(["1"], FRAMES)) == ["frame-1"]


def test_room_selects_every_frame_in_it():
    assert _names(resolve_frames(["kitchen"], FRAMES)) == ["frame-2", "frame-3"]


def test_all_selects_everything():
    assert _names(resolve_frames(["all"], FRAMES)) == _names(FRAMES)


def test_order_is_kept_and_duplicates_dropped():
    assert _names(resolve_frames(["3", "frame 1", "frame-3"], FRAMES)) == ["frame-3", "frame-1"]


def test_resolves_by_uuid():
    assert _names(resolve_frames([str(FRAMES[1].id)], FRAMES)) == ["frame-2"]


def test_unknown_name_lists_known_frames():
    with pytest.raises(FrameResolutionError, match=r"No frame matches 'garage'.*frame-1 \(Hallway\)"):
        resolve_frames(["garage"], FRAMES)


def test_ambiguous_partial_match_is_refused_with_candidates():
    with pytest.raises(FrameResolutionError, match=r"ambiguous.*frame-1.*frame-2"):
        resolve_frames(["frame"], FRAMES)


def test_one_bad_name_fails_the_whole_selection():
    with pytest.raises(FrameResolutionError):
        resolve_frames(["frame-1", "nope"], FRAMES)


def test_empty_selection_is_refused():
    with pytest.raises(FrameResolutionError):
        resolve_frames([], FRAMES)


NAMED = _devices(
    ("inky-a1b2", "Hallway"),
    ("inky-c3d4", "Kitchen"),
    ("inky-e5f6", None),
    names={"inky-a1b2": "Frame 1", "inky-c3d4": "Fridge frame"},
)


@pytest.mark.parametrize(
    ("selector", "expected"),
    [("Frame 1", "inky-a1b2"), ("frame-1", "inky-a1b2"), ("1", "inky-a1b2"), ("fridge", "inky-c3d4")],
)
def test_friendly_names_resolve(selector, expected):
    assert _names(resolve_frames([selector], NAMED)) == [expected]


def test_device_id_still_works_when_a_name_is_set():
    assert _names(resolve_frames(["inky-c3d4"], NAMED)) == ["inky-c3d4"]


def test_name_colliding_with_another_id_is_ambiguous():
    """Registration can bring in a panel whose id equals an existing name."""
    devices = _devices(("inky-a1b2", None), ("frame-1", None), names={"inky-a1b2": "frame-1"})

    with pytest.raises(FrameResolutionError, match="ambiguous"):
        resolve_frames(["frame-1"], devices)


def test_errors_label_frames_by_name_with_id_and_room():
    with pytest.raises(FrameResolutionError, match=r"Frame 1 \(inky-a1b2, Hallway\)"):
        resolve_frames(["garage"], NAMED)
