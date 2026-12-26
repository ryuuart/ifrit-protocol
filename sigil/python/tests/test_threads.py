"""What the extension's objects do when they are let go on another thread than the one that made them."""

import gc
import sys
import threading
import time

import pytest

from sigil import _native, guest
from sigil.elements import box, row, text
from sigil.elements.tree import Tree
from sigil.session import device

#: Every object of the extension that is used on one thread, or holds what is.
MAKERS = {
    "boxes": lambda: _native.Boxes(),
    "fonts": lambda: _native.Fonts(),
    "page": lambda: _native.Page(20, 10),
    "device": lambda: _native.Device(),
    "texture": lambda: device().render(_native.Node.solid("red"), {}, 4, 4),
    "world": lambda: _native.World(device(), 8, 8),
    "publication": lambda: _native.Syphon(device(), "sigil thread test"),
    "reader": lambda: _native.SyphonReader(device(), "sigil thread test", ""),
}


@pytest.fixture
def raised(monkeypatch):
    """What was raised where nothing could catch it, as an object let go of raises."""
    gc.collect()
    raised = []
    monkeypatch.setattr(sys, "unraisablehook", lambda problem: raised.append(str(problem.exc_value)))
    return raised


def elsewhere(work):
    thread = threading.Thread(target=work)
    thread.start()
    thread.join()


@pytest.mark.parametrize("name", MAKERS)
def test_what_another_thread_lets_go_of_is_let_go_with_nothing_said(name, raised):
    try:
        held = [MAKERS[name]()]
    except RuntimeError as problem:
        pytest.skip(str(problem))
    elsewhere(held.clear)

    # Its own thread is still running, and ends with the object handed back to it.
    made, let_go = threading.Event(), threading.Event()

    def makes():
        held.append(MAKERS[name]())
        made.set()
        let_go.wait()

    thread = threading.Thread(target=makes)
    thread.start()
    made.wait()
    held.clear()
    let_go.set()
    thread.join()

    # Its own thread has ended.
    elsewhere(lambda: held.append(MAKERS[name]()))
    held.clear()
    assert raised == []


def test_what_another_thread_let_go_of_is_freed_when_its_own_draws_or_makes_the_next(needs_device):
    def published():
        _native.Syphon.turn()
        return any(publication.name == "sigil thread end" for publication in guest.publications())

    def until(shown):
        started = time.monotonic()
        while published() != shown:
            assert time.monotonic() - started < 5.0, f"the publication {'never came' if shown else 'was never ended'}"
            time.sleep(0.02)

    for frees in (lambda: _native.Boxes(), lambda: device().render(_native.Node.solid("red"), {}, 4, 4)):
        try:
            held = [_native.Syphon(device(), "sigil thread end")]
        except RuntimeError as problem:
            pytest.skip(str(problem))
        until(True)
        elsewhere(held.clear)
        frees()
        until(False)


def test_a_tree_that_a_collection_on_another_thread_lets_go_of_says_nothing(raised):
    tree = Tree(120, 60, padding=8)
    tree.render(row(text("held"), box(width=20, height=20, background="#58a6ff")))
    tree.paint()
    # A tree holds itself in cycles, so the collector lets it go on
    # whichever thread it runs on.
    held = [tree]
    del tree
    elsewhere(lambda: (held.clear(), gc.collect()))
    assert raised == []


def test_a_texture_is_read_on_any_thread(needs_device):
    texture, seen = device().render(_native.Node.solid("#ff0000"), {}, 4, 4), []
    elsewhere(lambda: seen.append(texture.image().pixel(1, 1)))
    assert seen == [(255, 0, 0, 255)]


#: What each object of one thread is called where another uses it, and uses of it.
USES = {
    "boxes": ("a tree of elements", (len, lambda boxes: boxes.create())),
    "fonts": ("the fonts", (lambda fonts: fonts.families(),)),
    "page": ("a Page", (lambda page: page.size, lambda page: page.update(0.0), lambda page: page.paint())),
    "world": ("a World", (lambda world: world.counts(), lambda world: device().render(_native.Node.source("w"), {"w": world}, 8, 8))),
    "publication": ("a Syphon publication", (lambda publication: publication.has_clients,)),
    "reader": ("a reader of Syphon", (lambda reader: reader.read(), repr)),
}


@pytest.mark.parametrize("name", USES)
def test_what_is_of_one_thread_is_refused_to_another_by_name_and_goes_on_working_on_its_own(name):
    called, uses = USES[name]
    try:
        made = MAKERS[name]()
    except RuntimeError as problem:
        pytest.skip(str(problem))
    said = []

    def used():
        for use in uses:
            try:
                use(made)
            except Exception as problem:
                said.append((type(problem), str(problem)))

    elsewhere(used)
    refusal = f"{called} is used on another thread than the one that made it, which is the only one it works on"
    assert said == [(RuntimeError, refusal)] * len(uses)
    uses[0](made)


def test_a_tree_drawn_on_another_thread_is_refused_and_is_drawn_on_its_own_after():
    tree, said = Tree(60, 40), []
    tree.render(text("abc"))

    def draws():
        try:
            tree.render(text("abd"))
            tree.paint()
        except Exception as problem:
            said.append(str(problem))

    elsewhere(draws)
    assert len(said) == 1 and said[0].startswith("a tree of elements is used on another thread")
    tree.render(text("abe"))
    assert tree.paint()
