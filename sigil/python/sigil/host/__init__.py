"""Hosts: where a running sketch is shown and where its input comes from.

A host is anything with ``show(drawn, status)``, ``events()`` and
``closed``. What it is shown is the frame as it was drawn, a
:class:`~sigil.session.Drawn`: on the graphics device that is a texture
there, and a host asks it for pixels only if pixels are what it shows.
:class:`~sigil.host.preview.Preview` shows frames in a web browser,
which every machine has, and reads a frame back only while something is
asking for its pixels; :class:`~sigil.host.file.File` writes each frame
over one image file; :class:`~sigil.host.syphon.Syphon` offers each
frame to the other programs on a Mac as the texture it is.
"""

__all__ = ["file", "preview", "syphon"]
