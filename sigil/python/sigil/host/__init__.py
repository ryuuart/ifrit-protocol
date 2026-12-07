"""Hosts: where a running sketch is shown and where its input comes from.

A host is anything with ``show(image, status)``, ``events()`` and
``closed``. :class:`~sigil.host.preview.Preview` shows frames in a web
browser, which every machine has; :class:`~sigil.host.file.File` writes
each frame over one image file.
"""
