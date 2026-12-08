import pytest

import sigil
from sigil import loader
from sigil.session import Session

from conftest import SKETCHES

FILES = sorted(path for path in SKETCHES.glob("*.py") if not path.name.startswith("_"))


def test_every_sketch_in_the_catalogue_draws_its_still(needs_page_engine):
    assert FILES, "the catalogue is empty"
    failures = {}
    for path in FILES:
        try:
            session = Session(loader.load(path))
            frame = session.run_to(session.settings.capture_at)
            if frame.needs_device and not sigil.has_device():
                continue
            image = frame.render()
            width, height = session.settings.size
            assert (image.width, image.height) == (width * session.settings.scale, height * session.settings.scale)
            assert any(image.rgba8()), "the still is empty"
        except Exception as problem:  # every sketch is tried before any is reported
            failures[path.name] = f"{type(problem).__name__}: {problem}"
    assert failures == {}
