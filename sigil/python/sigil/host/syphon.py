"""A host that offers a running sketch to other programs on this Mac as a texture, through Syphon."""

from __future__ import annotations

from sigil import _native
from sigil.session import Drawn, device

__all__ = ["Syphon"]


class Syphon:
    """Publishes each frame through Syphon under ``name``.

    Any program on the machine that reads Syphon reads the frame as a
    texture on the graphics device: no pixel of it is read back on the
    way. A frame drawn without the device has no texture to offer, so a
    sketch shown here is drawn with the ``live`` or ``device`` target.

    Raises ``RuntimeError`` where there is no Syphon: on a system that is
    not macOS, or a Mac without the framework.
    """

    def __init__(self, name: str):
        self.closed = False
        self._server = _native.Syphon(device(), name)
        #: The name the publication is offered under.
        self.name = name
        #: What tells this publication from every other, for a reader in
        #: another program to find it by.
        self.identity: str = self._server.identity

    def show(self, drawn: Drawn | None, status: dict) -> None:
        if drawn is None:
            return
        if drawn.texture is None:
            raise RuntimeError("Syphon offers a texture on the graphics device, and this frame was drawn "
                               "without one: draw it with the target 'device' or 'live'")
        self._server.publish(drawn.texture)

    def events(self) -> list[dict]:
        # A program started after this one finds the publication by asking,
        # and what it asks arrives when the main thread's run loop turns.
        _native.Syphon.turn()
        return []

    def close(self) -> None:
        self.closed = True
        self._server = None
