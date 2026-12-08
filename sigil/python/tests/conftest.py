import pathlib

import pytest

import sigil
from sigil import text

ROOT = pathlib.Path(__file__).resolve().parents[2]
FONTS = ROOT / "assets" / "fonts"
SKETCHES = ROOT / "sketches"


@pytest.fixture
def fonts():
    """A collection holding one face whose letters advance 0.6 em and whose space advances 0.3 em."""
    collection = text.Fonts(system=False)
    families = text.register_font(FONTS / "Sans.ttf", collection)
    collection.set_default(families[0])
    return collection


@pytest.fixture
def needs_device():
    if not sigil.has_device():
        pytest.skip("this machine has no graphics device")


@pytest.fixture
def needs_page_engine():
    if not sigil.has_page_engine():
        pytest.skip("the page engine is not built")
