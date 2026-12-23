import pathlib

import pytest

import sigil
from sigil import _native, text
from sigil.elements import Tree

ROOT = pathlib.Path(__file__).resolve().parents[2]
SKETCHES = ROOT / "sketches"


def pixels(tree):
    """A tree's picture as the reference rasteriser draws it, a unit a pixel."""
    return _native.render_cpu(tree.paint(), int(tree.width), int(tree.height), 1.0, None, True)


def each_shown(descriptions, width=40, height=20, **declared):
    """The pixels of each description in turn on one tree, each held to those of a tree made afresh for it."""
    kept, shown = Tree(width, height, **declared), []
    for description in descriptions:
        kept.render(description)
        afresh = Tree(width, height, **declared)
        afresh.render(description)
        shown.append(pixels(kept))
        assert shown[-1] == pixels(afresh), description
    return shown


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
