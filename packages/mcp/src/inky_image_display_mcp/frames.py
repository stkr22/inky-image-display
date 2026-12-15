"""Resolve the names people use for frames to registered devices.

A frame is known by its optional friendly ``name`` (set in the UI), its
``device_id`` (e.g. ``frame-3``, from the controller config) and optionally
its ``room``. People and agents say "frame 3", "Frame3", "3", "the hallway
frame" or "the kitchen", so matching is deliberately forgiving — but
never guesses: a selector that could mean more than one frame is an error
listing the candidates, because pushing to the wrong panel is worse than
asking again.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from inky_image_display_shared.schemas.responses import DeviceResponse

ALL_FRAMES = frozenset({"all", "*", "every frame", "all frames"})

# Letters and digits are separate tokens so "frame3" and "frame 3" both carry
# the token "3" — and "3" never matches "frame-13".
_TOKEN = re.compile(r"[a-z]+|\d+")


class FrameResolutionError(ValueError):
    """A selector matched no frame, or more than one where only one was meant."""


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.casefold())


def _compact(text: str) -> str:
    return "".join(_tokens(text))


def frame_label(device: DeviceResponse) -> str:
    """How a frame is presented to the agent: name, then id and room when they add anything."""
    extras = [x for x in (device.device_id if device.name else None, device.room) if x]
    head = device.name or device.device_id
    return f"{head} ({', '.join(extras)})" if extras else head


def _identifiers(device: DeviceResponse) -> list[str]:
    """Names that point at exactly this frame: its friendly name and its id."""
    return [i for i in (device.name, device.device_id) if i]


def _ambiguous(selector: str, candidates: list[DeviceResponse]) -> FrameResolutionError:
    names = ", ".join(frame_label(d) for d in candidates)
    return FrameResolutionError(f"'{selector}' is ambiguous; it could be: {names}. Use the exact frame name.")


def _resolve_one(selector: str, devices: list[DeviceResponse]) -> list[DeviceResponse]:
    wanted = selector.strip().casefold()
    if not wanted:
        msg = "Empty frame name"
        raise FrameResolutionError(msg)

    # Tier 1: exact friendly name, id or UUID. The API keeps names unique
    # against other names and ids, so more than one hit only happens when a
    # newly registered panel's id collides with an existing name.
    exact = [d for d in devices if wanted in {*(i.casefold() for i in _identifiers(d)), str(d.id)}]
    if len(exact) > 1:
        raise _ambiguous(selector, exact)
    if exact:
        return exact

    # Tier 2: exact room. A room naming several frames means all of them —
    # "pin the living room" is a legitimate group operation.
    in_room = [d for d in devices if d.room and d.room.casefold() == wanted]
    if in_room:
        return in_room

    # Tier 3: same name ignoring case/punctuation/spacing ("Frame 3" == "frame-3").
    compact = _compact(wanted)
    by_compact = [d for d in devices if any(_compact(i) == compact for i in _identifiers(d))]
    if len(by_compact) == 1:
        return by_compact
    by_compact_room = [d for d in devices if d.room and _compact(d.room) == compact]
    if by_compact_room and not by_compact:
        return by_compact_room

    # Tier 4: every token of the selector appears in the name, id or room
    # ("3" -> "frame-3", "kitchen" -> room "Kitchen left"). Only accepted when
    # unique; several hits are reported instead of picked from.
    wanted_tokens = set(_tokens(wanted))
    partial = [
        d
        for d in devices
        if wanted_tokens and any(wanted_tokens <= set(_tokens(text)) for text in [*_identifiers(d), d.room or ""])
    ]
    if len(partial) == 1:
        return partial
    if by_compact or partial:
        raise _ambiguous(selector, by_compact or partial)

    known = ", ".join(frame_label(d) for d in devices) or "none registered"
    msg = f"No frame matches '{selector}'. Known frames: {known}."
    raise FrameResolutionError(msg)


def resolve_frames(selectors: Iterable[str], devices: list[DeviceResponse]) -> list[DeviceResponse]:
    """Map selectors to devices, de-duplicated and in the order asked for.

    Every selector is resolved before the caller acts on any of them, so a
    typo in the third name doesn't leave the first two frames changed.
    """
    selected: dict[str, DeviceResponse] = {}
    selectors = list(selectors)
    if not selectors:
        msg = "No frames given. Pass frame names, or 'all'."
        raise FrameResolutionError(msg)
    for selector in selectors:
        matches = devices if selector.strip().casefold() in ALL_FRAMES else _resolve_one(selector, devices)
        for device in matches:
            selected.setdefault(device.device_id, device)
    return list(selected.values())
