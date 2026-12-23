import pytest

import sigil
from sigil import loader
from sigil.session import Session

from conftest import SKETCHES

FILES = sorted(path for path in SKETCHES.glob("*.py") if not path.name.startswith("_"))


def missing(problem: RuntimeError) -> str | None:
    """What this machine lacks that a sketch was refused for, or ``None`` where the fault is not the machine's."""
    if "page engine" in str(problem) and not sigil.has_page_engine():
        return "the page engine is not built"
    if "graphics adapter" in str(problem) and not sigil.has_device():
        return "this machine has no graphics device"
    return None


def test_the_catalogue_has_sketches():
    assert FILES, "the catalogue is empty"


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_a_sketch_draws_its_still(path):
    try:
        session = Session(loader.load(path))
        image = session.run_to(session.settings.capture_at).render()
    except RuntimeError as problem:
        reason = missing(problem)
        if reason is None:
            raise
        # Named here, since a summary of skips puts those of one reason together.
        pytest.skip(f"{path.name}: {reason}")
    width, height = session.settings.size
    assert (image.width, image.height) == (width * session.settings.scale, height * session.settings.scale)
    assert any(image.rgba8()), "the still is empty"
