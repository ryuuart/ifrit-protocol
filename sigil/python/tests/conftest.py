import pathlib

import pytest

import sigil
from sigil import text

ROOT = pathlib.Path(__file__).resolve().parents[2]
SKETCHES = ROOT / "sketches"


@pytest.fixture
def instrument():
    """The family whose letters advance 0.6 em and whose space advances 0.3 em."""
    family = "Sigil Instrument Sans"
    if not text.installed(family):
        pytest.fail(f"the font '{family}' is not installed: run `python assets/fonts/install.py`")
    return family


@pytest.fixture
def needs_device():
    if not sigil.has_device():
        pytest.skip("this machine has no graphics device")


@pytest.fixture
def needs_page_engine():
    if not sigil.has_page_engine():
        pytest.skip("the page engine is not built")
