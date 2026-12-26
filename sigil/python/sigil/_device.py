"""The machine's graphics device, opened once for the whole process.

Every maker that draws on the device (a world's renderer, a guest's
reader) and the session that composes a frame take this one, which is
what lets each read the others' textures. It sits apart from them all, so
a maker reaches it without reaching the session that runs sketches.
"""

from __future__ import annotations

from . import _native

__all__ = ["device", "forget", "has_device"]

_device: _native.Device | None = None


def device() -> _native.Device:
    """The machine's graphics device, opened the first time it is asked for.

    It is the same one for as long as the program runs, also once it is
    lost: every world, video, publication and texture there is was made on it
    and is of no use to another.
    """
    global _device
    if _device is None:
        _device = _native.Device()
    return _device


def has_device() -> bool:
    """Whether the machine has a graphics device this process can open."""
    try:
        device()
    except RuntimeError:
        return False
    return True


def forget(stream: int) -> None:
    """Lets go of what the device keeps for a run of frames, once nothing will draw another of it."""
    if _device is not None:
        _device.forget(stream)
