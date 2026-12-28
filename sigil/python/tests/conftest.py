import importlib
import os
import pathlib
import sys
from dataclasses import dataclass

import pytest

import sigil
from sigil import Graphics, _native, text
from sigil.elements import PAINT, Kind, Tree

ROOT = pathlib.Path(__file__).resolve().parents[2]
SKETCHES = ROOT / "sketches"

# No test opens a window, at whatever terminal the tests are run and whether or not the program is built.
os.environ["SIGIL_WINDOW"] = ""


@pytest.fixture
def beside_a_sketch(monkeypatch):
    """What imports a module of the folder beside a sketch, by its full name, and lets go of the folder's modules with the test."""
    monkeypatch.syspath_prepend(SKETCHES)
    before = set(sys.modules)
    yield importlib.import_module
    for name in set(sys.modules) - before:
        if (SKETCHES / name.partition(".")[0]).is_dir():
            del sys.modules[name]


def pixels(tree):
    """A tree's picture as the reference rasteriser draws it, a unit a pixel."""
    return _native.render_cpu(tree.paint(), int(tree.width), int(tree.height), 1.0, None, True)


def boxed(placed):
    """Where the layout put a placed element on the surface, as ``(x, y, width, height)``."""
    return (*placed.origin, *placed.place[2:4])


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


class Gauge(Kind):
    """An element that shows a level."""

    name = "gauge"
    declares = PAINT | {"level"}


GAUGE = Gauge()


@dataclass
class Lamp:
    """A maker of one colour, equal to another of the same."""

    shade: str
    width: float = 10
    height: float = 10

    def _paint(self, painter):
        graphics = Graphics(self.width, self.height)
        graphics.clear(self.shade)
        return graphics._paint(painter)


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
