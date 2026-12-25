"""Making elements: one made the short way is, in every slot, the one made the long way from the same."""

import random
from collections.abc import Mapping

import pytest

from sigil import _native, signals
from sigil.elements import (BoxSettings, Element, Kind, Shadow, Tree, box, canvas, column, grid, image,
                            linear_gradient, row, rule, span, text, var)
from sigil.elements import element as making
from sigil.elements import making as calls
from sigil.elements.kind import BOX, CANVAS, GRID, IMAGE, ROW, TEXT
from sigil.elements.kept import Kept

PICTURE = _native.Image.from_rgba8(1, 1, bytes(4))
SHARED = ("_declared", "_settings", "_own", "_inherited", "classes", "options")
EMPTY = tuple(getattr(box(), slot) for slot in SHARED) + (text("").options,)


def written(value):
    """A value as it is written, a dictionary by its names, whose order says nothing."""
    if isinstance(value, Mapping):
        return f"{type(value).__name__} {[(name, written(value[name])) for name in sorted(value, key=str)]}"
    if type(value) in (tuple, list):
        return f"{type(value).__name__} {[written(part) for part in value]}"
    return repr(value)


def slots(element):
    """What an element holds in every slot, each told from an equal one of another class, and which dicts are the shared ones."""
    # The line it was written on is no part of what it is.
    held = {name: getattr(element, name) for name in Element.__slots__ if name not in ("children", "_site")}
    held["children"] = [slots(child) for child in element.children]
    # Two makers' functions are the same one here, so what a value is written as tells ``1`` from ``True`` and ``-0.0`` from ``0.0``.
    return ({name: (value, written(value), type(value)) for name, value in held.items()}, element.__class__,
            [any(getattr(element, name) is each for each in EMPTY) for name in SHARED])


def made(make):
    """An element's slots, or how it is refused."""
    try:
        return slots(make())
    except Exception as error:
        return (type(error), str(error))


def the_long_way(kind, children, content, options, given):
    """The element filled in by the one path that asks everything, with nothing kept from another."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(making, "_read_apart", lambda kind, declared: None)
        given = dict(given)
        handed = [given.pop(name, None) for name in ("paint", "key", "classes")]
        described = making._described(object.__new__(Element), kind, children, content, options, given, handed[0], handed[1],
                                      None, handed[2])
        return described


LIVE = signals.signal("lit")
WIDE = signals.signal(3)
NUMBERS = [0, 1, 2, 7.5, 0.0, -0.0, 1.0, True, False, None, "1em", "50%"]
COLORS = ["#ff0000", "red", "currentcolor", (1, 0, 0), (1.0, 0.0, 0.0), None, var("a", "#00ff00"), 1, True, "no colour"]
EDGES = ["1px solid #ff0000", "1em dashed", "1px solid no", 1, 1.0, True, 0, 0.0, -0.0, 2.5, None,
         (1, "solid", "#ff0000"), [1, "solid", linear_gradient("#000000", "#ffffff")]]
GIVEN = {
    "key": ["a", 1, 1.0, True, None, (1, "a"), [1]],
    "classes": ["card", "card raised", "", None, ["card"], {"card"}, frozenset({"card", "raised"}), "1bad", 3,
                LIVE, [LIVE], ["card", LIVE], ["1bad", LIVE]],
    "border": EDGES, "border_top": EDGES, "border_left": EDGES, "column_rule": EDGES,
    "border_width": NUMBERS, "border_top_width": NUMBERS, "border_color": COLORS, "border_left_color": COLORS,
    "transition": ["background 1s", "opacity 0.5s ease-in 1s, color 2s", None, "none 1s 1s 1s",
                   "background 1s cubic-bezier(0.1, 0, 0.5, 1)", ("background 1s", "font_size 2s"),
                   ["background 1s", "font_size 2s"]],
    "transition_delay": ["1s", 1, True, None], "background": [*COLORS, linear_gradient("#000000", "#ffffff"), max],
    "box_shadow": [Shadow(1, 1, 2), None, (Shadow(1, 1, 2), Shadow(2, 2, 0))], "opacity": NUMBERS, "font_size": NUMBERS,
    "color": COLORS, "letter_spacing": NUMBERS, "text_indent": [*NUMBERS, "4px hanging"], "padding": NUMBERS, "width": [*NUMBERS, WIDE], "gap": NUMBERS,
    "stray": NUMBERS, "variables": [{"a": 1}, {}, None], "paint": [None, max, [max, min], 3],
    "stylesheet": [None, [rule("box", background="#ff0000")]],
    "layout": [None, BoxSettings(padding=3), BoxSettings(border_top_width=2)], "content": [None, "a"], "children": [None],
}
CHILDREN = [(), (box(),), (text("a"), box(key=1)), ("a", 1), (None, box(), False), ([box(), "a"],), ({"a"},),
            (box(background=signals.signal("#ff0000")),)]
UNASKED = dict(making._TEXT_AS_UNASKED)
SET_BY = {"max_lines": [2], "paragraph_spacing": [0, False, "1em"], "text_overflow": ["ellipsis", "clip", None],
          "text_wrap": ["nowrap", "no such"], "move": [max], "by": ["words"]}
MAKERS = {
    BOX: (box, column, CHILDREN), ROW: (row, None, CHILDREN), GRID: (grid, None, CHILDREN),
    CANVAS: (canvas, None, [(max,), (min,)]), IMAGE: (image, None, [(PICTURE,)]),
    TEXT: (text, None, [
        ("a",), ("",), ("a", "b"), (1,), (), (span("a", color="#ff0000"),), (span("b", font_size="2em"), "a"),
    ]),
}


def test_an_element_made_twice_from_the_same_is_the_one_made_the_long_way_in_every_slot():
    pick, taken, refused = random.Random(4), {"undeclared": 0, "read": 0}, 0
    with pytest.MonkeyPatch.context() as patch:
        short = making._undeclared
        for module in (making, calls):
            patch.setattr(module, "_undeclared",
                          lambda *given: taken.update(undeclared=taken["undeclared"] + 1) or short(*given))
        for number in range(12000):
            kind = pick.choice(list(MAKERS))
            maker, other, contents = MAKERS[kind]
            maker = pick.choice([maker, other or maker])
            content = pick.choice(contents)
            names = pick.sample(list(GIVEN), pick.choice([0, 1, 1, 2, 2, 3, 5]))
            if pick.random() < 0.4:
                names = [name for name in names if name in ("key", "classes")]
            given = {name: pick.choice(GIVEN[name]) for name in names}
            if kind is TEXT:
                asked = {**UNASKED, **{name: pick.choice(SET_BY[name]) for name in pick.choice([(), (), *zip(SET_BY)])}}
                parts = making._worded(making.Span(*content)) if len(content) != 1 or type(content[0]) is not str else content[0]
                whole = made(lambda: the_long_way(kind, None, parts, making._TEXT_AS_UNASKED if asked == UNASKED and not any(
                    asked[name] is False for name in asked) else making.MappingProxyType(
                    calls._text_options(**asked)), given))
                given = {**given, **asked}
            elif kind in (CANVAS, IMAGE):
                whole = made(lambda: the_long_way(kind, None, content[0], None, given))
            else:
                whole = made(lambda: the_long_way(kind, content, None, None, given))
            refused += isinstance(whole[0], type)
            for again in range(2):
                assert made(lambda: maker(*content, **given)) == whole, (kind.name, content, given, again)
    # Draws that were nearly all refused, or none of which was made the short way, would prove nothing.
    assert refused < 6000 and taken["undeclared"] > 2000 and len(making._READ_AS) > 300


def test_an_element_whose_classes_follow_a_signal_is_not_stated_again_when_it_is_described_as_before(monkeypatch):
    monkeypatch.setattr(making, "_READ_AS", Kept(16))

    def described():
        return box(box(key="a", classes=[LIVE], transition="opacity 1s", width=10, height=10, background="#ff0000"))

    first, second = described().children[0], described().children[0]
    assert first._alike(second) and slots(first) == slots(second)
    making._READ_AS.clear()
    tree = Tree(50, 50)
    tree.render(described())
    before = tree.counts
    tree.render(described())
    assert (tree.counts - before).stated == 0


def test_what_changes_beside_a_border_does_not_have_the_border_read_again(monkeypatch):
    read, reading = [], making.border.expanded
    monkeypatch.setattr(making, "_READ_AS", Kept(64))
    monkeypatch.setattr(making.border, "expanded", lambda *given: read.append(1) or reading(*given))
    boxes = [box(border="1px solid #ff0000", transition="opacity 1s", width=width / 3, opacity=width / 100, padding=4)
             for width in range(100)]
    assert len(read) == 1 and len(making._READ_AS) == 1
    assert [each.settings["width"] for each in boxes] == [width / 3 for width in range(100)]
    assert all(each.settings["border_width"] == 1 and each.own["border_color"] == "#ff0000" for each in boxes)


def test_declarations_that_say_something_of_one_another_are_read_once_for_each_way_they_are_written(monkeypatch):
    read, reading = [], making.style.declarations
    monkeypatch.setattr(making, "_READ_AS", Kept(64))
    monkeypatch.setattr(making.style, "declarations", lambda *given, **said: read.append(1) or reading(*given, **said))
    sets = [dict(border_style="solid", outline="1px solid #ff0000", border_width=width) for width in (1, 1.0, True, 2)]
    sets += [dict(border="1px solid #ff0000"), dict(border="1px solid #ff0000", border_top_width=3),
             dict(border_top_width=3, border="1px solid #ff0000"),
             # Of one value under two names, the last stands.
             dict(border=2, border_top_width=2), dict(border_top_width=2, border=2)]
    for given in sets:
        assert repr(box(**given)._declared) == repr(box(**given)._declared)
    assert len(read) == len(sets)
    assert [box(**given)._declared["border_width"].__class__ for given in sets[:3]] == [int, float, bool]
    # A zero with a point is read each time, since the one below nothing equals it.
    assert [repr(box(border_style="solid", border_width=zero)._declared["border_width"]) for zero in (0.0, -0.0, 0.0)
            ] == ["0.0", "-0.0", "0.0"]


def test_a_value_that_can_change_is_read_each_time_it_is_given():
    side = [1, "solid", "#ff0000"]
    first = box(border=side)
    side[2] = "#00ff00"
    assert first.declared["border_color"] == "#ff0000" and box(border=side).declared["border_color"] == "#00ff00"
    changes = ["background 1s"]
    first = box(transition=changes)
    changes[0] = "opacity 1s"
    assert first.declared["transition_property"] == ("background",)
    assert box(transition=changes).declared["transition_property"] == ("opacity",)


def test_kinds_that_declare_other_names_each_have_their_own_read_as_theirs():
    class Plain(Kind):
        name = "plain"
        declares = frozenset({"border_width", "border_style", "border_color"})

    class Wide(Kind):
        name = "wide"
        declares = Plain.declares | {"width"}

    class Growing(Kind):
        """One that names what it declares in a set, and may name more."""

        name = "growing"
        declares = set(Plain.declares)

    given = dict(border="1px solid #ff0000", width=3)
    growing = Growing()
    for _ in range(2):
        assert "width" in Element(Plain(), **given).settings and "width" in Element(Wide(), **given).own
        assert "width" in Element(growing, **given).settings
    Growing.declares.add("width")
    assert "width" in Element(growing, **given).own


def test_an_element_made_from_what_was_read_before_keeps_it_when_another_is_stated_over_it():
    given = dict(border="1px solid #ff0000", padding=2)
    first, second = box(**given), box(**given)
    second.replace(border_top_width=9, padding=None)
    assert slots(first) == slots(second) == slots(box(**given)) and first.declared["padding"] == 2
