import copy
import math
import re
from collections import ChainMap, UserDict
from dataclasses import dataclass
from fractions import Fraction
from functools import partial
from typing import NamedTuple

import numpy
import pytest

from sigil import Gradient, Graphics, Path, _native, io
from sigil.elements import (PAINT, BoxLayout, Counts, Tree, Element, Kind, LAYOUT, Layout, Place, Placed, Rule, Shadow,
                            Stylesheet, Stroke, box, canvas, conic_gradient, grid, image, linear_gradient, paint,
                            radial_gradient, row, rule, span, text, var)
from sigil.elements.fill import LinearGradient
from sigil.filters import drop_shadow, glow
from sigil.elements.span import STATES as SPAN_STATES
from sigil.elements import ink, outline, selector, style
from sigil import text as typesetting
from sigil.elements.kind import IMAGE
from sigil.elements.layout import length
from sigil.geometry import Transform
from sigil.masks import mask
from sigil.signals import computed, signal

from conftest import GAUGE, Lamp, boxed, each_shown, pixels


def test_a_declaration_is_read_as_the_css_the_layout_takes():
    table = {
        ("width", 30): "30px",
        ("padding", (8, 16)): "8px 16px",
        ("flex_grow", 1): "1",
        ("aspect_ratio", 1.5): "1.5",
        ("width", "50%"): "50%",
        ("grid_template_columns", "1fr 2fr"): "1fr 2fr",
        ("gap", 2.5): "2.5px",
    }
    assert {given: length(*given) for given in table} == table
    assert {"width", "padding_top", "grid_template_columns", "flex_grow"} <= LAYOUT

    # A number is given to the layout untried, so every property that takes a length takes one written in px,
    # and every one that takes a bare number takes one written bare.
    from sigil.elements import layout as layouts
    boxes = _native.Boxes()
    handle = boxes.create()
    assert layouts._LENGTHS | layouts._NUMBERS | layouts._UNSIGNED | layouts._SURFACE <= LAYOUT
    for name in layouts._LENGTHS:
        boxes.set(handle, name.replace("_", "-"), length(name, 2.5))
    for name in layouts._NUMBERS:
        boxes.set(handle, name.replace("_", "-"), length(name, 2.5))


def test_a_misspelt_keyword_is_refused_where_it_is_written_with_the_nearest_name_and_no_list_of_them_all():
    for make, said in ((lambda: box(widht=3), "'widht' is not something a box declares: did you mean 'width'?"),
                       (lambda: row(alignitems="end"), "'alignitems' is not something a row declares: did you mean 'align_items'?"),
                       (lambda: text("a", max_line=2), "'max_line' is not something a text declares: did you mean 'max_lines'?"),
                       (lambda: box(clases="a"), "'clases' is not something a box declares: did you mean 'classes'?"),
                       (lambda: box(widht=3, colour="red"), "'colour' and 'widht' are not something a box declares: "
                                                            "did you mean 'color' for 'colour' and 'width' for 'widht'?"),
                       (lambda: box(zzz=3), "'zzz' is not something a box declares: each declaration has the name CSS has "
                                            "for it, in snake_case, as border_radius has")):
        with pytest.raises(TypeError) as refused:
            make()
        assert str(refused.value) == said and len(said) < 300
        assert refused.traceback[1].lineno + 1 == make.__code__.co_firstlineno

    # Another layout there is may take it, which nobody knows before the element is mounted under one.
    class Lifting(Layout):
        @dataclass(frozen=True)
        class Settings:
            lift: float = 0.0

    lifted = box(lift=3)
    with pytest.raises(TypeError, match="'lift' is not something a box declares: each declaration"):
        Tree(100, 50).render(lifted)


def test_a_setting_written_at_the_top_of_a_file_over_the_layout_that_takes_it_is_taken():
    sketch = {}
    exec("from sigil.elements import Layout, Place, Tree, box\n"
         "from dataclasses import dataclass\n"
         "raised, misspelt = box(elevation=3), box(widht=3)\n"
         "class Raising(Layout):\n"
         "    @dataclass(frozen=True)\n"
         "    class Settings:\n"
         "        elevation: float = 0\n"
         "    def arrange(self, root, width, height):\n"
         "        for placed in (root, *root.children):\n"
         "            placed.place = Place(0, 0, width, height, z_index=placed.settings.elevation)\n", sketch)
    tree = Tree(100, 50, layout=sketch["Raising"]())
    tree.render(sketch["raised"])
    tree.lay_out()
    assert tree.root.children[0].place.z_index == 3
    with pytest.raises(TypeError, match="'widht' is not something a box declares: did you mean 'width'"):
        Tree(100, 50).render(sketch["misspelt"])


def test_what_an_element_cannot_declare_is_refused_by_the_layout_it_is_mounted_under():
    tree = Tree(100, 50)
    with pytest.raises(TypeError, match="^'colour' is not something a box declares: did you mean 'color'\\?$"):
        box(colour="red")
    with pytest.raises(ValueError, match="on a row under BoxLayout: 'sideways' is not a value of 'flex-direction'"):
        tree.render(row(flex_direction="sideways"))
    with pytest.raises(TypeError, match="'width' takes a number or CSS text"):
        tree.render(box(width=True))
    with pytest.raises(TypeError, match="'margins' is not something a box declares: did you mean 'margin'"):
        Tree(100, 50, margins=4)
    with pytest.raises(TypeError, match="a child is an element, text or a list of them"):
        box(object())

    # A refused description leaves nothing mounted, and the next starts afresh.
    tree.render(box(key="kept"))
    kept = tree.find("kept")
    kept.offset = (5, 5)
    with pytest.raises(ValueError, match="'sideways'"):
        tree.render([box(key="kept"), box(row(flex_direction="sideways"))])
    assert (len(tree), tree.root, tree.find("kept"), len(tree.layout._boxes)) == (0, None, None, 1)
    before = tree.counts
    tree.render(box(key="kept"))
    assert tree.find("kept") is not kept and tree.find("kept").offset == (0, 0)
    assert tree.bounds("kept") == (0, 0, 100, 0) and tree.counts - before == Counts(stated=2, arranged=1)

    # A refused restatement leaves the element as it was.
    tree.render(box(key="a", width=10, height=10))
    with pytest.raises(TypeError, match="'depth' is not something a box declares"):
        tree.find("a").set(depth=3)
    assert tree.bounds("a") == (0, 0, 10, 10)


def test_a_layout_says_what_settings_it_takes_and_takes_them_typed():
    assert BoxLayout.settings().keys() == LAYOUT
    assert BoxLayout.Settings(width=30).width == 30
    with pytest.raises(TypeError, match="unexpected keyword argument 'colour'"):
        BoxLayout.Settings(colour="red")
    with pytest.raises(TypeError, match="'layout' takes a layout's settings"):
        box(layout={"width": 30})

    tree = Tree(100, 50)
    tree.render([box(key="typed", layout=BoxLayout.Settings(width=30, height=10)),
                 box(key="both", layout=BoxLayout.Settings(width=30, height=10), width=40)])
    assert tree.bounds("typed") == (0, 0, 30, 10)
    assert tree.bounds("both") == (0, 10, 40, 10)
    assert (tree.find("typed").settings.width, tree.find("typed").settings.display) == ("30px", "flex")


def test_elements_are_values_and_children_are_flattened():
    def channel(name):
        return row(text(name), key=name, gap=4)

    described = box("heading", [channel("a"), None], [channel(name) for name in ["b"]], padding=8)
    assert [child.kind.name for child in described.children] == ["text", "row", "row"]
    assert described.children[0].content == "heading"
    assert described == box("heading", channel("a"), channel("b"), padding=8)
    assert described != box("heading", channel("a"), channel("b"), padding=9)


def test_a_child_is_an_element_text_or_a_list_of_them_and_none_true_and_false_are_nothing():
    described = box(None, True, False, 0, "", [None, "a", True], (part for part in ["b"]))
    # 0 and '' are text, as every number and string is.
    assert [child.content for child in described.children] == ["0", "", "a", "b"]
    assert text("a", True, None, False, [1, "b"]).content == "a1b"
    assert span("a", True, False).parts == ("a",)
    # Children given as one value are that one child, whatever it is.
    assert [child.content for child in Element(box().kind, "ab").children] == ["ab"]
    for given in ({"a": 1}, {"a"}, frozenset("a"), b"ab", bytearray(b"ab")):
        for make in (box, text, span):
            with pytest.raises(TypeError, match=r"not .*: (bytes are not text|a dict or a set holds no)"):
                make(given)


def test_an_element_refuses_to_change_once_it_is_made_however_it_was_made():
    card = box(text("a"), key="card", width=20, background="#ff0000")
    tree = Tree(40, 40, stylesheet=[rule("box", padding=1)])
    tree.render(card)
    made = {"described": card, "replaced": card.replace(background="#0000ff"), "text": text("a", text_wrap="pretty"),
            "stated by the rules": tree.find("card")._styled}
    for how, element in made.items():
        for name in ("children", "key", "own", "inherited", "settings", "options", "content", "kind", "_unresolved"):
            with pytest.raises(AttributeError, match=f"an element is a value and does not change, so '{name}' is "
                                                     f"not set on it"):
                setattr(element, name, getattr(element, name))
            with pytest.raises(AttributeError, match=f"so '{name}' is not taken from it"):
                delattr(element, name)
    with pytest.raises(TypeError):
        made["text"].options["text_wrap"] = "wrap"
    # So the very element given again says nothing new, and what is mounted is what it describes.
    tree.render(card)
    assert [child.shows for child in tree.find("card").children] == ["a"]


def test_two_elements_are_equal_only_where_they_paint_alike_under_any_sheet():
    stylesheet = [rule("*", background="#ff0000", width=20, height=10)]

    def picture(element):
        tree = Tree(40, 20, stylesheet=stylesheet)
        tree.render(element)
        return tree.paint()

    alike = [(box(width=20), box(layout=BoxLayout.Settings(width=20))), (box(font_size=12), box(font_size="9pt")),
             (box(box(background="#0000ff")), box(box(background="#0000ff"))),
             # A name given None says nothing, so a rule's stands under it.
             (box(background=None), box()), (box(width=None), box()), (box(box(background=None)), box(box()))]
    unlike = [(box(background="transparent"), box()), (box(width=10), box()), (box(box(height=0)), box(box()))]
    assert [one == other and picture(one) == picture(other) for one, other in alike] == [True] * len(alike)
    assert [one != other and picture(one) != picture(other) for one, other in unlike] == [True] * len(unlike)


def test_a_key_a_dict_cannot_hold_is_refused_where_it_is_written():
    for key in ([1], {"a": 1}, (1, [2])):
        with pytest.raises(TypeError, match=re.escape(f"'key' takes a value a dict can hold as a key, such as a "
                                                      f"number or text, not {key!r}")):
            box(key=key)


def test_a_description_is_laid_out_as_boxes():
    tree = Tree(200, 100)
    tree.render(row(box(key="a", width=30, height=20), box(key="b", flex_grow=1, height=20),
                        gap=10, padding=5, key="row"))
    assert tree.bounds("row") == (0, 0, 200, 30)
    assert tree.bounds("a") == (5, 5, 30, 20)
    assert tree.bounds("b") == (45, 5, 150, 20)
    assert tree.find("a").content == (5, 5, 30, 20)
    assert tree.bounds("missing") is None

    tree.render(grid((box(key=name, height=10) for name in "abc"), grid_template_columns="1fr 1fr", gap=20))
    assert [tree.bounds(name) for name in "abc"] == [(0, 0, 90, 10), (110, 0, 90, 10), (0, 30, 90, 10)]


def test_a_filter_read_from_text_refuses_to_be_written_into_as_every_element_with_the_text_shares_it():
    first = box(filter="blur(4px)").own["filter"][0]
    with pytest.raises(TypeError):
        first.named["std_deviation"] = 99
    assert box(filter="blur(4px)").own["filter"][0].named == {"std_deviation": 4.0}


def test_a_place_is_a_tuple_with_names():
    place = Place(1, 2, 30, 40, z_index=1)
    assert place == (1, 2, 30, 40, (0, 0, 0, 0), (0, 0, 0, 0), 1)
    assert (place.x, place.y, place.width, place.height, place.z_index) == (1, 2, 30, 40, 1)
    assert place._replace(z_index=0) == Place(1, 2, 30, 40) and Place() == (0, 0, 0, 0, (0, 0, 0, 0), (0, 0, 0, 0), 0)


def test_a_chain_of_elements_as_deep_as_a_sketch_nests_them_is_rendered_laid_out_and_painted():
    def chain(fill):
        element = box(key="leaf", width=4, height=4, background=fill)
        for depth in range(250):
            element = box(element, padding=0)
        return element

    tree = Tree(20, 20)
    tree.render(chain("#ff0000"))
    tree.paint()
    tree.render(chain("#00ff00"))
    tree.find("leaf").set(background="#0000ff")
    tree.paint()
    afresh = Tree(20, 20)
    afresh.render(chain("#0000ff"))
    assert pixels(tree) == pixels(afresh)


def test_each_element_paints_at_its_rectangle():
    tree = Tree(100, 60, background="#000000")
    tree.render(row(
        box(key="a", width=20, height=20, background="#ff0000"),
        box(key="b", width=20, height=20, background="#00ff00", border_width=2, border_color="#0000ff"),
        canvas(lambda graphics: graphics.clear("#ffffff"), key="c", width=20, height=20, padding=5),
        gap=10, padding=10,
    ))

    expected = Graphics(100, 60)
    expected.no_stroke()
    expected.fill("#000000")
    expected.rect(0, 0, 100, 60)
    with expected.state():
        expected.translate(10, 10)
        expected.fill("#ff0000")
        expected.rect(0, 0, 20, 20)
    with expected.state():
        expected.translate(40, 10)
        expected.fill("#00ff00")
        expected.rect(0, 0, 20, 20)
        expected.no_fill()
        expected.stroke("#0000ff")
        expected.stroke_width(2)
        expected.rect(1, 1, 18, 18)
    inner = Graphics(10, 10)
    inner.clear("#ffffff")
    expected.draw(inner.finish(), 75, 15)
    assert tree.paint().transcript() == expected.finish().transcript()


def test_the_place_and_the_origin_of_an_element_hold_what_was_stated_of_it_and_no_transform():
    tree = Tree(100, 60)
    tree.render(box(box(key="a", width=20, height=10), key="round", padding=5, margin_left=7, rotate=0.5))
    a = tree.find("a")
    assert (a.origin, a.place[:4]) == ((12, 5), (5, 5, 20, 10))
    a.set(width=30, translate_x=50)
    tree.find("round").set(padding=8)
    assert (a.place[:4], a.origin) == ((8, 8, 30, 10), (15, 8))


def test_a_sketch_moves_and_repaints_an_element_between_layout_and_paint():
    seen = []

    def marked(graphics, placed):
        seen.append(boxed(placed))
        placed.paint_own(graphics)
        graphics.no_stroke()
        graphics.fill("#ffffff")
        graphics.rect(0, 0, 4, 4)

    tree = Tree(100, 40)
    described = row(box(key="a", width=20, height=20, background="#ff0000"),
               box(key="b", width=20, height=20, background="#00ff00", paint=marked))
    tree.render(described)
    still = tree.paint()

    tree.find("b").offset = (0, 10)
    moved = tree.paint()
    assert moved != still and seen == [(20, 0, 20, 20)] * 2
    # Layout did not move: the offset is paint's alone, and it is seen and hit where it is painted.
    assert boxed(tree.find("b")) == (20, 0, 20, 20) and tree.bounds("b") == (20, 10, 20, 20)
    assert tree.hit_test(25, 25) is tree.find("b") and tree.hit_test(25, 5) is None
    assert tree.hit_test(5, 5) is tree.find("a") and tree.hit_test(90, 5) is None

    # Describing again puts the element back where layout has it.
    tree.render(described)
    assert tree.find("b").offset == (0, 0) and tree.paint() == still


def test_an_element_is_painted_and_hit_where_its_transform_puts_it():
    tree = Tree(100, 60)
    described = row(box(key="a", width=20, height=10, background="#ff0000", rotate="90deg"),
                    box(key="b", width=20, height=10, background="#00ff00", translate_x="50%", translate_y=30),
                    box(key="c", width=20, height=10, background="#0000ff", scale_x=2, transform_origin="left top"),
                    align_items="start")
    tree.render(described)
    # Layout never hears of a transform: the boxes stand as if none were stated.
    assert [boxed(tree.find(key)) for key in "abc"] == [(0, 0, 20, 10), (20, 0, 20, 10), (40, 0, 20, 10)]
    # The tree says where each is seen.
    assert [tree.bounds(key) for key in "abc"] == [
        pytest.approx((5, -5, 10, 20)), (30, 30, 20, 10), (40, 0, 40, 10)]

    expected = Graphics(100, 60)
    expected.no_stroke()
    for left, fill, moved in ((0, "#ff0000", Transform.rotate(math.pi / 2, origin=(10, 5))),
                              (20, "#00ff00", Transform.translate(10, 30)),
                              (40, "#0000ff", Transform.scale(2, 1))):
        with expected.state():
            expected.translate(left, 0)
            expected.apply(moved)
            expected.fill(fill)
            expected.rect(0, 0, 20, 10)
    assert tree.paint().transcript() == expected.finish().transcript()
    assert tree.find("b").transform == Transform.translate(10, 30)
    assert tree.find("b").transform.apply(0, 0) == (10, 30)

    # A quarter turn about its centre stands the first box on end, and it is hit there.
    assert tree.hit_test(10, 14) is tree.find("a") and tree.hit_test(1, 5) is None
    assert tree.hit_test(35, 35) is tree.find("b") and tree.hit_test(25, 5) is None
    assert tree.hit_test(75, 5) is tree.find("c")

    # The lanes combine in one order however they are written: sheared, scaled, turned, then slid.
    lanes = dict(translate_x=7, rotate=0.5, scale=2, scale_y=0.5, skew_x=0.25, skew_y="10deg", transform_origin=(0, 0))
    tree.render(box(key="all", width=20, height=10, **dict(reversed(lanes.items()))))
    assert tree.find("all").transform == (
        Transform.translate(7, 0) @ Transform.rotate(0.5) @ Transform.scale(2, 1) @ Transform.skew(0.25)
        @ Transform.skew(0, math.radians(10)))

    refused = {
        ("rotate", "20 degrees"): "'20 degrees' is not an angle for 'rotate'",
        ("skew_x", True): "'skew_x' takes a number of radians or CSS angle text",
        ("translate_x", "wide"): "'wide' is not a length for 'translate_x'",
        ("scale", "2"): "'scale' takes a number",
        ("transform_origin", 5): "'transform_origin' takes two parts, across then down",
    }
    for (name, value), sentence in refused.items():
        with pytest.raises((TypeError, ValueError), match=sentence):
            box(**{name: value})


def test_a_point_of_a_box_is_written_as_css_writes_one():
    written = {
        "left bottom": (0, 1), "bottom left": (0, 1), "right top": (1, 0), "top right": (1, 0), ("bottom", "left"): (0, 1),
        "center top": (0.5, 0), "top center": (0.5, 0), "center left": (0, 0.5), "left center": (0, 0.5),
        "top": (0.5, 0), "bottom": (0.5, 1), "left": (0, 0.5), "right": (1, 0.5), "center": (0.5, 0.5), "25%": (0.25, 0.5),
        "25% bottom": (0.25, 1), "right 75%": (1, 0.75), "center center": (0.5, 0.5),
    }
    for value, (across, down) in written.items():
        assert box(transform_origin=value).own["transform_origin"] == ((across, True), (down, True)), value
    for value in ("top 25%", "25% left", "left right", "top bottom", "left left"):
        with pytest.raises(ValueError, match="'transform_origin' takes a place across and then one down"):
            box(transform_origin=value)
    with pytest.raises(TypeError, match="'transform_origin' takes two parts"):
        box(transform_origin="left top center")


def test_a_box_casts_its_shadows_round_itself_and_into_itself():
    tree = Tree(60, 40, background="#000000", padding=10)
    # A see-through box, a green shadow to its right over a wider white one, and a blue one four units into it.
    tree.render(box(key="a", width=20, height=20, background="#ff000080", box_shadow=[
        Shadow(10, 0, color="#00ff00"), Shadow(16, 0, color="#ffffff"), Shadow(spread=4, color="#0000ff", inset=True)]))
    image = pixels(tree)
    ground, see_through, blue, green, white = (0, 0, 0, 255), (128, 0, 0, 255), (0, 0, 255, 255), (0, 255, 0, 255), (255, 255, 255, 255)
    assert [image.pixel(x, 20) for x in (5, 10, 13, 14, 25, 26, 29, 30, 39, 40, 45, 46)] == [
        ground, blue, blue, see_through, see_through, blue, blue, green, green, white, white, ground]
    # Shadows are paint: the box stands where it stood.
    assert tree.bounds("a") == (10, 10, 20, 20)

    # A shadow is grown by its spread and softened by its blur: half strength where a
    # sharp one would end, two units out from the box, and fading either side of there.
    tree.render(box(width=20, height=20, box_shadow=Shadow(blur=8, spread=2, color="#ffffff")))
    image = pixels(tree)
    red = [image.pixel(x, 20)[0] for x in (30, 31, 32, 36, 45)]
    assert red[0] > red[1] > 128 > red[2] > red[3] > 0 and red[4] == 0

    with pytest.raises(TypeError, match="'box_shadow' takes a Shadow or a list of them"):
        box(box_shadow=(0, 4, 8, "#000000"))
    with pytest.raises(ValueError, match="a shadow's blur is zero or more"):
        Shadow(blur=-1)


def test_corners_are_rounded_together_or_one_by_one():
    tree = Tree(40, 40)
    read = {
        8: 8.0, (8,): 8.0, (8, 8, 8, 8): 8.0,
        (8, 2): (8.0, 2.0, 8.0, 2.0),
        (8, 2, 4): (8.0, 2.0, 4.0, 2.0),
        (20, 0, 0, 0): (20.0, 0.0, 0.0, 0.0),
    }
    assert {given: box(border_radius=given).own["border_radius"] for given in read} == read

    tree.render(box(width=40, height=40, background="#ffffff", border_radius=(20, 0, 0, 0)))
    image = pixels(tree)
    # The top left corner is cut away and the other three are square.
    assert [image.pixel(x, y)[3] for x, y in ((1, 1), (38, 1), (38, 38), (1, 38), (20, 20))] == [0, 255, 255, 255, 255]

    # Radii too large for the box are scaled down together.
    tree.render(box(key="pill", width=40, height=20, background="#ffffff", border_radius=(100, 100, 0, 0)))
    assert pixels(tree).pixel(20, 1)[3] == 255 and pixels(tree).pixel(1, 1)[3] == 0

    # A border wider on one side follows the corners on both its edges: the
    # inner edge is rounded by what the widths beside a corner leave of its radius.
    tree.render(box(width=40, height=40, background="#0000ff", border_radius=12, border_width=(4, 12, 4, 4),
                    border_color="#ff0000"))
    image = pixels(tree)
    red, blue = (255, 0, 0, 255), (0, 0, 255, 255)
    assert image.pixel(1, 1)[3] == 0
    assert [image.pixel(x, y) for x, y in ((2, 20), (5, 5), (8, 8), (26, 20), (27, 5), (30, 20), (38, 20))] == [
        red, red, blue, blue, blue, red, red]

    # Text that is not a length is a value it does not take; what is not text or a number is a type it does not.
    with pytest.raises(ValueError, match="'border_radius' takes a length, or up to four"):
        box(border_radius="wide")
    with pytest.raises(TypeError, match="'border_radius' takes a length, or up to four"):
        box(border_radius=(1, 2, 3, 4, 5))
    with pytest.raises(ValueError, match="'border_radius' takes radii of zero or more"):
        box(border_radius=-2)


def test_a_radius_in_percent_is_of_the_width_across_and_of_the_height_down():
    def drawn(width, height, **corners):
        tree = Tree(80, 40)
        tree.render(box(width=width, height=height, background="#ffffff", **corners))
        return pixels(tree)

    assert drawn(40, 40, border_radius="50%") == drawn(40, 40, border_radius=20)
    assert drawn(80, 40, border_radius="50%") == drawn(80, 40, border_shape=lambda *size: Path.rounded_rect(0, 0, 80, 40, ((40, 20),) * 4))
    assert drawn(80, 40, border_radius=("25%", 0)) == drawn(
        80, 40, border_shape=lambda *size: Path.rounded_rect(0, 0, 80, 40, ((20, 10), 0, (20, 10), 0)))
    # Beside lengths each corner is as it is written, and a corner is cut as well as rounded.
    assert drawn(80, 40, border_radius=("50%", 4, "10%", 0)) != drawn(80, 40, border_radius=("50%", 4, "20%", 0))
    assert drawn(80, 40, border_radius="50%", corner_shape="bevel") == drawn(
        80, 40, border_shape=Path.polygon([(40, 0), (80, 20), (40, 40), (0, 20)]))


def test_radii_in_percent_that_overlap_are_scaled_down_together_as_css_scales_them():
    def corners(width, height, radius):
        tree = Tree(200, 200)
        tree.render(box(key="a", width=width, height=height, border_radius=radius))
        tree.lay_out()
        return outline.corners(tree.find("a"), width, height)

    # All of the width and all of the height at every corner are twice what fits, across and down alike.
    assert corners(100, 40, "100%") == ((50, 20),) * 4
    # Three quarters of a side and three quarters more: each is two thirds of what it asked for, and so is the square one.
    assert corners(60, 120, ("75%", "75%", 30, 0)) == ((30, 60), (30, 60), 20, 0)
    assert corners(50, 50, "50%") == 25


def test_a_box_with_a_radius_in_percent_that_changes_its_size_is_drawn_as_a_fresh_one():
    def described(width):
        return box(box(width=80, height=40, background="#0000ff"), width=width, height=40, overflow="hidden",
                   border_radius="50%", border=("3px solid #ff0000"), box_shadow=Shadow(0, 0, spread=2, color="#ffffff"))

    kept = Tree(80, 40)
    for width in (40, 80, 30):
        kept.render(described(width))
        fresh = Tree(80, 40)
        fresh.render(described(width))
        assert pixels(kept) == pixels(fresh), width


THREE = ("flex_grow", "flex_shrink", "flex_basis")


@pytest.mark.parametrize("written, three", [
    (1, (1, 1, "0%")), ("2.5", (2.5, 1, "0%")), ("1 0", (1, 0, "0%")), ("1 200px", (1, 1, "200px")), ("200px 1", (1, 1, "200px")),
    ("30%", (1, 1, "30%")), ("2 1 200px", (2, 1, "200px")), ("1 1 0", (1, 1, 0)), ("0 auto", (0, 1, "auto")),
    ((1, 0), (1, 0, "0%")), ((1, 0, 200), (1, 0, 200)), ([1, "10em"], (1, 1, "10em")),
    ("auto", (1, 1, "auto")), ("none", (0, 0, "auto")), ("initial", (0, 1, "auto")),
    ("content", (1, 1, "content")), ("1 min-content", (1, 1, "min-content")), ("1 12pt", (1, 1, "12pt")),
])
def test_a_flex_states_how_much_an_element_grows_and_shrinks_and_from_what_size_as_css_reads_it(written, three):
    states = dict(zip(THREE, three))
    assert box(flex=written).declared == states
    assert rule(".a", flex=written).declared == states


def test_elements_of_a_flex_share_the_whole_room_and_of_an_auto_what_their_contents_leave():
    def widths(first, second):
        tree = Tree(100, 10)
        tree.render(row(box(box(width=40), key="a", flex=first), box(box(width=20), key="b", flex=second)))
        tree.lay_out()
        return tuple(tree.find(key).place.width for key in "ab")

    assert widths(1, 1) == (50, 50) and widths(3, 2) == (60, 40)
    assert widths("auto", "auto") == (60, 40) and widths("none", 1) == (40, 60) and widths("initial", None) == (40, 20)
    assert widths("0 0 45%", "1 10px") == (45, 55)


def test_a_flex_that_cuts_off_what_it_holds_keeps_its_height_in_a_column_as_tall_as_its_contents():
    def heights(flex, **column_of):
        tree = Tree(100, 100)
        tree.render(box(box(box(box(height=30), key="body", flex=flex, overflow="hidden"), box(height=10), key="card",
                            flex_shrink=0, **column_of)))
        tree.lay_out()
        return tuple(tree.find(key).place.height for key in ("card", "body"))

    assert heights(1) == heights("2 3") == heights("1 1 0%") == (40, 30)
    # A length of 0 is none in either, and where the column has a height both share all of it.
    assert heights("1 1 0px") == (10, 0) and heights(1, height=60) == heights("1 1 0px", height=60) == (60, 50)


def test_of_a_flex_and_the_three_it_states_the_last_written_stands_and_none_takes_them_back():
    assert box(flex=1, flex_basis=20).declared == {"flex_grow": 1, "flex_shrink": 1, "flex_basis": 20}
    assert box(flex_basis=20, flex=2).declared == {"flex_grow": 2, "flex_shrink": 1, "flex_basis": "0%"}
    assert box(flex=None).declared == {} == box(flex="2 1 10px").replace(flex=None).declared
    # A stronger rule's stands over what a weaker one said of one of them.
    tree = Tree(100, 10, stylesheet=[rule("box", flex_basis=70, flex_grow=5), rule(".own", flex="none")])
    tree.render(row(box(key="a", classes="own"), box(key="b", flex=1)))
    tree.lay_out()
    assert [tree.find(key).place.width for key in "ab"] == [0, 100]


def test_a_flex_follows_a_signal_and_takes_a_variable_as_a_fresh_one_is_laid_out():
    share = signal(1)

    def described(first):
        return row(box(key="a", flex=first), box(key="b", flex=var("rest")), variables=dict(rest="1 10px"))

    def widths(tree):
        tree.lay_out()
        return [tree.find(key).place.width for key in "ab"]

    kept = Tree(100, 10)
    kept.render(described(share))
    for value in (1, 3, (2, 0, 28), "none", None, "1 2"):
        share.set(value)
        fresh = Tree(100, 10)
        fresh.render(described(value))
        assert widths(kept) == widths(fresh), value
    share.set((2, 0, 28))
    assert widths(kept) == [69, 31]


@pytest.mark.parametrize("wrong", ["1 2 3", "1 2 3 4", "10px 20px", "1 10px 2", "", -1, "1 -1", True, (1, None), [], {},
                                   "wide", "1 none", "none 1", "1,2", "AUTO", "inherit", "1 calc(10px + 5px)", "1 1 -5px",
                                   (1, 1, -5), "1 1 -1em", "inf"])
def test_what_is_no_flex_is_refused_saying_what_to_write(wrong):
    with pytest.raises((TypeError, ValueError), match="'flex' takes how much an element grows, how much it shrinks and the "
                                                      "size it does so from, such as 1, '2 1 200px', '1 auto' or 'none'"):
        box(flex=wrong)


def test_a_border_lies_between_the_outline_and_the_edge_inside_it_whatever_its_width():
    green, red = (0, 255, 0, 255), (255, 0, 0, 255)
    tree = Tree(60, 60)
    # A border wider than twice the radius keeps the outline's corner outside and is square inside.
    tree.render(box(width=40, height=40, background="#ff0000", border_radius=4, border_width=10,
                    border_color="#00ff00"))
    image = pixels(tree)
    assert [image.pixel(x, y) for x, y in ((0, 0), (20, 5), (10, 10), (20, 20))] == [(0, 0, 0, 0), green, red, red]

    # Inside, each corner gives up the width of the side beside it in each direction: with radius 20, a right
    # border of 16 and a top border of 4, the inner top right corner is 4 across and 16 down.
    tree.render(box(width=60, height=60, background="#ff0000", border_radius=20, border_width=(4, 16, 4, 4),
                    border_color="#00ff00"))
    image = pixels(tree)
    assert [image.pixel(x, y) for x, y in ((42, 5), (43, 8), (42, 14), (43, 30))] == [green, green, red, red]

    # A border step as wide as half the box or wider covers the box and nothing past it.
    def green_pixels(width):
        tree = Tree(100, 100, padding=40)
        tree.render(box(width=20, height=20, paint=[paint.border("#00ff00", width)]))
        image = numpy.frombuffer(pixels(tree).rgba8(), numpy.uint8).reshape(100, 100, 4)
        return int((image[..., 1] > 128).sum())

    assert {width: green_pixels(width) for width in (10, 20, 30)} == {10: 400, 20: 400, 30: 400}


def test_what_a_box_holds_is_cut_to_the_room_inside_its_border_in_the_directions_its_overflow_says():
    green, blue = (0, 255, 0, 255), (0, 0, 255, 255)
    tree = Tree(100, 80)
    tree.render(box(box(width=200, height=200, background="#0000ff"), width=100, height=80, border_radius=20,
                    border_width=6, border_color="#00ff00", overflow="hidden"))
    image = pixels(tree)
    # The border stays over what runs past it, round the corner too, and inside it the child shows.
    assert [image.pixel(x, y) for x, y in ((97, 40), (50, 77), (8, 8), (50, 40))] == [green, green, green, blue]

    # 'clip' cuts in its own direction alone; 'hidden' or 'scroll' in either direction cuts in both.
    def cut(**overflow):
        tree = Tree(100, 100)
        tree.render(box(box(key="held", width=200, height=200, background="#0000ff", flex_shrink=0),
                        key="frame", width=50, height=50, **overflow))
        image = pixels(tree)
        return tuple(image.pixel(x, y)[3] == 0 and tree.hit_test(x, y) is None for x, y in ((75, 25), (25, 75)))

    cuts = {"overflow_x hidden": cut(overflow_x="hidden"), "overflow_y hidden": cut(overflow_y="hidden"),
            "overflow scroll": cut(overflow="scroll"), "overflow_x clip": cut(overflow_x="clip"),
            "overflow_y clip": cut(overflow_y="clip"), "overflow visible": cut(overflow="visible")}
    assert cuts == {"overflow_x hidden": (True, True), "overflow_y hidden": (True, True),
                    "overflow scroll": (True, True), "overflow_x clip": (True, False),
                    "overflow_y clip": (False, True), "overflow visible": (False, False)}

    # A point in the border hits the box, not what runs under it; a point inside the border hits what it holds.
    tree = Tree(100, 100)
    tree.render(box(box(box(key="held", width=200, height=200, flex_shrink=0, margin=-30), key="frame", width=60,
                        height=60, border_width=10, overflow="hidden")))
    assert (tree.hit_test(3, 30).key, tree.hit_test(30, 30).key, tree.hit_test(70, 30)) == ("frame", "held", None)

    # Cut across alone, what runs far below the box is painted and hit along all its length.
    tree = Tree(100, 200)
    tree.render(box(box(box(key="tall", width=20, height=150, background="#ff0000", flex_shrink=0), width=40, height=40,
                        overflow_x="clip"), padding=10))
    image = numpy.frombuffer(pixels(tree).rgba8(), numpy.uint8).reshape(200, 100, 4)
    assert (int((image[..., 3] > 128).sum()), tree.hit_test(20, 155).key) == (3000, "tall")

    # Turned and drawn four pixels a unit, a cut in one direction stands where a rectangle just covering what it
    # holds would cut it.
    def drawn(**overflow):
        tree = Tree(200, 200)
        tree.render(box(box(box(width=300, height=300, background="#ff0000", margin_left=-100, margin_top=-100,
                                flex_shrink=0), width=60, height=60, rotate="30deg", margin_left=70, margin_top=70,
                            **overflow)))
        return numpy.frombuffer(_native.render_cpu(tree.paint(), 200, 200, 4.0, None, True).rgba8(), numpy.uint8)

    def covered(graphics, placed):
        with graphics.layer(clip=Path.rect(0, -400, 60, 860)):
            graphics.no_stroke()
            graphics.fill("#ff0000")
            graphics.rect(-100, -100, 300, 300)

    tree = Tree(200, 200)
    tree.render(box(box(width=60, height=60, rotate="30deg", margin_left=70, margin_top=70, paint=[covered])))
    expected = numpy.frombuffer(_native.render_cpu(tree.paint(), 200, 200, 4.0, None, True).rgba8(), numpy.uint8)
    assert int(numpy.abs(drawn(overflow_x="clip").astype(int) - expected).max()) <= 2


def test_a_box_shadow_fades_as_one_gaussian_of_half_its_blur_whatever_its_corners():
    sigma = 6.0

    def edge(radius):
        tree = Tree(180, 240, padding=40)
        tree.render(box(width=100, height=160, background="#ffffff", border_radius=radius,
                        box_shadow=Shadow(0, 0, 2 * sigma, color="#000000")))
        image = pixels(tree)
        return [image.pixel(x, 120)[3] for x in range(15, 40)]

    gaussian = [255 * 0.5 * math.erfc((40 - x - 0.5) / (sigma * math.sqrt(2))) for x in range(15, 40)]
    for radius in (0, (0.01, 0, 0, 0)):
        assert max(abs(found - expected) for found, expected in zip(edge(radius), gaussian)) <= 2, radius


def test_a_spread_shadow_grows_its_corners_as_css_does_and_a_box_with_no_room_casts_its_spread():
    from sigil.elements import outline

    # A radius smaller than the spread grows by the spread times 1 + (radius / spread - 1) cubed.
    grown = {(4, 10): 11.84, (0, 10): 0.0, (20, 10): 30.0, (4, -10): 0.0, (20, -5): 15.0}
    assert {given: round(outline.grown(*given), 2) for given in grown} == grown
    top_left, top_right, (across, down), bottom_left = outline.grown((4, 0, (4, 20), 20), 10)
    assert [round(radius, 2) for radius in (top_left, top_right, across, down, bottom_left)] == [
        11.84, 0.0, 11.84, 30.0, 30.0]

    tree = Tree(80, 80, padding=40)
    tree.render(box(width=0, height=0, box_shadow=Shadow(spread=10, color="#000000")))
    image = numpy.frombuffer(pixels(tree).rgba8(), numpy.uint8).reshape(80, 80, 4)
    assert int((image[..., 3] == 255).sum()) == 400 and int((image[..., 3] > 0).sum()) == 400

    # A sharp shadow's curved edge is smoothed as a filled outline's is: the shadow of a box at (20, 20)
    # spread 10 has a corner of 11.84 at (10, 10), which crosses the pixels beside (17, 10) in part.
    tree = Tree(80, 80, padding=20)
    tree.render(box(width=40, height=40, border_radius=4, box_shadow=Shadow(spread=10, color="#000000")))
    image = pixels(tree)
    assert [0 < image.pixel(x, y)[3] < 255 for x, y in ((17, 10), (10, 17))] == [True, True]


def test_a_fill_is_laid_against_the_box_it_fills():
    red, blue, half = (255, 0, 0), (0, 0, 255), (128, 0, 128)

    def colours(fill, points, width=100, height=40, **declared):
        tree = Tree(width, height)
        tree.render(box(width=width, height=height, background=fill, **declared))
        image = pixels(tree)
        return [image.pixel(x, y)[:3] for x, y in points]

    def near(found, expected, within=10):
        return all(abs(a - b) <= within for pixel, wanted in zip(found, expected, strict=True)
                   for a, b in zip(pixel, wanted))

    # Stops with no place are spread between the ones beside them; one placed behind another stands with it.
    stops = {
        ("#f00", "#0f0", "#00f"): (("#f00", 0.0), ("#0f0", 0.5), ("#00f", 1.0)),
        (("#f00", 0.2), "#0f0", ("#00f", "80%"), "#fff"): (("#f00", 0.2), ("#0f0", 0.5), ("#00f", 0.8), ("#fff", 1.0)),
        (("#f00", 0.6), ("#0f0", 0.3), "#00f"): (("#f00", 0.6), ("#0f0", 0.6), ("#00f", 1.0)),
    }
    assert {given: linear_gradient(*given).stops for given in stops} == stops
    # A fill is a value: the same words are the same fill.
    assert linear_gradient("90deg", "#f00", "#00f") == linear_gradient("to right", "#f00", "#00f") == LinearGradient(
        math.pi / 2, stops=(("#f00", 0.0), ("#00f", 1.0)))
    assert box(background=linear_gradient("#f00",
                                          "#00f")) == box(background=linear_gradient("to bottom", "#f00", "#00f"))

    ends = ((0, 20), (50, 20), (99, 20))
    assert near(colours(linear_gradient("to right", "#ff0000", "#0000ff"), ends), [red, half, blue])
    assert near(colours(linear_gradient("#ff0000", "#0000ff"), ((50, 0), (50, 20), (50, 39))), [red, half, blue])
    # Toward a corner the first and last colours reach the corners and the half way colour the other two,
    # whatever shape layout gave the box.
    corner = linear_gradient("to bottom right", "#ff0000", "#0000ff")
    assert near(colours(corner, ((0, 0), (99, 39), (99, 0), (0, 39))), [red, blue, half, half])
    assert near(colours(corner, ((0, 0), (39, 99), (39, 0), (0, 99)), width=40, height=100), [red, blue, half, half])
    # A stop's place holds its colour up to there.
    assert near(colours(linear_gradient("to right", ("#ff0000", 0.5), "#0000ff"), ((25, 20), (48, 20))), [red, red])

    # An ellipse takes the box's proportions and a circle does not.
    centre_and_sides = ((50, 20), (99, 20), (50, 39), (75, 20), (50, 30))
    assert near(colours(radial_gradient("#ff0000", "#0000ff", size="farthest-side"), centre_and_sides),
                [red, blue, blue, half, half])
    assert near(colours(radial_gradient("#ff0000", "#0000ff", shape="circle", size="closest-side"),
                        ((50, 20), (70, 20), (50, 39), (60, 20))), [red, blue, blue, half])
    assert near(colours(radial_gradient("#ff0000", "#0000ff", at="left top", shape="circle", size="farthest-side"),
                        ((0, 0), (99, 0), (50, 0))), [red, blue, half])

    # Round the centre, clockwise from straight up, or from where it is told to start.
    green, white = (0, 255, 0), (255, 255, 255)
    wheel = ("#ff0000", ("#00ff00", 0.25), ("#0000ff", 0.5), ("#ffffff", 0.75), "#ffffff")
    assert near(colours(conic_gradient(*wheel), ((51, 1), (98, 20), (50, 38), (2, 20))),
                [red, green, blue, white], within=24)
    assert near(colours(conic_gradient(*wheel, start="90deg"), ((98, 21), (50, 38), (2, 20), (50, 1))),
                [red, green, blue, white], within=24)

    # The seam beneath: a function of the box's size that answers a paint.
    def across(width, height):
        return Gradient.linear(0, 0, width, 0, [("#ff0000", 0), ("#0000ff", 1)])

    assert colours(across, ends) == colours(linear_gradient("to right", "#ff0000", "#0000ff"), ends)
    # A fill laid against the box keeps to the box's rounded corners.
    assert colours(radial_gradient("#ff0000", "#0000ff"), ((1, 1),), border_radius=12) == [(0, 0, 0)]

    with pytest.raises(ValueError, match="a gradient needs at least two stops"):
        linear_gradient("to right", "#ff0000")
    with pytest.raises(ValueError, match="'to middle' is not a direction"):
        linear_gradient("to middle", "#ff0000", "#0000ff")
    with pytest.raises(TypeError, match="a stop is a colour, or \\(colour, place\\), not 3"):
        linear_gradient("#ff0000", 3)
    with pytest.raises(ValueError, match="'30em' is not where a stop stands"):
        linear_gradient(("#ff0000", "30em"), "#0000ff")
    with pytest.raises(ValueError, match="'huge' is not how far a radial fill reaches"):
        radial_gradient("#ff0000", "#0000ff", size="huge")
    with pytest.raises(ValueError, match="'square' is not a shape of a radial fill"):
        radial_gradient("#ff0000", "#0000ff", shape="square")


def test_several_fills_lie_the_first_on_top_each_blended_with_those_beneath_it():
    red, half = "#ff0000", linear_gradient("to right", "#00ff00", ("#00ff00", 0.5), ("transparent", 0.5), "transparent")

    def both(**declared):
        """The colours of the two halves of a box over a blue ground."""
        picture = each_shown([box(width=40, height=20, **declared)], background="#0000ff")[0]
        return picture.pixel(10, 10)[:3], picture.pixel(30, 10)[:3]

    assert both(background=[half, red]) == ((0, 255, 0), (255, 0, 0)) == both(paint=paint.fill([half, red]))
    assert both(background=[red, half]) == ((255, 0, 0),) * 2
    # A blend is with the fills beneath alone: the ground under the element is no part of it.
    assert both(background=[half, red], background_blend_mode=["screen"]) == ((255, 255, 0), (255, 0, 0))
    assert both(background=[red], background_blend_mode="screen") == ((255, 0, 0),) * 2
    assert both(background=[half, "transparent"], background_blend_mode="screen") == ((0, 255, 0), (0, 0, 255))
    # One for each, or repeated where there are fewer.
    assert both(background=["#0000ff", half, red],
                background_blend_mode="screen, normal") == ((0, 255, 255), (255, 0, 255))
    assert both(background=["#0000ff", half, red], background_blend_mode="screen") == ((255, 255, 255), (255, 0, 255))
    assert both(background=[]) == ((0, 0, 255),) * 2

    text_of_two = "linear-gradient(to right, #0f0 50%, #0000 50%), linear-gradient(#f00, #f00)"
    assert both(background=text_of_two) == ((0, 255, 0), (255, 0, 0)) == both(paint=paint.fill(text_of_two))
    listed = [text_of_two.split(", l")[0], "linear-gradient(#f00, #f00)"]
    assert box(background=text_of_two).own["background"] == box(background=listed).own["background"]
    # A colour is no list, nor is a surface's name with its size.
    assert (box(background=[1, 0, 0]).own["background"],
            box(background=["feed", 64, 36]).own["background"]) == ((1, 0, 0), ("feed", 64, 36))
    for wrong in (dict(background=[red, "nothing"]), dict(background_blend_mode="overly"),
                  dict(background_blend_mode=[])):
        with pytest.raises(ValueError, match="'background"):
            box(**wrong)

    each_shown([box(width=20, height=20, **declared) for declared in (
        dict(background=[half, red]), dict(background=[half, red], background_blend_mode="screen"),
        dict(background=[red, half], background_blend_mode="screen"),
        dict(background=red, background_blend_mode="screen"),
        dict(background=[half, "currentcolor"], color="#ffff00"), {})])

    # As many colours as before are mixed each with its own; any other list takes the place of the one before.
    tree = Tree(40, 20)
    for now, fill, shown in ((0.0, [red, "#00ff00"], None), (1.0, ["#0000ff", "#00ff00"], None),
                             (1.5, None, ((0.5, 0, 0.5, 1), (0, 1, 0, 1))), (9.0, [half] * 4, None),
                             (9.5, None, (LinearGradient,) * 4)):
        if fill is not None:
            tree.render(box(key="it", width=40, height=20, background=fill, transition="1s linear"))
        tree.update(now)
        if shown is not None:
            painted = tree.find("it").own["background"]
            assert (tuple(map(type, painted)) if shown[0] is LinearGradient else painted) == shown
    tree.render(box(key="it", width=40, height=20, background=red, transition="1s linear"))
    tree.update(10.0)
    assert tree.find("it").own["background"] == red


def test_stops_outside_zero_and_one_stand_where_they_are_written_as_css_lays_them():
    def colours(fill, points, **declared):
        tree = Tree(100, 60)
        tree.render(box(width=100, height=60, background=fill, **declared))
        image = pixels(tree)
        return [image.pixel(x, y)[:3] for x, y in points]

    def near(found, expected, within=3):
        return all(abs(a - b) <= within for pixel, wanted in zip(found, expected, strict=True)
                   for a, b in zip(pixel, wanted))

    # Red at -0.5 and blue at 1.5: the box shows the middle half of the colours between them.
    quarter, three_quarters, half = (191, 0, 64), (64, 0, 191), (128, 0, 128)
    beyond = (("#ff0000", -0.5), ("#0000ff", 1.5))
    assert near(colours(linear_gradient("to right", *beyond), ((0, 30), (99, 30))), [quarter, three_quarters])
    # A radial fill runs from its centre, where the colour is that at zero, to beyond its edge.
    circle = dict(shape="circle", size="closest-side")
    assert near(colours(radial_gradient(("#ff0000", -1), ("#0000ff", 1), **circle), ((50, 30),)), [half])
    assert near(colours(radial_gradient("#ff0000", ("#0000ff", 2), **circle), ((50, 30), (80, 30))),
                [(255, 0, 0), half])
    # Round the centre, the turn shows the stretch from zero to one.
    assert near(colours(conic_gradient(*beyond), ((51, 1),)), [quarter], within=6)


def test_what_a_placed_element_holds_of_its_paint_is_taken_back_as_a_declaration():
    tree = Tree(100, 100, font_size=10)
    sides = {f"border_{side}_{what}": value for side in ("top", "right", "bottom", "left")
             for what, value in (("color", "#0f0"), ("style", "double"))}
    every = dict(background=[linear_gradient("#f00", "#00f"), "currentcolor"], background_blend_mode="screen, normal",
                 border_radius=("1em", 2), box_shadow=Shadow(1, 2, 3),
                 border_color=("#0f0", (1, 0, 0), "currentcolor"), border_style="solid dashed", **sides,
                 outline_color="currentcolor", outline_style="dotted", outline_width="0.1em", outline_offset="-1em",
                 stroke=[Stroke("#f00", width="1em", dasharray=("1em", 2)), "currentcolor"], stroke_width="0.2em",
                 stroke_linecap="round", stroke_linejoin="bevel", stroke_miterlimit=2, stroke_dasharray="1em 2 3",
                 stroke_dashoffset="1em", stroke_start=0.25, stroke_end=1.5, stroke_corners="1em",
                 stroke_align="outside",
                 border_shape=ROUND, opacity=0.5, mix_blend_mode="multiply", blur="0.2em", translate_x="50%",
                 translate_y="1em", rotate="45deg", scale=2, scale_x=0.5, scale_y=1.5, skew_x=0.1, skew_y="5deg",
                 transform_origin=("left", "1em"), filter="blur(2px)", backdrop_filter=["invert(1)", glow],
                 mask_image=linear_gradient("#000", "#0000"), mask_mode="luminance", mask_size=("1em", "50%"),
                 corner_shape="bevel round", offset_path='path("M0 0 L50 0")', offset_distance="50%",
                 offset_rotate="reverse 45deg")
    assert every.keys() == PAINT
    tree.render(box(key="a", **every))
    own = tree.find("a").own
    for name in PAINT:
        tree.render(box(key="b", **{name: own[name]}))
        assert tree.find("b").own[name] == own[name], name


def test_an_element_and_what_it_holds_meet_the_picture_as_one_group():
    tree = Tree(40, 40, background="#808080")
    tree.render(box(box(width=10, height=10, background="#ffffff"), key="group", width=20, height=20,
                    background="#ff0000", opacity=0.5, mix_blend_mode="multiply", blur=2))
    expected = Graphics(40, 40)
    expected.no_stroke()
    expected.fill("#808080")
    expected.rect(0, 0, 40, 40)
    with expected.layer(opacity=0.5, blend_mode="multiply", blur=2):
        expected.fill("#ff0000")
        expected.rect(0, 0, 20, 20)
        expected.fill("#ffffff")
        expected.rect(0, 0, 10, 10)
    assert tree.paint().transcript() == expected.finish().transcript()

    # Multiplied into mid grey, red keeps half its red and nothing else.
    tree.render(box(width=20, height=20, background="#ff0000", mix_blend_mode="multiply"))
    assert pixels(tree).pixel(10, 10) == (128, 0, 0, 255) and pixels(tree).pixel(30, 30) == (128, 128, 128, 255)

    # An element faded to nothing is not painted, and neither is what it holds.
    tree.render(box(box(width=10, height=10, background="#ffffff"), opacity=0))
    plain = Tree(40, 40, background="#808080")
    plain.render([])
    assert tree.paint().transcript() == plain.paint().transcript()

    with pytest.raises(ValueError, match="'blur' takes a blur of zero or more"):
        box(blur=-1)
    with pytest.raises(TypeError, match="'mix_blend_mode' takes the name of a blend"):
        box(mix_blend_mode=3)


def test_siblings_are_painted_and_hit_in_the_order_of_their_z_index():
    tree = Tree(40, 20)

    def described(lifted):
        return row(box(key="a", width=20, height=20, background="#ff0000", z_index=lifted),
                   box(key="b", width=20, height=20, background="#00ff00", margin_left=-10))

    tree.render(described(None))
    assert pixels(tree).pixel(15, 10) == (0, 255, 0, 255) and tree.hit_test(15, 10) is tree.find("b")
    tree.render(described(1))
    assert pixels(tree).pixel(15, 10) == (255, 0, 0, 255) and tree.hit_test(15, 10) is tree.find("a")
    # It moves nothing, and it is the layout's depth for the element.
    assert tree.bounds("b") == (10, 0, 20, 20)
    assert (tree.find("a").place.z_index, tree.find("a").settings.z_index,
            tree.find("b").place.z_index) == (1.0, "1", 0.0)

    with pytest.raises(ValueError, match="on a box under BoxLayout: 'top' is not a value of 'z-index'"):
        tree.render(box(z_index="top"))


def test_what_layout_leaves_out_or_a_box_cuts_off_is_neither_painted_nor_hit(instrument):
    tree = Tree(60, 20, font_family=instrument, font_size=10)
    tree.render(row(box(text("abc"), key="gone", width=20, height=20, background="#ff0000", display="none"),
                    box(key="shown", width=20, height=20, background="#00ff00")))
    assert tree.bounds("shown") == (0, 0, 20, 20) and tree.hit_test(5, 5) is tree.find("shown")
    shown = tree.paint().transcript()
    assert "#ff0000" not in shown and "glyph" not in shown

    # What a box holds is cut to the box when it says so, and is then hit only inside it.
    def described(overflow):
        return box(box(key="inside", width=40, height=10, background="#ff0000"),
                   key="frame", width=20, height=20, overflow=overflow)

    tree.render(described("visible"))
    assert pixels(tree).pixel(30, 5) == (255, 0, 0, 255) and tree.hit_test(30, 5) is tree.find("inside")
    tree.render(described("hidden"))
    assert pixels(tree).pixel(30, 5)[3] == 0 and tree.hit_test(30, 5) is None
    assert tree.hit_test(10, 5) is tree.find("inside") and tree.hit_test(10, 15) is tree.find("frame")


def test_an_image_element_takes_its_source_size_and_shows_a_maker():
    dial = Graphics(40, 20)
    dial.clear("#336699")
    tree = Tree(200, 60)
    tree.render(row(image(dial, key="natural"), image(dial, key="scaled", width=80), align_items="start"))
    assert tree.bounds("natural") == (0, 0, 40, 20)
    assert tree.bounds("scaled") == (40, 0, 80, 40)
    assert isinstance(tree.find("scaled"), Placed)

    shown = tree.picture().transcript()
    assert shown.count("#336699") == 2

    with pytest.raises(TypeError, match="shows a picture file, an Image, a maker or a composition"):
        image(object(), width=10, height=10)


def test_an_element_shows_a_composition_made_at_the_size_of_its_room(needs_device):
    from sigil.compositor import shader
    from sigil.painter import Painter
    from sigil.session import ComposedFrame

    # Red on the left half of whatever it fills, blue on the right, and as
    # green as it was made wide.
    halves = shader("""
    fn shade(uv: vec2<f32>) -> vec4<f32> {
        let side = select(vec3<f32>(0.0, 0.0, 1.0), vec3<f32>(1.0, 0.0, 0.0), uv.x < 0.5);
        return vec4<f32>(side.r, frame.resolution.x / 255.0, side.b, 1.0);
    }
    """)

    def over(graphics, placed):
        graphics.image(halves, 0, 0, placed.place.width, placed.place.height)

    tree = Tree(100, 40)
    tree.render(row(image(halves, key="element", width=40, height=20, padding=5, border_radius=4),
                    box(key="painted", width=60, height=40, paint=over)))
    painter = Painter()
    frame = ComposedFrame(100, 40, 0.0, 0, painter.surfaces, painter.composition(tree))
    # One composition, shown at two sizes: the element's content and the painted box.
    assert {(made.width, made.height) for made in frame.composed().values()} == {(30.0, 10.0), (60.0, 40.0)}
    drawn = frame.render("auto")
    assert drawn.pixel(10, 10) == (255, 30, 0, 255) and drawn.pixel(30, 10) == (0, 30, 255, 255)
    assert drawn.pixel(2, 2)[3] == 0, "the padding is left clear"
    assert drawn.pixel(50, 30) == (255, 60, 0, 255) and drawn.pixel(90, 30) == (0, 60, 255, 255)

    # With no painter at work the picture names a composition nothing makes.
    assert tree.paint().surfaces()[0].startswith("unpainted composition")


# What a program's place in what it fills is, as red across and green down.
PLACE = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(uv, 0.0, 1.0); }"


def composed(tree):
    """A tree's picture, with what it shows made."""
    from sigil.painter import Painter
    from sigil.session import ComposedFrame

    painter = Painter()
    return ComposedFrame(int(tree.width), int(tree.height), 0.0, 0, painter.surfaces, painter.composition(tree)).render("auto")


def nearly(pixel, other, most=4):
    return max(abs(one - two) for one, two in zip(pixel, other)) <= most


def test_a_composition_that_is_a_background_is_made_at_the_size_of_the_box_wherever_it_stands(needs_device):
    from sigil.compositor import shader

    place = shader(PLACE)
    ways = {"a background": dict(background=place), "a listed one": dict(background=[place, "#0000ff"]),
            "a function's": dict(background=lambda width, height: place),
            "a step": dict(paint=[paint.fill(place)]), "a layer of steps": dict(paint=[paint.layer(paint.fill(place))])}
    for name, declared in ways.items():
        tree = Tree(400, 400)
        tree.render([box(key="first", position="absolute", left=0, top=0, width=100, height=100, **declared),
                     box(key="second", position="absolute", left=200, top=250, width=150, height=80, **declared)])
        drawn = composed(tree)
        for left, top, width, height in ((0, 0, 100, 100), (200, 250, 150, 80)):
            assert nearly(drawn.pixel(left, top), (0, 0, 0, 255)), name
            assert nearly(drawn.pixel(left + width - 1, top + height - 1), (255, 255, 0, 255)), name
            assert nearly(drawn.pixel(left + width // 2, top), (128, 0, 0, 255)), name


def test_a_fill_is_laid_against_the_whole_box_and_a_border_over_it(needs_device):
    from sigil.compositor import shader

    fills = {"a gradient": "radial-gradient(50% 50%, #ff0000 0 98%, #0000ff)", "a composition": shader(PLACE)}
    for name, fill in fills.items():
        bare, bordered = Tree(100, 60), Tree(100, 60)
        bare.render(box(width=100, height=60, background=fill))
        bordered.render(box(width=100, height=60, background=fill, border="10px solid transparent"))
        assert composed(bare) == composed(bordered), name
        # Inside the border the fill is the size of the room there, as CSS has it unasked.
        inside, alone = Tree(100, 60), Tree(80, 40)
        inside.render(box(box(width="100%", height="100%", background=fill), width=100, height=60,
                          border="10px solid transparent"))
        alone.render(box(width=80, height=40, background=fill))
        shown, room = composed(inside), composed(alone)
        assert [shown.pixel(10 + x, 10 + y) for x in range(0, 80, 9) for y in range(0, 40, 9)] == [
            room.pixel(x, y) for x in range(0, 80, 9) for y in range(0, 40, 9)], name


def test_tiles_that_are_a_background_are_fitted_to_the_box(needs_device):
    from sigil import Graphics
    from sigil.fills import tile

    leaf = Graphics(24, 24)
    leaf.no_stroke()
    leaf.fill("#7fd1b0")
    leaf.circle(12, 12, 9)

    def shown(background):
        tree = Tree(300, 200)
        tree.render(box(position="absolute", left=40, top=30, width=130, height=70, background=background))
        return composed(tree)

    fitted = shown(tile(leaf, repeat="round"))
    assert fitted == shown(lambda width, height: tile(leaf, repeat="round", area=(width, height)))
    assert fitted != shown(tile(leaf, repeat="round", area=(300, 200)))
    # Five across: each of the first and the last touches its side of the box.
    assert fitted.pixel(40 + 13, 40)[3] == fitted.pixel(170 - 13, 40)[3] == 255


def test_a_maker_that_is_a_background_lies_from_the_corner_of_the_box_in_its_own_units_and_a_world_over_it_all(needs_device):
    from sigil import Graphics

    badge = Graphics(20, 20)
    badge.no_stroke()
    badge.fill("#ff0000")
    badge.rect(0, 0, 10, 20)
    badge.fill("#0000ff")
    badge.rect(10, 0, 10, 20)
    tree = Tree(200, 200)
    tree.render(box(width=100, height=60, background=badge))
    drawn = composed(tree)
    assert drawn.pixel(5, 10) == (255, 0, 0, 255) and drawn.pixel(15, 10) == (0, 0, 255, 255)
    assert drawn.pixel(40, 10)[3] == drawn.pixel(5, 40)[3] == 0

    from sigil.world import World, scene

    room = World(40, 40)
    room.render(scene(background="#336699"))
    tree.render(box(position="absolute", left=60, top=20, width=100, height=60, background=room))
    drawn = composed(tree)
    assert drawn.pixel(62, 22) == drawn.pixel(158, 78) and drawn.pixel(158, 78)[3] == 255
    assert drawn.pixel(50, 30)[3] == drawn.pixel(170, 90)[3] == 0


def test_a_composition_carries_the_edge_of_its_box_on_where_the_shape_reaches_past_it(needs_device):
    from sigil import Path
    from sigil.compositor import shader

    tree = Tree(200, 200)
    tree.render(box(position="absolute", left=50, top=50, width=60, height=60, background=shader(PLACE),
                    border_shape=lambda width, height: Path.rect(-20, -20, width + 40, height + 40)))
    drawn = composed(tree)
    assert nearly(drawn.pixel(35, 35), (0, 0, 0, 255), 8)
    assert nearly(drawn.pixel(120, 120), (255, 255, 0, 255), 8)


def test_a_pattern_goes_on_past_its_box_every_way_where_the_shape_or_the_stroke_reaches_out_of_it(needs_device):
    from sigil import Graphics, Path, fills
    from sigil.compositor import solid, stack

    leaf = Graphics(14, 14)
    leaf.no_stroke()
    leaf.fill("#7fd1b0")
    leaf.rect(2, 3, 8, 5)
    # Each laid from a point, so that it may be laid from the same place of a larger box.
    patterns = {
        "stripes": lambda x, y: fills.stripes("#ff0000", "#0000ff", size=6, angle="90deg", x=x, y=y),
        "checker": lambda x, y: fills.checker("#ff0000", "#0000ff", size=7, x=x, y=y),
        "turbulence": lambda x, y: fills.turbulence("#000000", "#ffffff", base_frequency=0.05, seed=3, x=x, y=y),
        "tile": lambda x, y: fills.tile(leaf, position=(x, y)),
        "a stack": lambda x, y: stack(solid("#101820"), fills.stripes("#ff0000", "transparent", size=5, x=x, y=y)),
        "one under a key": lambda x, y: fills.stripes("#ff0000", "#0000ff", size=6, x=x, y=y).keyed("a"),
    }

    def shown(**declared):
        tree = Tree(160, 160)
        tree.render(box(position="absolute", **declared))
        return numpy.frombuffer(composed(tree).rgba8(), numpy.uint8).astype(int)

    out = lambda width, height: Path.rect(-20, -30, width + 45, height + 60)
    for name, laid in patterns.items():
        reaching = shown(left=60, top=50, width=50, height=40, border_shape=out, background=laid(0, 0))
        larger = shown(left=40, top=20, width=95, height=100, background=laid(20, 30))
        assert abs(reaching - larger).max() <= 2, name
        stroked = shown(left=60, top=50, width=50, height=40, stroke=laid(0, 0), stroke_width=12, stroke_align="outside")
        larger = shown(left=48, top=38, width=74, height=64, stroke=laid(12, 12), stroke_width=12, stroke_align="inside")
        assert abs(stroked - larger).max() <= 2, name


def test_tiles_that_are_laid_once_or_fitted_to_the_box_are_laid_so_where_the_shape_reaches_past_it(needs_device):
    from sigil import Graphics, Path
    from sigil.fills import tile

    leaf = Graphics(10, 10)
    leaf.clear("#7fd1b0")
    tree = Tree(160, 160)
    tree.render(box(position="absolute", left=60, top=50, width=40, height=30, background=tile(leaf, size="50%", repeat="no-repeat"),
                    border_shape=lambda width, height: Path.rect(-5000, -40, 10000, 120)))
    drawn = composed(tree)
    # One tile, half as wide as the box, and nothing of it past its own edges.
    assert drawn.pixel(61, 51)[3] == drawn.pixel(79, 69)[3] == 255
    assert [drawn.pixel(x, y)[3] for x, y in ((58, 55), (82, 55), (65, 48), (65, 72), (5, 55), (155, 79))] == [0] * 6


def test_a_composition_that_is_a_stroke_is_laid_against_the_box_as_a_gradient_is(needs_device):
    from sigil import Path
    from sigil.compositor import shader

    tree = Tree(300, 200)
    tree.render([box(key="round", position="absolute", left=100, top=20, width=120, height=80, stroke=shader(PLACE),
                     stroke_width=8, stroke_align="inside"),
                 box(key="line", position="absolute", left=100, top=150, width=120, height=0, stroke=shader(PLACE),
                     stroke_width=8, border_shape=lambda width, height: Path.line(0, 0, width, 0))])
    drawn = composed(tree)
    assert nearly(drawn.pixel(102, 22), (4, 7, 0, 255), 8)
    assert nearly(drawn.pixel(217, 97), (250, 246, 0, 255), 8)
    # A line in a box with no height goes through its colours from one end to the other.
    assert drawn.pixel(102, 150)[0] < 12 and drawn.pixel(217, 150)[0] > 242


def test_a_box_that_changes_its_size_has_its_composition_made_again_as_a_fresh_one_does(needs_device):
    from sigil.compositor import shader

    place, kept = shader(PLACE), Tree(200, 200)
    for width in (50, 120, 80):
        fresh = Tree(200, 200)
        for tree in (kept, fresh):
            tree.render(box(key="one", width=width, height=60, background=place))
        assert composed(kept) == composed(fresh)


@pytest.mark.parametrize("held", [
    lambda trail, share: box(box(background=trail, width=80, height=40, flex_shrink=0), width=computed(lambda: 80 * share()),
                             height=40, overflow="hidden"),
    lambda trail, share: box(background=trail, width=40, height=40, scale=computed(lambda: 2 * share()),
                             transform_origin="left top"),
])
def test_a_trail_in_a_box_of_a_stated_size_goes_on_while_what_cuts_or_enlarges_it_changes(needs_device, held):
    from sigil import sketch
    from sigil.compositor import previous, shader
    from sigil.testing import mount

    trail = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(sample(input0, uv).r + 0.2, 0.0, 0.0, 1.0); }",
                   previous())
    share, reds = signal(0.5), []

    @sketch(size=(100, 60))
    def page():
        return held(trail, share)

    with mount(page) as shown:
        for step in range(4):
            share.set(0.5 + step / 8)
            shown.advance(1)
            reds.append(shown.image().pixel(10, 10)[0])
    # A fifth of the way brighter in each frame than in the one before.
    assert [later - before for before, later in zip(reds, reds[1:])] == [51, 51, 51]


def test_an_image_is_fitted_to_the_room_its_element_has():
    room = (0, 0, 60, 60)
    fitted = {
        "fill": (0, 0, 60, 60),
        "contain": (0, 15, 60, 30),
        "cover": (-30, 0, 120, 60),
        "none": (10, 20, 40, 20),
    }
    assert {fit: IMAGE.fitted(fit, (40, 20), room) for fit in fitted} == fitted

    dial = Graphics(40, 20)
    dial.clear("#336699")
    tree = Tree(60, 60)
    tree.render(image(dial, key="shown", width=60, height=60, object_fit="contain"))
    image_ = pixels(tree)
    # All of the source shows, as large as fits, with the room left over above and below it.
    assert tree.bounds("shown") == (0, 0, 60, 60)
    assert [image_.pixel(30, y)[3] for y in (5, 20, 40, 55)] == [0, 255, 255, 0]

    # A source that runs over its room is cut to it, and to its rounded corners.
    tree.render(image(dial, width=60, height=60, object_fit="cover", padding=10, border_radius=30))
    image_ = pixels(tree)
    assert [image_.pixel(x, y)[3] for x, y in ((30, 30), (30, 5), (12, 12), (5, 30))] == [255, 0, 0, 0]

    with pytest.raises(ValueError,
                       match="'object_fit' takes the way an image fits its box, one of fill, contain, cover, "
                                         "none, not 'stretch'"):
        image(dial, width=60, height=60, object_fit="stretch")


def test_a_tree_is_a_maker_a_session_shows():
    from sigil import sketch
    from sigil.session import Session

    @sketch(size=(64, 32))
    class Shown:
        def setup(self):
            self.tree = Tree(64, 32, background="#102030")

        def draw(self):
            self.tree.render(box(width=10, height=10, background="#ffffff"))
            return self.tree

    frame = Session(Shown).run_to(0.0)
    image = frame.render("cpu")
    assert (image.width, image.height) == (64, 32)
    pixels = image.rgba8()
    assert tuple(pixels[:4]) == (255, 255, 255, 255) and tuple(pixels[-4:]) == (0x10, 0x20, 0x30, 255)


def test_a_sketch_writes_a_kind_of_its_own_against_the_same_interface():
    class Meter(Kind):
        name = "meter"
        layout = {"height": "8px"}
        declares = PAINT | {"level"}
        measured = True

        def depends(self, placed):
            return placed.element.own["level"]

        def measure(self, placed, known_width, known_height, width, height):
            return (100 * placed.depends, 0)

        def paint(self, graphics, placed):
            # The box is painted before a kind is asked: this is the content alone.
            x, y, width, height = placed.inner
            graphics.no_stroke()
            graphics.fill(placed.color)
            graphics.rect(x, y, width, height)

    METER = Meter()

    def meter(level, **declared):
        return Element(METER, level=level, **declared)

    tree = Tree(200, 50, color="#00ff00")
    tree.render(box(meter(0.5, key="half", background="#222222", padding=2), meter(0.25, key="quarter"),
                        align_items="start"))
    assert tree.bounds("half") == (0, 0, 54, 8)
    assert tree.find("half").inner == (2, 2, 50, 4)
    assert tree.bounds("quarter") == (0, 8, 25, 8)

    expected = Graphics(200, 50)
    expected.no_stroke()
    expected.fill("#222222")
    expected.rect(0, 0, 54, 8)
    expected.fill("#00ff00")
    expected.rect(2, 2, 50, 4)
    with expected.state():
        expected.translate(0, 8)
        expected.rect(0, 0, 25, 8)
    assert tree.paint().transcript() == expected.finish().transcript()

    # The same placed element measures anew when what its size depends on changes.
    tree.find("quarter").set(level=1.0)
    assert tree.bounds("quarter") == (0, 8, 100, 8)
    with pytest.raises(TypeError, match="'level' is not something a box declares"):
        tree.render(box(level=1))


def test_a_tree_places_by_whatever_layout_it_is_given(instrument):
    from dataclasses import dataclass

    from sigil.elements import Layout, Place

    class Fan(Layout):
        """Every element at its stated size, or its content's; children fanned out by a step from the corner.

        A child with a ``lift`` stands that much nearer than its siblings.
        """

        @dataclass(frozen=True)
        class Settings:
            width: float = 0.0
            height: float = 0.0
            lift: float = 0.0

        def __init__(self, step):
            self.step = step
            self.told = []

        def mounted(self, placed):
            self.told.append(("mounted", placed.key))

        def released(self, placed):
            self.told.append(("released", placed.key))

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)
            self.fan(root)

        def fan(self, placed):
            for index, child in enumerate(placed.children):
                kind = child.element.kind
                size = kind.measure(child, None, None, float("inf"), float("inf")) if kind.measured else (
                    child.settings.width, child.settings.height)
                child.place = Place(index * self.step[0], index * self.step[1], *size, z_index=child.settings.lift)
                self.fan(child)

    fan = Fan((10, 5))
    tree = Tree(100, 50, layout=fan, font_family=instrument, font_size=10, line_height=1.0)
    tree.render([box(text("abc", key="label"), key="a", width=20, height=20, background="#ff0000"),
                     box(key="b", width=20, height=20)])
    assert tree.bounds("a") == (0, 0, 20, 20)
    assert tree.bounds("b") == (10, 5, 20, 20)
    assert tree.bounds("label") == (0, 0, 18, 10)
    assert tree.hit_test(25, 20) is tree.find("b")
    assert "#ff0000" in tree.paint().transcript()

    tree.render([box(key="b", width=20, height=20)])
    assert tree.bounds("b") == (0, 0, 20, 20)
    assert fan.told == [("mounted", None), ("mounted", "a"), ("mounted", "label"), ("mounted", "b"),
                        ("released", "label"), ("released", "a")]

    # A layout's settings are its own: the box layout's are not this one's, and the refusal says what is.
    assert Fan.settings() == {"width": "float", "height": "float", "lift": "float"}
    with pytest.raises(TypeError, match="'padding' is not something a box declares under Fan: Fan takes height, lift, width\n"):
        tree.render(box(padding=4))

    # A setting named as a declaration of type would never reach its layout, so the tree refuses the layout.
    class Sized(Layout):
        @dataclass(frozen=True)
        class Settings:
            font_size: float = 0.0

    with pytest.raises(TypeError, match="Sized names a setting font_size, which every element already declares"):
        Tree(100, 50, layout=Sized())

    # The nearer of two that overlap is painted last and is the one a point hits.
    tree.render([box(key="near", width=20, height=20, lift=1, background="#00ff00"),
                 box(key="far", width=20, height=20, background="#0000ff")])
    assert tree.hit_test(15, 10) is tree.find("near")
    painted = tree.paint().transcript()
    assert painted.index("#0000ff") < painted.index("#00ff00")


GROUND, RED, GREEN, BLUE, WHITE = (0, 0, 0, 255), (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255), (255, 255, 255, 255)
ROUND = _native.Path.circle(0, 0, 1)


def test_an_elements_shape_is_the_outline_its_painting_and_its_clip_follow():
    # A box forty units a side at (10, 10) whose shape is a circle: its
    # corner at (12, 12) lies in the box and outside the circle.
    tree = Tree(60, 60, background="#000000", padding=10)
    tree.render(box(key="a", width=40, height=40, background="#ff0000", border_width=4, border_color="#00ff00",
                    border_shape=ROUND))
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((30, 30), (17, 30), (12, 30), (30, 12), (12, 12), (47, 47))] == [
        RED, RED, GREEN, GREEN, GROUND, GROUND]
    # A shape is paint: the box stands where it stood, and its outline is a path from its own corner.
    assert tree.bounds("a") == (10, 10, 40, 40)
    assert tree.find("a").outline.bounds() == pytest.approx((0, 0, 40, 40))

    # A shadow is the shape's: cast outward it shows only outside the shape, and cast inward only inside it.
    tree.render(box(width=40, height=40, border_shape=ROUND, box_shadow=[
        Shadow(6, 0, color="#ffffff"), Shadow(6, 0, color="#0000ff", inset=True)]))
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((53, 30), (30, 30), (13, 30), (12, 12))] == [WHITE, GROUND, BLUE, GROUND]

    # What the element holds is cut to the shape where the element cuts off what runs over.
    held = box(width=40, height=40, background="#0000ff")
    tree.render(box(held, width=40, height=40, border_shape=ROUND, overflow="hidden"))
    assert [pixels(tree).pixel(*point) for point in ((30, 30), (12, 12))] == [BLUE, GROUND]
    tree.render(box(held, width=40, height=40, border_shape=ROUND))
    assert pixels(tree).pixel(12, 12) == BLUE

    # Only a box is grown, and only a box has a border of a width a side.
    tree.render(box(width=40, height=40, border_shape=ROUND, box_shadow=Shadow(spread=2)))
    with pytest.raises(ValueError, match="a shadow cast by a shape other than the box takes no spread"):
        tree.paint()
    tree.render(box(width=40, height=40, border_shape=ROUND, border_width=(2, 4), border_color="#00ff00"))
    with pytest.raises(ValueError, match="a border round a shape other than the box is one width on every side"):
        tree.paint()


def test_a_shape_is_a_path_stretched_over_the_box_or_a_function_of_its_size():
    tree = Tree(60, 60, background="#000000", padding=10)
    # A triangle written two units by one covers the half of the box above its falling diagonal.
    tree.render(box(width=40, height=40, background="#ff0000",
                    border_shape=_native.Path.polygon([(3, 7), (5, 7), (3, 8)])))
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((15, 15), (45, 45))] == [RED, GROUND]

    asked = []

    def left_half(width, height):
        asked.append((width, height))
        return _native.Path.rect(0, 0, width / 2, height)

    tree.render(box(width=40, height=20, background="#ff0000", border_shape=left_half))
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((20, 20), (40, 20))] == [RED, GROUND]
    assert set(asked) == {(40, 20)}

    with pytest.raises(TypeError, match="'border_shape' takes a path, which is stretched over the box, or a function"):
        box(border_shape="circle")
    tree.render(box(width=40, height=20, background="#ff0000", border_shape=lambda width, height: (width, height)))
    with pytest.raises(TypeError, match="a shape answers a path for a box's width and height"):
        tree.paint()


def test_an_element_is_painted_by_the_steps_it_states():
    def usual(**stated):
        tree = Tree(60, 60, background="#000000", padding=10, color="#ffffff")
        tree.render(box(text("7"), key="a", width=40, height=40, background="#ff0000", border_width=4,
                        border_color="#00ff00", box_shadow=Shadow(4, 4, color="#0000ff"), **stated))
        return tree

    # An element that states no steps is painted by its box and then what it shows.
    assert bytes(pixels(usual(paint=[paint.box, paint.content])).rgba8()) == bytes(pixels(usual()).rgba8())

    # The steps it states are all that paints it, each over the one before:
    # here the background it declares is not among them.
    order = []

    def mark(graphics, placed):
        order.append(placed.key)
        graphics.no_stroke()
        graphics.fill("#ffffff")
        graphics.rect(0, 0, 6, 6)

    tree = usual(paint=[paint.fill("#0000ff"), paint.fill("#00ff00", ROUND), mark])
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((12, 12), (47, 12), (30, 30))] == [WHITE, BLUE, GREEN]
    assert order == ["a"]

    # A border of a stated width is painted inside the outline and takes no room.
    tree = Tree(60, 60, background="#000000", padding=10)
    tree.render(box(key="a", width=40, height=40, paint=[paint.fill("#ff0000"), paint.border("#00ff00", 4)]))
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((12, 30), (15, 30))] == [GREEN, RED]
    assert tree.find("a").inner == (0, 0, 40, 40)

    # A shadow step places each shadow where it belongs: outside the outline, or inside it.
    tree.render(box(width=40, height=40, paint=[
        paint.shadow(Shadow(6, 0, color="#ffffff"), Shadow(6, 0, color="#0000ff", inset=True), shape=ROUND)]))
    image = pixels(tree)
    assert [image.pixel(*point) for point in ((53, 30), (30, 30), (13, 30))] == [WHITE, GROUND, BLUE]

    # What an element holds is painted over its steps, unless the list says where: a step after that lies over it.
    held = box(width=40, height=40, background="#0000ff")
    tree.render(box(held, key="a", width=40, height=40, paint=[paint.fill("#ff0000"), mark]))
    assert [pixels(tree).pixel(*point) for point in ((12, 12), (30, 30))] == [BLUE, BLUE]
    tree.render(box(held, key="a", width=40, height=40, paint=[paint.fill("#ff0000"), paint.children, mark]))
    assert [pixels(tree).pixel(*point) for point in ((12, 12), (30, 30))] == [WHITE, BLUE]

    with pytest.raises(TypeError, match="'paint' takes a function of a graphics and the placed element, or a list"):
        box(paint="red")
    with pytest.raises(TypeError, match="'shadow' takes a Shadow or a list of them"):
        paint.shadow((0, 4, 8))
    with pytest.raises(ValueError, match="'border_width' takes a width of zero or more, and -1 is below 0"):
        paint.border("#00ff00", -1)


def test_what_an_author_draws_of_an_element_starts_in_its_colour_and_type_whether_a_step_a_canvas_or_a_kind(instrument):
    def drawn(graphics, placed=None):
        graphics.text("ab", 0, 20)
        graphics.rect(0, 30, 10, 10)

    class Drawn(Kind):
        name = "drawn"

        def paint(self, graphics, placed):
            drawn(graphics)

    kind, size = Drawn(), dict(width=80, height=60)
    ways = {"canvas": lambda: canvas(drawn, **size), "step": lambda: box(paint=drawn, **size),
            "steps": lambda: box(paint=[lambda graphics, placed: graphics.fill("#ffffff"), drawn], **size),
            "layer": lambda: box(paint=paint.layer(drawn), **size),
            "text": lambda: text("", paint=[paint.box, drawn], **size),
            "kind": lambda: Element(kind, **size), "kind's step": lambda: Element(kind, paint=paint.content, **size)}
    kept = Tree(80, 60, font_family=instrument)
    for ink, size_of_type in (("#2040ff", 18), ("#e0a020", 9)):
        shown = {}
        for name, way in ways.items():
            afresh = Tree(80, 60, font_family=instrument)
            for tree in (kept, afresh):
                tree.render(box(way(), color=ink, font_size=size_of_type))
            shown[name] = bytes(pixels(kept).rgba8())
            assert shown[name] == bytes(pixels(afresh).rgba8()), name
        assert len(set(shown.values())) == 1, [name for name in shown if shown[name] != shown["canvas"]]


def test_a_layer_of_steps_is_painted_apart_and_laid_down_as_one_blended_faded_or_cut():
    red, green = paint.fill("#ff0000"), paint.fill("#00ff00")
    whole = Path.rect(0, 0, 40, 40)

    def painted(*steps, held=(), at=(20, 20), **declared):
        tree = Tree(40, 40)
        tree.render(box(*held, width=40, height=40, paint=list(steps), **declared))
        return pixels(tree).pixel(*at)

    assert painted(red, paint.layer(green, blend_mode="screen")) == (255, 255, 0, 255)
    # Steps in one layer do not show through each other, and what one sets is not the next one's.
    assert painted(paint.layer(red, green, opacity=0.5)) == painted(paint.layer(green, opacity=0.5))
    assert painted(paint.layer(lambda graphics, placed: graphics.no_fill(),
                               lambda graphics, placed: graphics.rect(0, 0, 40, 40)),
                   color="#0000ff") == (0, 0, 255, 255)

    # Cut to the element's own outline whatever the step's shape is, or to a shape in its box.
    square = paint.fill("#ff0000", lambda width, height: whole)
    for clip, declared in ((True, dict(border_radius=20)), (True, dict(border_shape=ROUND)), (ROUND, {})):
        cut = paint.layer(square, clip=clip)
        assert (painted(cut, at=(2, 2), **declared), painted(cut, **declared)) == ((0, 0, 0, 0), (255, 0, 0, 255))
    assert painted(paint.layer(square), at=(2, 2), border_radius=20) == (255, 0, 0, 255)

    # What the element holds, painted in a layer, is not painted again after it, nor are its strokes.
    held = [box(width=40, height=40, background="#0000ff")]
    assert painted(red, paint.layer(paint.children, opacity=0.0), held=held) == (255, 0, 0, 255)
    assert painted(red, paint.layer(paint.layer(paint.strokes), opacity=0.0), at=(1, 20), stroke="#0000ff",
                   stroke_width=8) == (255, 0, 0, 255)
    for wrong in (lambda: paint.layer("red"), lambda: paint.layer(red, clip="outline"),
                  lambda: paint.layer(red, blend_mode="overly")):
        with pytest.raises((TypeError, ValueError), match="a layer holds steps|'clip' takes|'overly'"):
            wrong()


def test_a_bevel_lights_the_edge_of_an_outline_toward_the_light_and_shades_the_one_away_from_it():
    def edges(**declared):
        """The left, top, right and bottom edge of a grey box, and its middle."""
        tree = Tree(40, 40)
        tree.render(box(width=40, height=40, **declared))
        picture = pixels(tree)
        return [picture.pixel(x, y)[0] for x, y in ((0, 20), (20, 0), (39, 20), (20, 39), (20, 20))]

    left, top, right, bottom, middle = edges(paint=[paint.fill("#808080"), paint.bevel()])
    assert left == top > middle == 128 > right == bottom
    turned = edges(paint=[paint.fill("#808080"), paint.bevel(azimuth=0, depth=2, size=0, highlight="#fff", shadow="#000")])
    assert turned == [0, 128, 255, 128, 128]
    # It is two shadows an element may declare, and follows a shape it is handed.
    assert edges(paint=[paint.fill("#808080"), paint.bevel(depth=3, size=4, azimuth="90deg")]) == edges(
        background="#808080", box_shadow=[Shadow(0, 3, 4, color="#00000080", inset=True),
                                    Shadow(0, -3, 4, color="#ffffffb3", inset=True)])
    inner = lambda width, height: Path.rect(10, 10, 20, 20)
    assert edges(paint=[paint.fill("#808080"), paint.bevel(shape=inner)]) == [128] * 5
    with pytest.raises(ValueError, match="'azimuth'"):
        paint.bevel(azimuth="sideways")


def test_a_length_is_a_number_of_units_or_text_that_names_px_pt_em_or_rem():
    # An element of size 10 in a root of size 20: an em is 10, a rem 20, and a point 96/72 of a unit.
    widths = {30: 30, "30px": 30, "30pt": 40, "1.5em": 15, "0.75rem": 15, " 2e1px ": 20}
    tree = Tree(200, 100, font_size=20, align_items="start")
    tree.render([box(key=str(given), width=given, height=1, font_size=10) for given in widths])
    assert {given: tree.bounds(str(given))[2] for given in widths} == widths

    # A number is any that Python reads as one: numpy's, or a fraction.
    for number in (numpy.int64(12), numpy.float32(12), Fraction(12)):
        tree = Tree(200, 100, font_size=number, align_items="start")
        tree.render(text(span("a", font_size=number, word_spacing=number), key="a", font_size=number,
                         letter_spacing=number,
                         word_spacing=number, line_height=numpy.float32(1), border_radius=number, blur=number,
                         translate_x=number, box_shadow=Shadow(number, number)))
        placed = tree.find("a")
        assert (placed.inherited["font_size"], placed.own["border_radius"], placed.own["translate_x"]) == \
            (12, 12, (12, False))

    # A tree that states no size has a root of 16.
    tree = Tree(200, 100, align_items="start")
    tree.render(box(key="a", width="1rem", height="1em"))
    assert tree.bounds("a")[2:] == (16, 16)


def test_in_size_an_em_is_times_the_size_it_is_in_and_in_the_roots_own_size_times_16(instrument):
    sizes = {"2em": 20, "2rem": 32, 15: 15, "15pt": 20}
    tree = Tree(300, 100, font_family=instrument, line_height=1.0, align_items="start")
    tree.render(box((text("abcde", key=str(given), font_size=given) for given in sizes), font_size=10,
                    align_items="start"))
    assert {given: tree.find(str(given)).inherited["font_size"] for given in sizes} == sizes
    # Text is measured in the size it resolved to: five letters of 0.6 em, a line of one em.
    assert [tree.bounds(str(given))[2:] for given in sizes] == [(3 * size, size) for size in sizes.values()]

    roots = {"1.5em": 24, "1.5rem": 24, "12pt": 16}
    for given, size in roots.items():
        tree = Tree(100, 100, font_size=given, padding="1rem")
        tree.render(box(key="a", width="1rem", height="1em"))
        assert (tree.root.inherited["font_size"], tree.bounds("a")) == (size, (size, size, size, size))


def test_every_declaration_that_takes_a_length_takes_them():
    # An element of size 10 in a root of size 20: an em is 10, a rem 20, and six points are 8.
    tree = Tree(400, 200, font_size=20)

    def placed(**declared):
        tree.render(box(key="it", **{"font_size": 10, **declared}))
        return tree.find("it")

    settings = {
        ("padding", "0.5rem 1.5em"): "10px 15px",
        ("padding", ("0.5rem", 24)): "10px 24px",
        ("margin_left", "-1em"): "-10px",
        ("width", "6pt"): "8px",
        ("grid_template_columns", "1fr 2em"): "1fr 20px",
        ("grid_template_columns", "repeat(2, 10em)"): "repeat(2, 100px)",
        ("grid_template_columns", "minmax(4rem, 1fr)"): "minmax(80px, 1fr)",
    }
    assert {(name, value): getattr(placed(**{name: value}).settings, name) for name, value in settings} == settings

    own = {
        ("border_radius", "0.5em"): 5.0,
        ("border_radius", ("1em", "6pt", 0)): (10.0, 8.0, 0.0, 8.0),
        ("blur", "0.1rem"): 2.0,
        ("translate_x", "1em"): (10.0, False),
        ("translate_y", "6pt"): (8.0, False),
        ("transform_origin", ("1em", "50%")): ((10.0, False), (0.5, True)),
        ("box_shadow", Shadow("1em", "1rem", "6pt", "-0.5em")): (Shadow(10, 20, 8, -5),),
    }
    assert {(name, value): placed(**{name: value}).own[name] for name, value in own} == own

    inherited = {
        # In ``font_size`` itself an em is times the size the element is in, the root's.
        ("font_size", "1.5em"): 30.0,
        ("letter_spacing", "6pt"): 8.0,
        ("word_spacing", "0.5rem"): 10.0,
        ("text_shadow", Shadow("1em", "0.1rem")): (Shadow(10, 2),),
    }
    assert {(name, value): placed(**{name: value}).inherited[name] for name, value in inherited} == inherited

    # On a span in a text of size 10, whose own size an em of its spacing is times.
    spanned = {
        ("font_size", "1.5em"): 15.0,
        ("font_size", "1rem"): 20.0,
        ("font_size", "12pt"): 16.0,
        ("letter_spacing", "0.5em"): 5.0,
        ("letter_spacing", "6pt"): 8.0,
        ("word_spacing", "1em"): 10.0,
        ("word_spacing", "0.5rem"): 10.0,
        ("word_spacing", "3pt"): 4.0,
    }

    def shows(name, value):
        tree.render(text("a", span("b", **{name: value}), key="it", font_size=10))
        return tree.find("it").shows.parts[1].style[name]

    assert {(name, value): shows(name, value) for name, value in spanned} == spanned

    # The settings a kind starts its elements from, read as the element's own are.
    class Started(Kind):
        name = "started"
        layout = {"width": "2em", "height": "6pt", "padding": "0.5rem 1em"}

    tree.render(Element(Started(), key="it", font_size=10))
    started = tree.find("it").settings
    assert (started.width, started.height, started.padding) == ("20px", "8px", "10px 10px")


def test_a_percentage_is_taken_in_box_properties_transforms_and_a_gradients_at_and_stops_and_nowhere_else():
    tree = Tree(200, 100)
    tree.render(box(key="a", width="50%", height=10, translate_x="50%", transform_origin=("0%", "100%")))
    assert boxed(tree.find("a")) == (0, 0, 100, 10) and tree.find("a").transform == Transform.translate(50, 0)
    laid = radial_gradient(("#000000", "20%"), "#ffffff", at=("25%", "75%"))
    assert (laid.stops[0][1], laid.at) == (0.2, ((0.25, True), (0.75, True)))

    refused = {
        lambda: box(font_size="50%"): "'50%' is not a length for 'font_size'",
        lambda: box(letter_spacing="10%"): "'10%' is not a length for 'letter_spacing'",
        lambda: box(word_spacing="10%"): "'10%' is not a length for 'word_spacing'",
        lambda: box(blur="5%"): "'5%' is not a length for 'blur'",
        lambda: span("a", font_size="50%"): "'50%' is not a length for 'font_size'",
        lambda: Shadow("10%"): "a shadow's x is a length",
    }
    for call, sentence in refused.items():
        with pytest.raises((TypeError, ValueError), match=sentence):
            call()


def test_when_the_size_an_em_or_rem_is_times_changes_every_length_from_it_changes(instrument):
    tree = Tree(300, 100, font_family=instrument, line_height=1.0, align_items="start")

    def described(size):
        return box(box(key="inner", width="2em", height="1rem", border_radius="0.5em"),
                   text("ab", key="label", font_size="1.5em"), key="outer", font_size=size, align_items="start")

    def lengths():
        inner, label = tree.find("inner"), tree.find("label")
        return (inner.place[2:4], inner.own["border_radius"], label.place[2:4])

    tree.render(described(10))
    inner = tree.find("inner")
    assert lengths() == ((20, 16), 5.0, (18, 15))
    # By a new description of the element round them.
    tree.render(described(20))
    assert tree.find("inner") is inner and lengths() == ((40, 16), 10.0, (36, 30))
    # By stating the size anew on what is mounted.
    tree.find("outer").set(font_size=40)
    assert lengths() == ((80, 16), 20.0, (72, 60))
    # By stating the root's size anew, which a rem is times; a new description restates the root as the tree has it.
    tree.root.set(font_size=32)
    assert lengths() == ((80, 32), 20.0, (72, 60))
    tree.render(described(40))
    assert lengths() == ((80, 16), 20.0, (72, 60))


def test_a_paint_or_type_declaration_a_span_or_a_shadow_given_what_is_not_a_length_is_refused_where_written():
    refused = {
        lambda: text("a", font_size="big"): "'big' is not a length for 'font_size'",
        lambda: box(letter_spacing=True): "'letter_spacing' takes a length",
        lambda: box(word_spacing="1ex"): "'1ex' is not a length for 'word_spacing'",
        lambda: box(blur="soft"): "'soft' is not a length for 'blur'",
        lambda: box(translate_y="2vh"): "'2vh' is not a length for 'translate_y'",
        lambda: span("a", font_size="big"): "'big' is not a length for 'font_size'",
        lambda: Shadow(blur="soft"): "a shadow's blur is a length",
        lambda: Tree(100, 100, font_size="big"): "'big' is not a length for 'font_size'",
        # Where no type is, an em or a rem has nothing to be times.
        lambda: radial_gradient("#000000", "#ffffff", at=("1em", "50%")): "'1em' is not a length for 'at'",
        lambda: paint.shadow(Shadow("1em")): "a shadow a step paints is in units",
    }
    for call, sentence in refused.items():
        with pytest.raises((TypeError, ValueError), match=sentence):
            call()


def test_a_layout_setting_the_layout_cannot_take_is_refused_when_the_tree_is_rendered():
    refusals = {
        ("width", "1em wide"): "'16px wide' is not a value of 'width', which is '1em wide' with its lengths in px",
        ("padding", "1ex"): "'1ex' is not a value of 'padding'",
        ("padding", "1e400em"): "'padding' takes numbers no further than 16777216 from zero, not '1e400em'",
        ("width", "1e400pt"): "'width' takes numbers no further than 16777216 from zero, not '1e400pt'",
    }
    for (name, value), sentence in refusals.items():
        written = box(**{name: value})
        with pytest.raises(ValueError, match=f"on a box under BoxLayout: {re.escape(sentence)}"):
            Tree(100, 100).render(box(written))
    # A part of a tuple is a number or text, never another tuple.
    with pytest.raises(TypeError, match=re.escape("'padding' takes a number or CSS text, not (1, 2)")):
        Tree(100, 100).render(box(padding=(8, (1, 2))))


def test_every_number_an_element_declares_out_of_its_range_is_refused_when_written_or_rendered_naming_it():
    nan, inf = math.nan, math.inf
    refused = [
        # Type: a size is zero or more, a weight from 1 to 1000, a width of the face and a line height zero or more.
        (lambda: text("a", font_size=-16), "font_size"), (lambda: text("a", font_size=nan), "font_size"),
        (lambda: text("a", font_size="1e400em"), "font_size"), (lambda: Tree(100, 100, font_size="-1em"), "font_size"),
        (lambda: text("a", letter_spacing=nan), "letter_spacing"), (lambda: text("a", word_spacing=inf), "word_spacing"),
        (lambda: text("a", line_height=-1), "line_height"), (lambda: text("a", line_height=nan), "line_height"),
        (lambda: text("a", font_weight=0), "font_weight"), (lambda: text("a", font_weight=nan), "font_weight"),
        (lambda: text("a", font_weight=1001), "font_weight"), (lambda: text("a", font_stretch=-1), "font_stretch"),
        (lambda: span("a", font_size=-1), "font_size"), (lambda: span("a", font_weight=2000), "font_weight"),
        # Layout: padding, borders, gaps and sizes are zero or more, an aspect ratio above zero, and every length
        # within what layout's single precision holds.
        (lambda: box(padding=-10), "padding"), (lambda: box(padding="-10px"), "padding"),
        (lambda: box(padding=(1, "-1em")), "padding"), (lambda: box(gap=-10), "gap"),
        (lambda: box(border_width=-3), "border_width"), (lambda: box(width=-5), "width"),
        (lambda: box(padding=1e40), "padding"), (lambda: box(width=1e40), "width"),
        (lambda: box(width="1e400px"), "width"), (lambda: box(width=nan), "width"),
        (lambda: box(aspect_ratio=0), "aspect_ratio"), (lambda: box(aspect_ratio=-1), "aspect_ratio"),
        (lambda: box(flex_grow=-1), "flex_grow"), (lambda: box(z_index=nan), "z_index"),
        (lambda: box(grid_template_columns="repeat(2, -10px)"), "grid_template_columns"),
        (lambda: box(layout=BoxLayout.Settings(min_height=-1)), "min_height"),
        # Paint: a blur is zero or more, and every number is finite and within the same reach.
        (lambda: box(opacity=nan), "opacity"), (lambda: box(blur=inf), "blur"), (lambda: box(blur=1e30), "blur"),
        (lambda: box(rotate=inf), "rotate"), (lambda: box(rotate="infdeg"), "rotate"), (lambda: box(scale=nan), "scale"),
        (lambda: box(translate_x=inf), "translate_x"), (lambda: box(translate_x="nan%"), "translate_x"),
        (lambda: box(border_radius=inf), "border_radius"), (lambda: box(border_radius=(1, nan)), "border_radius"),
        (lambda: box(transform_origin=(nan, 0)), "transform_origin"),
        (lambda: Shadow(nan, 0, 2), "x"), (lambda: Shadow(0, 0, 2, inf), "spread"),
        (lambda: linear_gradient(("#f00", nan), "#00f"), "a stop"), (lambda: linear_gradient(nan, "#f00", "#00f"),
                                                                   "linear_gradient"),
        (lambda: conic_gradient("#f00", "#00f", start=inf), "start"),
        (lambda: box(classes="a", stylesheet=[rule(".a", padding=-1)]), "padding"),
        (lambda: rule(".a", font_size=-1), "font_size"),
    ]
    for make, name in refused:
        # Refused when written or when rendered, never later: laying out and painting see only numbers in range.
        with pytest.raises(ValueError, match=re.escape(name)):
            Tree(100, 100).render(box(make()))

    # However far an integer or a fraction is written, it is out of range, not other than a number.
    beyond = "takes numbers no further than 16777216 from zero"
    signed = ("z_index", "rotate", "translate_x", "letter_spacing")
    for far in (10 ** 400, -10 ** 400, Fraction(10 ** 400)):
        for name in signed if far < 0 else ("width", "padding", "font_size", "opacity", "border_radius", "blur",
                                            "font_weight") + signed:
            with pytest.raises(ValueError, match=f"'{name}' {beyond}"):
                Tree(100, 100).render(box(**{name: far}))
            with pytest.raises(ValueError, match=f"'{name}' {beyond}"):
                Tree(100, 100).render(box(classes="a", stylesheet=[rule(".a", **{name: far})]))
            tree = Tree(100, 100)
            tree.render(box(key="a"))
            with pytest.raises(ValueError, match=f"'{name}' {beyond}"):
                tree.find("a").set(**{name: far})
        with pytest.raises(ValueError, match=f"'x' {beyond}"):
            Shadow(far)
        with pytest.raises(ValueError, match=f"'a stop' {beyond}"):
            linear_gradient(("#f00", far), "#00f")

    # What CSS clamps is clamped: an opacity is read from 0 to 1.
    tree = Tree(100, 100)
    tree.render([box(key="over", opacity=10), box(key="under", opacity=-1)])
    assert (tree.find("over").own["opacity"], tree.find("under").own["opacity"]) == (1.0, 0.0)


def test_every_number_declaration_takes_what_python_reads_as_a_number_but_a_truth_value():
    from decimal import Decimal

    declared = {"width": 12, "padding": 12, "flex_grow": 12, "z_index": 12, "rotate": 12, "scale": 12, "opacity": 1,
                "font_size": 12, "blur": 12, "line_height": 12, "font_weight": 500, "font_stretch": 2,
                "letter_spacing": 12}
    read = {"width": "12px", "padding": "12px", "flex_grow": "12", "z_index": "12", "rotate": 12.0, "scale": 12.0,
            "opacity": 1.0, "font_size": 12.0, "blur": 12.0, "line_height": 12.0, "font_weight": 500.0,
            "font_stretch": 2.0, "letter_spacing": 12.0}

    def placed(**given):
        tree = Tree(100, 100)
        tree.render(box(key="a", **given))
        found = tree.find("a")
        return {name: getattr(found.settings, name) if name in LAYOUT else found.own.get(name, found.inherited.get(name))
                for name in given}

    for kind in (numpy.float32, numpy.int64, numpy.float64, Fraction, Decimal, float):
        given = {name: kind(str(value)) if kind in (Fraction, Decimal) else kind(value) for name, value in declared.items()}
        assert placed(**given) == read, kind
    for name in declared:
        for truth in (True, numpy.bool_(True), numpy.bool_(False)):
            with pytest.raises(TypeError, match=f"'{name}' takes"):
                Tree(100, 100).render(box(**{name: truth}))
    # A stop's place and a direction are numbers too.
    assert linear_gradient(numpy.float32(0.5), ("#f00", Fraction(1, 4)),
                           "#00f") == linear_gradient(0.5, ("#f00", 0.25), "#00f")

    # A setting written as numpy's number and then otherwise is read again each time, as Python's is.
    tree = Tree(100, 100)
    for padding in (numpy.float32(4), (4, 8), "2px 6px", numpy.int64(3), [1, 2], 5):
        tree.render(box(box(key="card", padding=padding, margin=padding)))
        expected = Tree(100, 100)
        expected.render(box(box(key="card", padding=padding, margin=padding)))
        assert tree.find("card").padding == expected.find("card").padding, padding
        assert tree.bounds("card") == expected.bounds("card"), padding


def test_a_measured_size_that_is_not_a_finite_number_is_refused_naming_the_kind_and_one_below_zero_is_none():
    class Block(Kind):
        name = "block"
        measured = True

        def depends(self, placed):
            return placed.element.content

        def measure(self, placed, known_width, known_height, width, height):
            return placed.element.content

    block = Block()
    tree = Tree(100, 100, align_items="start")
    tree.render(Element(block, content=(-10.0, 5.0), key="a"))
    assert tree.bounds("a") == (0, 0, 0, 5)
    tree.render(Element(block, content=(math.nan, 5.0), key="a"))
    with pytest.raises(ValueError, match="a block measured its content as \\(nan, 5.0\\)"):
        tree.lay_out()


def test_an_animated_length_is_read_once_a_frame_and_what_the_box_layout_keeps_of_values_is_bounded():
    tree = Tree(400, 100, align_items="start")
    layout = tree.layout
    told = []

    class Told:
        """The layout's boxes, with every value given to one told."""

        def __init__(self, boxes):
            self.boxes = boxes

        def __getattr__(self, name):
            return getattr(self.boxes, name)

        def set(self, handle, name, value):
            told.append((name, value))
            return self.boxes.set(handle, name, value)

        def give(self, styles):
            told.extend(each for handles, declared in styles for each in declared * len(handles))
            return self.boxes.give(styles)

    layout._boxes = Told(layout._boxes)
    frames = 3000
    for frame in range(frames):
        tree.render(box(key="a", width=frame / 10, height=f"{frame / 1000}em",
                        grid_template_columns=f"repeat(2, {frame}px)", display="grid"))
        tree.lay_out()
    last = tree.find("a").settings
    assert (last.width, last.height) == (f"{(frames - 1) / 10:g}px", f"{16 * (frames - 1) / 1000:g}px")
    # A length is given to the layout once a frame, by the box it is given to, whether written as a number or in ems.
    assert sum(name == "width" for name, _ in told) == frames + frames   # the element's own, and the surface's
    assert sum(name == "height" for name, _ in told) == frames + frames
    # CSS text is tried once before it is given, and what the layout keeps of the text it tried stays bounded.
    assert sum(name == "grid-template-columns" for name, _ in told) == 2 * frames
    assert len(layout._accepted) <= layout._accepted.bound


def test_a_layout_of_a_sketchs_own_is_given_its_settings_as_written():
    sizes = []

    class Strip(Layout):
        @dataclass(frozen=True)
        class Settings:
            reach: object = 10.0
            caption: str = ""

        def read(self, element, em=16.0, rem=16.0):
            sizes.append((em, rem))
            return super().read(element, em, rem)

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)

    tree = Tree(100, 100, layout=Strip(), font_size=10)
    tree.render(box(key="a", reach="2em", caption="set in 12pt type, 2em wide", font_size=20))
    assert vars(tree.find("a").settings) == {"reach": "2em", "caption": "set in 12pt type, 2em wide"}
    # It is told the sizes an em and a rem there are times: the element's own type and the root's.
    assert sizes[-1] == (20, 10)

    # What a kind starts its elements from lies beneath what a rule and the element state, as under the box layout.
    class Started(Kind):
        name = "started"
        layout = {"reach": 20.0}

    started = Started()
    tree = Tree(100, 100, layout=Strip(), stylesheet=[rule(".far", reach=40.0)])
    tree.render([Element(started, key="own", reach=60.0), Element(started, key="ruled", classes="far"),
                 Element(started, key="unstated")])
    assert [tree.find(key).settings.reach for key in ("own", "ruled", "unstated")] == [60.0, 40.0, 20.0]


def test_the_surface_is_the_trees_width_by_height_at_its_corner_whatever_it_or_a_rule_states():
    stated = [dict(margin=20), dict(position="absolute", left=30, top=5), dict(max_width=50), dict(min_width=400),
              dict(stylesheet=[rule(":root", width=10, height=10)]), dict(inset=7, position="relative"),
              dict(padding=10, box_sizing="content-box"),
              dict(stylesheet=[rule("*", margin=8)]), dict(stylesheet=[rule(":root", margin_left=8, max_height=5)])]
    for declared in stated:
        tree = Tree(200, 100, **declared)
        tree.render(box(key="a", flex_grow=1))
        assert boxed(tree.root) == (0, 0, 200, 100), declared
    # What it states of its own room stands: the padding still holds what it holds in.
    tree = Tree(200, 100, padding=10)
    tree.render(box(key="a", flex_grow=1))
    assert tree.bounds("a") == (10, 10, 180, 80)


def test_a_placed_element_holds_its_declarations_as_the_tree_made_them_every_length_in_units():
    tree = Tree(200, 100, font_size=20)
    tree.render([box(key="relative", width="1rem", height=10, font_size=10, translate_x="1em", background="#ff0000"),
                 box(key="plain", width=20, height=10, translate_x=10, background="#ff0000")])
    relative, plain = tree.find("relative"), tree.find("plain")
    # The element is the description as it was written.
    assert relative.element.own == {"translate_x": ("1em", False), "background": "#ff0000"}
    assert relative.element.settings == {"width": "1rem", "height": 10}
    assert (relative.own, relative.settings.width) == ({"translate_x": (10.0, False), "background": "#ff0000"}, "20px")
    # An element that states no em or rem is placed with its own declarations, not a copy of them.
    assert plain.own is plain.element._own
    assert relative.transform == plain.transform == Transform.translate(10, 0)

    # What is painted is the same whichever way a length was written.
    def painted(**declared):
        return Tree(100, 100, font_size=20).picture(box(**declared)).transcript()

    assert painted(width="2.5rem", height="30pt", font_size=10, background="#ffffff", border_radius="1em",
                   blur="0.1rem", box_shadow=Shadow("0.5em", "6pt", "1em")) == \
        painted(width=50, height=40, font_size=10, background="#ffffff", border_radius=10, blur=2,
                box_shadow=Shadow(5, 8, 10))


def test_every_element_takes_classes_in_one_text_or_a_list_and_two_that_differ_only_in_classes_are_not_equal():
    written = [
        ("title", {"title"}),
        ("  title   lit ", {"title", "lit"}),
        (("title", "lit"), {"title", "lit"}),
        (["card-header", "_x", "-y"], {"card-header", "_x", "-y"}),
        ((name for name in ("a", "b")), {"a", "b"}),
        (None, set()),
        ("", set()),
    ]
    assert [box(classes=given).classes for given, _ in written] == [names for _, names in written]
    source = Graphics(2, 2)
    makers = [box, row, grid, lambda **declared: text("a", **declared), lambda **declared: canvas(print, **declared),
              lambda **declared: image(source, **declared)]
    for make in makers:
        assert make(classes="a b").classes == {"a", "b"}
        assert make(classes="a b") == make(classes=["b", "a"])
        assert make(classes="a") != make(classes="b") != make()
    refused = {"1x": "'1x' is not a class name", ("a b",): "'a b' is not a class name", (3,): "3 is not a class name",
               5: "'classes' takes names in one text"}
    for given, sentence in refused.items():
        with pytest.raises((TypeError, ValueError), match=sentence):
            box(classes=given)


def test_every_inherited_declaration_is_refused_where_it_is_written_naming_itself():
    wrong = {
        "font_family": (123, "'font_family' takes the name of a font family"),
        "font_style": ("oblique 100deg", "'font_style' takes whether the letters are upright, a face's italic or leant "
                       "over: 'oblique 100deg' is not a 'font_style': use normal, italic, oblique"),
        "font_synthesis": ("position", "'font_synthesis' takes what is made up of a face its family lacks: 'position' is"),
        "font_variant_position": ("up", "'font_variant_position' takes whether the forms of an index or an exponent are"),
        "font_variant_caps": ("small", "'font_variant_caps' takes which of a face's capitals are set: 'small' is not"),
        "font_variant_numeric": ("old", "'font_variant_numeric' takes which of a face's figures are set: 'old' is not"),
        "font_variant_ligatures": ("all", "'font_variant_ligatures' takes which letters are drawn as one: 'all' is not"),
        "font_variant_east_asian": ("jis", "'font_variant_east_asian' takes which forms of Han characters are set: 'jis'"),
        "font_variant_emoji": ("sign", "'font_variant_emoji' takes whether a sign that is an emoji too is drawn as one"),
        "text_transform": ("upper", "'text_transform' takes which letters the text is set in instead of those it is"),
        "horizontal_scale": ("90%", "'horizontal_scale' takes a multiple of the width the letters have, a number such as"),
        "text_decoration_line": ("blink", "'text_decoration_line' takes which lines are drawn with the letters: 'blink' is"),
        "text_decoration_style": ("wave", "'text_decoration_style' takes how the lines with the letters are drawn: 'wave'"),
        "text_decoration_color": ("nope", "'text_decoration_color' takes a colour, or 'currentcolor', not 'nope'"),
        "text_decoration_thickness": (-1, "'text_decoration_thickness' takes a length of zero or more, a percentage"),
        "text_underline_offset": ("far", "'text_underline_offset' takes a length, a percentage of the size of the type or"),
        "text_underline_position": ("above", "'text_underline_position' takes where an underline is put: 'above' is not"),
        "text_decoration_skip_ink": ("some", "'text_decoration_skip_ink' takes whether lines are broken for the letters"),
        "ruby_position": ("right", "'ruby_position' takes which side of its base what is set beside it is on: 'right' is"),
        "ruby_align": ("end", "'ruby_align' takes how the narrower of a base and what is set beside it stands: 'end' is"),
        "ruby_overhang": ("kana", "'ruby_overhang' takes what an annotation wider than its base stands over: 'kana' is"),
        "text_emphasis_style": ("star", "'text_emphasis_style' takes the mark beside each character: 'star' is not"),
        "text_emphasis_color": ("nope", "'text_emphasis_color' takes a colour, or 'currentcolor', not 'nope'"),
        "text_emphasis_position": ("left", "'text_emphasis_position' takes which side of the text its marks are on: "
                                           "'left' is not a 'text_emphasis_position': use over or under"),
        "initial_letter_wrap": ("last", "'initial_letter_wrap' takes which lines beside an initial go by its shape: 'last'"),
        "font_variation_settings": (3, "'font_variation_settings' takes CSS's settings as text"),
        "font_feature_settings": (["tnum"], "'font_feature_settings' takes CSS's settings as text"),
        "text_align": ("middle", "'text_align' takes one of start, center, end, left, right, justify, not 'middle'"),
        "font_weight": ("heavy", "'font_weight' takes a weight"),
        "color": ("nope", "'color' takes a colour"),
        "font_size": ("big", "'big' is not a length for 'font_size'"),
        "line_height": ("tall", "'line_height' takes a multiple of the size, a number such as 1.2, a length as text"),
        "font_stretch": ("wide", "'font_stretch' takes a multiple"),
        "letter_spacing": ("wide", "'wide' is not a length for 'letter_spacing'"),
        "word_spacing": ("wide", "'wide' is not a length for 'word_spacing'"),
        "text_shadow": ("soft", "'text_shadow' takes a Shadow"),
        "text_stroke": ("red", "'text_stroke' takes a width and a colour, such as '2px #000000'"),
        "paint_order": ("under", "'paint_order' takes 'normal', 'fill' or 'stroke', whichever is painted first"),
        "image_rendering": ("crisp", "'image_rendering' takes"),
        "pointer_events": ("all", "'pointer_events' takes"),
        "variables": ("accent", "'variables' takes a dictionary of names and their values"),
        "font_optical_sizing": ("no", "'font_optical_sizing' takes whether a face made for several sizes is set in the "
                                      "drawing for its size: 'no' is not a way to size a face optically"),
        "font_kerning": (False, "'font_kerning' takes how letters are kerned as text, such as 'normal', not False"),
        "font_smooth": ("no", "'font_smooth' takes whether the edges of letters are smoothed: 'no' is not a way"),
        "text_spacing_trim": ("trim", "'text_spacing_trim' takes where full-width marks give up their blank halves: "
                                      "'trim' is not"),
        "text_autospace": ("punctuation", "'text_autospace' takes beside what a Han character is given room: "
                                          "'punctuation' is not a 'text_autospace': use normal, no-autospace"),
        "text_autospace_size": (-1, "'text_autospace_size' takes a share of the width of a Han character"),
        "mojikumi": (["ab"], "'mojikumi' takes a dictionary of the room between two kinds of character, in ems"),
        "hanging_marks": ({"a": 2}, "'hanging_marks': 'hanging_marks' takes how much of the width of 'a' stands past"),
        "lang": ("??", "'lang' takes a language's tag: '??' is not the tag of a language"),
        "line_break": ("never", "'line_break' takes how strictly the rules of where a line may break are kept: 'never'"),
        "no_line_start": (3, "'no_line_start' takes the characters no line starts with as text"),
        "no_line_end": (["a"], "'no_line_end' takes the characters no line ends with as text"),
        "hanging_punctuation": ("some", "'hanging_punctuation' takes which marks hang past the edges of the lines: "
                                        "'some' does not say which"),
        "line_margin": ((1, -2), "'line_margin' takes a length of zero or more, or two, before every line and after it"),
        "text_orientation": ("up", "'text_orientation' takes how the characters of a column stand: 'up' is not a way"),
        "text_align_last": ("middle", "'text_align_last' takes where the last line of a paragraph sits: 'middle' is not"),
        "text_justify": ("letters", "'text_justify' takes where a justified line opens: 'letters' is not a way"),
        "text_box_edge": ("cap", "'text_box_edge' takes what of the letters a text is cut back to: 'cap' does not say"),
        "text_combine_upright": ("digits 5", "'text_combine_upright' takes what is set across a column in the room of "
                                             "one character: 'digits 5' does not say"),
        "word_break": ("break-word", "'word_break' takes where a word may be broken: 'break-word' is not a 'word_break': "
                                     "use normal, break-all or keep-all"),
        "overflow_wrap": ("break", "'overflow_wrap' takes whether a word too long for its line is broken: 'break' is not"),
        "text_wrap_mode": ("balance", "'text_wrap_mode' takes whether lines break to fit their room: 'balance' is not a "
                                      "'text_wrap_mode': use wrap or nowrap"),
        "white_space_collapse": ("pre", "'white_space_collapse' takes what is left of the white space a text is written "
                                        "with: 'pre' is not a 'white_space_collapse': use collapse, preserve"),
        "tab_size": ("4", "'tab_size' takes a number of spaces, such as 4, or a length as text, such as '32px' or '2em', "
                          "not '4'"),
        "hyphenate_character": (0x2010, "'hyphenate_character' takes what a line ends in that breaks a word as text"),
        "hyphenate_limit_chars": ("5 two", "'hyphenate_limit_chars': '5 two' is not how many characters a word that is "
                                           "broken has: use one to three whole numbers"),
        "hyphenate_limit_lines": (-1, "'hyphenate_limit_lines': '-1' is not how many lines on end may break a word: use a "
                                      "whole number of 0 or more, or 'no-limit'"),
        "hyphenate_limit_zone": ("-8%", "'hyphenate_limit_zone' takes a length of zero or more or a percentage of the "
                                        "line: '-8%' is not how much of a line may be left empty"),
        "direction": ("auto", "'direction' takes which way a text reads: 'auto' is not a way a text reads: use ltr or rtl"),
        "text_indent": ("8%", "'8%' is not a length for 'text_indent'"),
        "last_line_indent": ("2px hanging", "'2px hanging' is not a length for 'last_line_indent'"),
        "tab_stops": ([(40, "middle")], "'tab_stops': 'middle' is not what of a text stands at a tab stop: use left, "
                                        "center, right, or decimal"),
        "line_height_step": (-4, "'line_height_step' takes a length of zero or more, not -4"),
        "justification_limits": ({"word_spacing": (1.2, 1.5)}, "'justification_limits': the word_spacing of justification "
                                 "limits is a least from 0 to 1 and a most of 1 or more, not (1.2, 1.5)"),
    }
    assert wrong.keys() == style.INHERITED
    for name, (value, sentence) in wrong.items():
        writers = [(lambda: text("a", **{name: value}), ""), (lambda: box(**{name: value}), ""),
                   (lambda: rule(".x", **{name: value}), "in the rule '.x': ")]
        if name in SPAN_STATES:
            writers.append((lambda: span("a", **{name: value}), "a span's " if name == "color" else ""))
        for write, prefix in writers:
            with pytest.raises((TypeError, ValueError), match="^" + re.escape(prefix + sentence)):
                write()


def test_set_and_a_rule_refuse_what_an_element_is_given_beside_its_declarations_saying_what_it_is():
    tree = Tree(50, 50)
    tree.render(box(text("a", key="text"), key="box"))
    written = {placed: placed.element for placed in (tree.find("box"), tree.find("text"))}
    given = {"key": "it names the element among its siblings", "paint": "it is the steps the element is painted by",
             "layout": "each of them is stated by its own name", "options": "its kind's own settings",
             "children": "they are what the element holds"}
    for name, sentence in given.items():
        for placed in written:
            with pytest.raises(TypeError, match=f"^'{name}' is given to an element where it is described, not set: "
                                                f".*{sentence}"):
                placed.set(**{name: 1})
        with pytest.raises(TypeError, match=f"^in the rule '.x': '{name}' is given to an element itself, not a "
                                            f"declaration a rule states: .*{sentence}"):
            rule(".x", **{name: 1})
    # Every option text(...) takes beside its declarations and what any element is given.
    for name in text.__kwdefaults__.keys() - {"key", "classes", "paint"}:
        with pytest.raises(TypeError, match=rf"^'{name}' is given to text\(\.\.\.\) where it is described, not set"):
            tree.find("text").set(**{name: 1})
        with pytest.raises(TypeError, match=rf"^in the rule 'text.x': '{name}' is given to text\(\.\.\.\) itself, "
                                            rf"not a declaration a rule states: it says how that one text is set or drawn"):
            rule("text.x", **{name: 1})
    assert {placed: placed.element for placed in written} == written


def test_a_selector_and_a_text_of_class_names_are_read_once_for_each_text_within_a_bound():
    assert selector.parsed(".a, text.b") is selector.parsed(".a, text.b")
    assert box(classes="a b").classes is box(classes="a b").classes is text("x", classes="a b").classes
    for index in range(selector._PARSED.bound + 10):
        rule(f".made{index}")
        box(classes=f"made{index}")
    assert len(selector._PARSED) <= selector._PARSED.bound and len(selector._CLASSES) <= selector._CLASSES.bound


def test_what_is_read_where_it_is_written_is_read_once_while_each_frame_asks_for_it_again_however_many(monkeypatch):
    read, tried = [], []
    reading = ink.colors.rgba
    monkeypatch.setattr(ink.colors, "rgba", lambda colour: read.append(colour) or reading(colour))
    tree = Tree(400, 400)
    scratch, boxes = tree.layout._scratch, tree.layout._boxes

    class Told:
        """The layout's boxes, with every value tried on the box no element has told."""

        def __getattr__(self, name):
            return getattr(boxes, name)

        def set(self, handle, name, value):
            if handle == scratch:
                tried.append(value)
            return boxes.set(handle, name, value)

    tree.layout._boxes = Told()
    count = 2000

    def described(frame):
        return row([box(width=f"{(index + frame) % count / 100:.2f}%", height=2,
                        background=f"#{index:06x}", classes=f"cell{index}") for index in range(count)],
                   flex_wrap="wrap")

    # Each frame describes as many colours, widths and classes as there are cells, each again the next frame.
    for frame in range(3):
        read.clear(), tried.clear()
        tree.render(described(frame))
        if frame == 0:
            assert 0 < len(read) <= count and len(tried) >= count
        else:
            assert (len(read), len(tried)) == (0, 0), frame


def test_a_declaration_written_again_reads_as_it_did_and_a_number_never_as_another_that_equals_it(monkeypatch):
    written = {"font_size": ["1.25em", "12pt", 16], "font_weight": [700],
               "background": ["#ff0000", "linear-gradient(red, blue)"],
               "border_color": ["red blue", "currentcolor"], "rotate": ["45deg", 1], "line_height": ["normal", 2],
               "translate_x": ["50%", "1em", 4], "opacity": [1, 0], "mix_blend_mode": ["multiply"],
               "mask_image": ["none"]}
    pairs = [(name, value) for name, values in written.items() for value in values]
    read = []
    for name, reader in list(style.READ.items()):
        monkeypatch.setitem(style.READ, name, lambda name, value, reader=reader: read.append(name) or reader(name, value))
    # Nothing is kept from what other tests wrote.
    monkeypatch.setattr(style, "_READINGS", type(style._READINGS)(style._READINGS.default_factory))
    first = [box(**{name: value}) for name, value in pairs]
    assert len(read) == len(pairs)
    again = [box(**{name: value}) for name, value in pairs]
    assert len(read) == len(pairs)
    for before, after in zip(first, again):
        assert ((before.own, before.inherited, before._unresolved)
                == (after.own, after.inherited, after._unresolved)), before.declared
    # A truth value equals a whole number and is no number, whichever is written first and however often.
    for _ in range(2):
        assert box(opacity=1).own == {"opacity": 1.0}
        with pytest.raises(TypeError, match="^'opacity' takes a number, not True$"):
            box(opacity=True)
        with pytest.raises(ValueError, match="^'bogus' is not a length for 'font_size'"):
            text("a", font_size="bogus")
    # Text made anew for every element does not grow what is kept without end.
    kept = style._READINGS["letter_spacing"]
    for index in range(kept.bound + 10):
        box(letter_spacing=f"{index}px")
    assert len(kept) <= kept.bound and box(letter_spacing="3px").inherited == {"letter_spacing": 3.0}


def test_what_an_element_does_not_state_is_empty_and_takes_nothing_that_would_show_in_another():
    plain = box(text("a"), key="plain", classes="card")
    assert (plain.settings, plain.own, plain.inherited, plain.declared) == ({}, {}, {}, {})
    for held in (plain.settings, plain.own, plain.inherited, plain.declared):
        for write in (lambda: held.update(width=1), lambda: held.setdefault("width", 1),
                      lambda: held.__setitem__("width", 1), lambda: held.__ior__({"width": 1})):
            with pytest.raises(TypeError, match="read, never written"):
                write()
    assert box().settings == {} and box() == Element(box().kind)


def test_what_an_element_states_refuses_to_be_written_into_and_a_tree_that_mounted_it_shows_what_a_new_one_does():
    element = box(key="b", width=8, height=8, background="#ff0000", color="#00ff00", starting_style=dict(opacity=0.0))
    chart = Element(GAUGE, level=1, options={"marks": [1, 2]})
    tree = Tree(40, 40)
    tree.render(element)
    before = tree.bounds("b"), pixels(tree).rgba8()
    for name, value in (("settings", 20), ("own", "#0000ff"), ("inherited", "#0000ff"), ("declared", 20)):
        held = getattr(element, name)
        for write in (lambda: held.update(width=value), lambda: held.setdefault("height", value),
                      lambda: held.__setitem__(next(iter(held)), value), lambda: held.__ior__({"width": value}),
                      lambda: held.__delitem__(next(iter(held))), lambda: held.pop("width", None),
                      lambda: held.popitem(), lambda: held.clear()):
            with pytest.raises(TypeError, match="read, never written"):
                write()
        with pytest.raises(AttributeError):
            setattr(element, name, {})
    for held, name in ((element.own["starting_style"], "opacity"), (element.declared["starting_style"], "opacity"),
                       (chart.options, "marks")):
        with pytest.raises(TypeError):
            held[name] = 1
    assert chart.options == {"marks": (1, 2)}
    assert (element.settings, element.inherited) == ({"width": 8, "height": 8}, {"color": "#00ff00"})
    fresh = Tree(40, 40)
    for each in (tree, fresh):
        each.render(element)
        assert (each.bounds("b"), pixels(each).rgba8()) == before


def _with_a_list_to_edit():
    """Ways a list or a dictionary a sketch goes on to edit is given to a box: each the declarations, and the edit."""
    ways = {}

    def way(name, given, edit):
        ways[name] = (given, edit)

    padding, fill, corners = [4, 12], [1.0, 0.0, 0.0], [2, 4]
    way("a setting", dict(padding=padding), lambda: padding.__setitem__(1, 20))
    way("a colour", dict(background=fill), lambda: fill.__setitem__(slice(3), [0.0, 0.0, 1.0]))
    way("radii", dict(border_radius=corners, background="#ff0000"), lambda: corners.append(9))
    sides, side = [], [1.0, 0.0, 0.0]
    sides += [side, "#00ff00"]
    way("a colour in a list of sides", dict(border_width=3, border_color=sides), lambda: side.__setitem__(2, 1.0))
    border = [3, "solid", [0.0, 1.0, 0.0]]
    way("a border in one value", dict(border=border), lambda: border[2].__setitem__(0, 1.0))
    shade = [0.0, 0.0, 1.0]
    way("a shadow's colour", dict(box_shadow=[Shadow(3, 3, color=shade)]), lambda: shade.__setitem__(0, 1.0))
    strokes = [Stroke("#ff0000", 2)]
    way("strokes", dict(stroke=strokes), lambda: strokes.append(Stroke("#0000ff", 6)))
    inside = [4, 12]
    way("a layout's settings", dict(layout=BoxLayout.Settings(padding=inside)), lambda: inside.__setitem__(1, 20))
    starting, room = {}, [4, 12]
    starting.update(padding=room, background="#ff0000")
    way("a starting style", dict(padding=8, transition="all 1s", starting_style=starting),
        lambda: (room.__setitem__(1, 20), starting.update(background="#0000ff")))
    outline = Path.rect(0, 0, 20, 30)
    way("a path", dict(border_shape=outline, background="#ff0000"), lambda: outline.extend(Path.rect(40, 50, 20, 30)))
    kinds = {"a dictionary": dict, "a chain of dictionaries": ChainMap, "a dictionary of a class of its own": UserDict}
    for kind, made in kinds.items():
        accents = made({"accent": "#ff0000"})
        way(f"variables in {kind}", dict(variables=accents, background=var("accent")),
            lambda accents=accents: accents.__setitem__("accent", "#0000ff"))
    return ways


# A layout's settings object, and what an element starts from, are given where it is described.
@pytest.mark.parametrize("stated, name", [
    (stated, name) for stated in ("made", "replaced", "set", "ruled") for name in _with_a_list_to_edit()
    if (stated, name) not in {("set", "a layout's settings"), ("ruled", "a layout's settings"),
                              ("set", "a starting style")}])
def test_a_list_edited_after_it_is_given_changes_no_element_and_a_kept_tree_shows_what_a_new_one_does(stated, name):
    given, edit = _with_a_list_to_edit()[name]

    def shown(tree):
        if "starting_style" in given:
            tree.update(0.0)
            tree.update(0.5)
        return tree.bounds("inside"), pixels(tree).rgba8()

    def holding(**declared):
        return box(box(key="inside", width=8, height=8, background="#808080"), key="held", width=40,
                   height=30, **declared)

    stylesheet = [rule(".ruled", **given)] if stated == "ruled" else None
    element = holding(classes="ruled") if stated == "ruled" else holding() if stated == "set" else holding(**given)
    if stated == "replaced":
        element = element.replace(opacity=0.5)
    kept = Tree(60, 60, stylesheet=stylesheet)
    kept.render(element)
    if stated == "set":
        kept.find("held").set(**given)
        element = kept.find("held").element
    fresh = Tree(60, 60, stylesheet=stylesheet)
    fresh.render(element)
    before = shown(fresh)

    edit()
    if stated != "set":
        kept.render(element)
    fresh = Tree(60, 60, stylesheet=stylesheet)
    fresh.render(element)
    again = Tree(60, 60, stylesheet=stylesheet)
    again.render(element.replace(opacity=element.declared.get("opacity")))
    assert shown(kept) == shown(fresh) == shown(again) == before


def test_a_list_a_filter_is_given_is_held_as_the_tuple_it_was():
    tint = [0.0, 0.0, 1.0]
    step, = box(filter=partial(drop_shadow, color=tint)).own["filter"]
    tint[0] = 1.0
    assert step.named["color"] == (0.0, 0.0, 1.0)


def test_a_layouts_settings_object_a_sketch_can_edit_is_copied_and_one_it_cannot_is_held_as_it_is():
    class Row(Layout):
        @dataclass
        class Settings:
            at: float = 0.0

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)
            for child in root.children:
                child.place = Place(child.settings.at, 0, 5, 5)

    stated = Row.Settings(at=10.0)
    tree = Tree(40, 40, layout=Row())
    for at in (10.0, 20.0):
        stated.at = at
        element = box(key="b", layout=stated)
        stated.at = 0.0
        fresh = Tree(40, 40, layout=Row())
        for each in (tree, fresh):
            each.render(element)
            assert each.bounds("b") == (at, 0, 5, 5)
    frozen = BoxLayout.Settings(padding=(4, 12))
    assert box(layout=frozen)._typed is frozen
    # A list in one is read as the tuple of the same is.
    assert box(layout=BoxLayout.Settings(padding=[4, 12])) == box(layout=frozen)


def test_a_list_and_the_tuple_of_the_same_describe_equal_elements_and_the_same_element_again_is_passed_over():
    padding = [4, 12]
    element = box(box(key="inside", width=8, height=8), padding=padding, background=[1, 0, 0])
    assert element == box(box(key="inside", width=8, height=8), padding=(4, 12), background=(1, 0, 0))
    assert element.settings == {"padding": (4, 12)} and element.declared["background"] == (1, 0, 0)
    tree = Tree(60, 60)
    tree.render(element)
    mounted, before = tree.root.children[0].element, tree.counts
    tree.render(element)
    tree.render(box(box(key="inside", width=8, height=8), padding=padding, background=[1, 0, 0]))
    assert tree.counts - before == Counts() and tree.root.children[0].element is mounted is element
    # The list edited, an element made of it is another.
    padding[1] = 20
    tree.render(box(box(key="inside", width=8, height=8), padding=padding, background=[1, 0, 0]))
    assert (tree.counts - before).stated == 1 and tree.bounds("inside")[:2] == (20, 4)


def test_what_is_held_of_a_value_is_tuples_all_the_way_down_and_everything_else_as_it_is():
    from sigil.elements.held import held

    class Pair(NamedTuple):
        first: object
        second: object

    maker, plain, named = Lamp("#ff0000"), (1, ("a", None)), Pair(1, 2)
    assert held(plain) is plain and held(named) is named and held(maker) is maker
    deep = held([1, [maker, {"b": [2]}], (3, [4])])
    assert deep == (1, (maker, {"b": (2,)}), (3, (4,))) and deep[1][0] is maker
    with pytest.raises(TypeError):
        deep[1][1]["b"] = 3
    remade = held(Pair([1], 2))
    assert remade == Pair((1,), 2) and type(remade) is Pair
    drawn = Path.circle(4, 4, 3)
    assert held(drawn) == drawn and held(drawn) is not drawn


def test_a_maker_takes_by_name_what_it_does_not_give_an_element_itself_and_refuses_what_it_does():
    drawn = canvas(lambda graphics: None, children=[None, "a"], options={"b": 1}, key="c", width=3)
    assert ([child.content for child in drawn.children], drawn.options, drawn.key, drawn.settings) == (
        ["a"], {"b": 1}, "c", {"width": 3})
    assert box("a", content="b").content == "b"
    for make in (lambda: box(children=[]), lambda: row(kind=1), lambda: text("a", content="b"),
                 lambda: image(Graphics(4, 4), content="b")):
        with pytest.raises(TypeError, match="got multiple values for"):
            make()


def test_a_rule_is_a_selector_and_the_declarations_an_element_takes_and_does_not_change():
    title = rule(".title", font_size="12pt", color="#ff0000", padding=8)
    assert isinstance(title, Rule) and title.selector == ".title"
    # Read as an element reads them.
    assert dict(title.declared) == {"font_size": 16.0, "color": "#ff0000", "padding": 8}
    assert title == rule(".title", font_size=16, color="#ff0000", padding=8) != rule(".title", font_size=17)
    assert Rule(".title", font_size=16) == rule(".title", font_size=16)
    with pytest.raises(AttributeError, match="a rule is a value"):
        title.selector = ".other"
    with pytest.raises(TypeError):
        title.declared["font_size"] = 3
    for own in ("key", "paint", "classes", "stylesheet", "layout", "content"):
        with pytest.raises(TypeError, match=f"in the rule '.title': '{own}' is given to an element itself"):
            rule(".title", **{own: 1})


def test_a_stylesheet_is_rules_in_order_flattened_and_applies_to_the_element_it_is_given_to_and_everything_in_it():
    first, second, third = rule(".a", color="#000001"), rule(".b", color="#000002"), rule(".c", color="#000003")
    assert Stylesheet(first, [second, Stylesheet(third)]).rules == (first, second, third)
    assert Stylesheet(first, second) == Stylesheet([first, second]) != Stylesheet(second, first)
    with pytest.raises(AttributeError, match="a stylesheet is a value"):
        Stylesheet(first).rules = ()
    with pytest.raises(TypeError, match="a stylesheet holds rules and stylesheets"):
        Stylesheet(".a")

    def ink(sheet_on, key):
        tree = Tree(100, 100)
        tree.render([box(box(classes="a", key="inside"), classes="a", key="holder", stylesheet=sheet_on),
                     box(classes="a", key="beside")])
        return tree.find(key).inherited["color"]

    # A stylesheet, a rule, or rules and stylesheets in a list.
    for sheet_on in (Stylesheet(first), first, [first], (first, Stylesheet(second)), [second, [first]]):
        assert (ink(sheet_on, "holder"), ink(sheet_on, "inside"), ink(sheet_on, "beside")) == \
            ("#000001", "#000001", "#000000"), sheet_on


def test_a_selector_is_kinds_star_classes_and_root_and_any_other_form_is_refused_when_the_rule_is_written():
    class Dial(Kind):
        name = "dial"

    dial = Dial()

    def matched(selector):
        tree = Tree(100, 100, stylesheet=[rule(selector, opacity=0.5)])
        tree.render([text("t", key="text"), text("t", key="title", classes="title"),
                     box(key="card", classes="card lit"), row(key="row", classes="title"),
                     Element(dial, key="dial", classes="lit")])
        return {placed.key or "root" for placed in tree._walk(tree.root) if "opacity" in placed.own}

    matches = {
        "text": {"text", "title"},
        ".title": {"title", "row"},
        "text.title": {"title"},
        "*": {"root", "text", "title", "card", "row", "dial"},
        "*.title": {"title", "row"},
        ".card.lit": {"card"},
        # A sketch's own kind, by its name.
        "dial": {"dial"},
        "dial.lit": {"dial"},
        ".lit": {"card", "dial"},
        ".lit.title": set(),
        ":root": {"root"},
        "box:root": {"root"},
        "text:root": set(),
        "row, .card": {"row", "card"},
        "grid": set(),
    }
    assert {selector: matched(selector) for selector in matches} == matches
    # The root of a tree's stylesheet is the surface, whose own declarations are the tree's keywords.
    tree = Tree(100, 100, font_size=10, stylesheet=[rule(":root", font_size=20, color="#ff0000")])
    tree.render(text("t", key="t"))
    assert (tree.root.inherited["font_size"], tree.find("t").inherited["color"]) == (10, "#ff0000")

    refused = {
        ".a .b": "a combinator in '.a .b'",
        ".a>.b": "a combinator in '.a>.b'",
        "text + text": "a combinator",
        ".a ~ .b": "a combinator",
        "#title": "an id in '#title'",
        "[lang]": "an attribute in '[lang]'",
        ".a:focus": "the pseudo-class ':focus'",
        ".a:hovered": "the pseudo-class ':hovered'",
        ":nth-child(2)": "the pseudo-class ':nth-child(2)'",
        # The form refused, never the ':root' or the ':hover' beside it, which is matched.
        ":root:focus": "the pseudo-class ':focus'",
        ".a:root:first-child": "the pseudo-class ':first-child'",
        ".a:hover:checked": "the pseudo-class ':checked'",
        "::before": "a pseudo-element",
        ".a,": "an empty alternative",
        "": "an empty alternative",
        ".1a": "'.1a', which is written in none of the forms matched:",
        "*|text": "'*|text', which is written in none of the forms matched:",
    }
    for selector, sentence in refused.items():
        with pytest.raises(ValueError, match=f"the selector '.*' has {re.escape(sentence)}") as refusal:
            rule(selector, font_size=10)
        assert str(refusal.value).count("which") == 1, selector
        assert "which is not matched: " in str(refusal.value) or "none of the forms" in sentence, selector


def test_a_matching_rule_is_written_beneath_the_elements_own_keywords_and_over_what_its_kind_starts_from():
    tree = Tree(100, 100,
                stylesheet=[rule(".t", font_size=32, background="#ff0000", padding=4),
                            rule("row", flex_direction="column"),
                                 rule("image", object_fit="cover")])
    tree.render([text("a", key="own", classes="t", font_size=10, padding=2), text("a", key="ruled", classes="t"),
                 text("a", key="unsaid", classes="t", background=None, padding=None, font_size=None),
                 row(key="row"), image(Graphics(2, 2), key="image")])
    found = {key: tree.find(key) for key in ("own", "ruled", "unsaid", "row", "image")}
    assert {key: (placed.inherited["font_size"], placed.own.get("background"), placed.settings.padding)
            for key, placed in found.items() if key in ("own", "ruled", "unsaid")} == {
        "own": (10, "#ff0000", "2px"), "ruled": (32, "#ff0000", "4px"), "unsaid": (32, "#ff0000", "4px")}
    # The kind starts a row running across; a rule beats that, and is sorted by the kind as its own keywords are.
    assert found["row"].settings.flex_direction == "column"
    assert found["image"].own == {"object_fit": "cover"}


def test_a_rule_that_states_a_normal_line_height_takes_the_place_of_the_one_the_text_is_in(instrument):
    tree = Tree(100, 100, font_family=instrument, line_height=3, stylesheet=[rule(".face", line_height="normal")])
    tree.render([text("a", key="ruled", classes="face"), text("a", key="own", line_height="normal"), text("a", key="in")])
    ruled, own, within = (tree.bounds(key)[3] for key in ("ruled", "own", "in"))
    assert ruled == own < within


def test_none_in_a_rule_takes_a_name_back_from_the_rules_weaker_than_it():
    under = [rule(".t", color="#ff0000", background="#00ff00", padding=4, border_left_color="#0000ff",
                  border_left_width=2)]
    over = [rule(".t", color=None, background=None, padding=None, border=None)]

    def described(*rules, **declared):
        return box(text("a", key="t", classes="t", **declared), color="#253b40", stylesheet=rules)

    def found(*rules, **declared):
        tree = Tree(100, 100)
        tree.render(described(*rules, **declared))
        placed = tree.find("t")
        return (placed.color, dict(placed.own), placed.settings.padding, placed.border)

    assert found(*under, *over) == found() == ("#253b40", {}, None, (0, 0, 0, 0))
    # A stronger rule, or the element itself, states it again.
    assert found(*under, *over, rule(".t", color="#111111"))[0] == "#111111"
    assert found(*over, *under)[0] == "#ff0000" and found(*under, *over, color="#222222")[0] == "#222222"
    # What the element's kind starts from is no rule's to take back.
    tree = Tree(100, 100, stylesheet=[rule("row", flex_direction=None)])
    tree.render(row(box(width=10), box(width=10, key="second")))
    assert tree.bounds("second")[0] == 10

    each_shown([described(*under), described(*under, *over), described(*under, rule(".t")), described(*over, *under)])
    assert rule(".t",
                background=None) != rule(".t") and repr(rule(".t", background=None)) == "rule('.t', background=None)"
    with pytest.raises(TypeError, match="'key' is given to an element itself"):
        rule(".t", key=None)


def test_currentcolor_is_the_color_in_force_as_a_fill_and_that_of_the_element_it_is_in_as_a_color(instrument):
    red, green, blue = (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255)

    def described(around, **declared):
        return box(box(width=10, height=10, **declared), color=around)

    shown = each_shown([described("#ff0000", background="currentcolor"),
                        described("#0000ff", background="currentcolor"),
                        described("#ff0000", background="currentColor", color="#00ff00"),
                        described("#ff0000", paint=paint.fill("currentcolor")),
                        described(Gradient.linear(0, 0, 1, 0, [("#00f", 0), ("#00f", 1)]), background="currentcolor")])
    assert [picture.pixel(5, 5) for picture in shown] == [red, blue, green, red, blue]

    # It stands over the ``color`` a rule states, and a rule that says it over a weaker one's.
    label = rule(".label", color="#00ff00", font_size=20)
    tree = Tree(100, 100, color="#ff0000", stylesheet=[label, rule("text.label", color="currentcolor")])
    tree.render(box(text("a", key="ruled", classes="label"), box(key="own", classes="label", color="currentcolor"),
                    box(box(key="far", color="currentcolor"), classes="label")))
    assert [tree.find(key).color for key in ("ruled", "own", "far")] == ["#ff0000", "#ff0000", "#00ff00"]
    assert Tree(10, 10,
                color="currentcolor").picture(box(width=10, height=10, background="currentcolor")).transcript() == \
        Tree(10, 10).picture(box(width=10, height=10, background="#000000")).transcript()

    # On its way from one size to another, and from a colour of its own to the element's, it is what the element's is.
    def moving(size, fill):
        return box(box(key="it", color="currentcolor", font_size=size, letter_spacing="1em", width=10, height=10,
                       background=fill, transition="1s linear"), color="#ff0000")

    tree = Tree(40, 20)
    for now, description in ((0.0, moving(10, "#0000ff")), (1.0, moving(20, "currentcolor")), (1.5, None)):
        if description is not None:
            tree.render(description)
        tree.update(now)
    placed = tree.find("it")
    assert (placed.color, placed.inherited["font_size"], placed.inherited["letter_spacing"]) == ("#ff0000", 15, 15)
    assert placed.own["background"] == pytest.approx((0.5, 0, 0.5, 1))


def test_a_stop_of_a_gradient_may_be_the_elements_color_wherever_that_is_a_colour():
    lime = (0, 255, 0, 255)

    def described(ink, **declared):
        return box(width=10, height=10, color=ink, **declared)

    same = [f"{kind}-gradient(currentcolor, currentColor)" for kind in ("linear", "radial", "conic")]
    same += [make("currentcolor", ("currentcolor", 1)) for make in (linear_gradient, radial_gradient, conic_gradient)]
    same += [radial_gradient(("currentcolor", -0.5), "currentcolor"),
             linear_gradient("currentcolor", ("#00ff00", "4px"))]
    shown = each_shown([described("#00ff00", background=fill) for fill in same]
                       + [described((0, 1, 0), stroke=fill, stroke_width=20) for fill in same])
    assert [picture.pixel(5, 5) for picture in shown] == [lime] * (2 * len(same))
    clear = each_shown([described("#00ff00", background="lime",
                                  mask_image=linear_gradient("currentcolor", "currentcolor")),
                        described("#00ff0000", background="lime",
                                  mask_image=linear_gradient("currentcolor", "currentcolor"))])
    assert [picture.pixel(5, 5) for picture in clear] == [lime, (0, 0, 0, 0)]

    # Kept from one frame to the next, it follows the element's colour.
    fading = linear_gradient("currentcolor", "#0000ff")
    kept = Tree(10, 10)
    for ink in ("#ff0000", "#00ff00", "#00ff0080", "#ff0000"):
        assert kept.picture(described(ink, background=fading)).transcript() == \
            Tree(10, 10).picture(described(ink, background=fading)).transcript(), ink

    with pytest.raises(ValueError, match="a stop 'currentcolor', and the element's 'color' is no colour but"):
        Tree(10, 10).picture(described(Gradient.linear(0, 0, 1, 0, [("red", 0), ("blue", 1)]), background=fading))
    with pytest.raises(ValueError, match="there is no element here whose 'color' that is"):
        mask(Graphics(10, 10), fading)
    with pytest.raises(TypeError, match="a stop is a colour"):
        io.image([[0.0]], colors=["currentcolor", "red"])


def test_a_declaration_takes_the_variable_stated_nearest_it_or_its_fallback():
    def found(*held, key="it", **declared):
        tree = Tree(100, 100, **declared)
        tree.render(list(held))
        return tree.find(key)

    def swatch(**declared):
        return box(key="it", **{"background": var("accent", "#808080"), **declared})

    warm, cool = dict(accent="#ff8000"), dict(accent="#0080ff")
    assert found(swatch()).own["background"] == "#808080"
    assert found(box(box(swatch())), variables=warm).own["background"] == "#ff8000"
    assert found(box(swatch(), variables=cool), variables=warm).own["background"] == "#0080ff"
    assert found(swatch(variables=cool), variables=warm).own["background"] == "#0080ff"
    # Others stated further out are still in force, and None has the name take no value here.
    both = found(box(swatch(width=var("wide")), variables=cool), variables=dict(warm, wide=30))
    assert (both.own["background"], both.place.width) == ("#0080ff", 30)
    assert found(box(swatch(), variables=dict(accent=None)), variables=warm).own["background"] == "#808080"
    # With neither a value nor a fallback it is as if taken back, from a rule too.
    assert "background" not in found(swatch(background=var("accent"), classes="lit"),
                                     stylesheet=[rule(".lit", background="#fff")]).own

    # Wherever a value is written, of every group, and in a list; read where it is taken, so an em is times the type there.
    placed = found(box(key="it", padding=(var("gutter"), 8), background=[var("accent"), "#000"], color=var("accent"),
                       border=(2, "solid", var("accent")), box_shadow=var("lift"), font_size=var("size"), height=10,
                       border_radius=var("gutter")),
                   font_size=10, variables=dict(warm, gutter="1em", size="2em", lift=[Shadow(0, 1, 2)]))
    assert placed.padding == (20, 8, 20, 8)
    assert placed.inherited["font_size"] == 20 and placed.own["border_radius"] == 20
    assert (placed.own["background"], placed.color, placed.own["border_color"], placed.own["box_shadow"]) == (
        ("#ff8000", "#000"), "#ff8000", "#ff8000", (Shadow(0, 1, 2),))
    # Not drawn, a side has no width, though what says so is a variable.
    assert found(box(key="it", border_width=4, border_style=var("edge")), variables=dict(edge="none")).border == (0,) * 4

    # A variable may take others of its own element, and one that comes round to itself has no value.
    taken = dict(accent=var("warm"), warm="#ff8000", one=var("other", "#111"), other=var("one", "#222"), alone=var("far"))
    fills = [found(swatch(background=var(name, "#333"), variables=taken), variables=dict(far="#444")).own["background"]
             for name in ("accent", "one", "other", "alone")]
    assert fills == ["#ff8000", "#333", "#333", "#444"]
    assert found(swatch(background=var("no", var("accent"))), variables=warm).own["background"] == "#ff8000"
    # What an element paints itself reads those in force where it stands.
    assert dict(found(swatch(), variables=warm).inherited["variables"]) == warm

    # A rule states them and takes them, name over name; what reads wrong is refused naming the declaration.
    stylesheet = [rule(".card", variables=dict(warm, gutter=4)),
                  rule("box.card", variables=cool, padding=var("gutter"))]
    card = found(swatch(classes="card"), stylesheet=stylesheet)
    assert (card.own["background"], card.padding) == ("#0080ff", (4,) * 4)
    with pytest.raises(ValueError, match="'background' takes a colour"):
        found(swatch(), variables=dict(accent="nothing"))
    with pytest.raises(ValueError, match="'nothing' is not a value of 'padding'"):
        found(swatch(padding=var("gutter")), variables=dict(gutter="nothing"),
              stylesheet=[rule("box", width=var("wide", 3))])
    for wrong in (lambda: var("--accent"), lambda: var(3), lambda: box(variables={"a b": 1})):
        with pytest.raises(ValueError, match="takes the name of a variable"):
            wrong()
    assert box(background=var("a")) == box(background=var("a")) != box(background=var("a", "red"))


def test_among_matching_rules_the_more_specific_wins_then_the_nearer_stylesheet_then_the_later():
    def ink(outer, inner, classes):
        tree = Tree(100, 100, stylesheet=outer)
        tree.render(box(text("t", key="t", classes=classes), stylesheet=inner))
        return tree.find("t").inherited["color"]

    one, two = "#000001", "#000002"
    cases = [
        # A class beats a kind, written before it or after.
        (((rule(".a", color=one), rule("text", color=two)), (), "a"), one),
        # A kind beside a class beats the class alone.
        (((rule("text.a", color=one), rule(".a", color=two)), (), "a"), one),
        # Of two as specific, the later.
        (((rule(".a", color=one), rule(".a", color=two)), (), "a"), two),
        # '*' weighs nothing.
        (((rule("text", color=one), rule("*", color=two)), (), ""), one),
        (((rule(".a", color=one), rule("*.a", color=two)), (), "a"), two),
        # A comma list weighs the alternative that matched.
        (((rule(".a.b.c, .b", color=one), rule("text.b", color=two)), (), "b"), two),
        (((rule("text.b", color=two), rule(".a.b.c, .b", color=one)), (), "a b c"), one),
        # The nearer stylesheet, however early its rule.
        (((rule(".a", color=one),), (rule(".a", color=two), rule(".z", color=one)), "a"), two),
        # Specificity before nearness.
        (((rule("text.a", color=one),), (rule(".a", color=two),), "a"), one),
    ]
    assert [ink(*case) for case, _ in cases] == [expected for _, expected in cases]

    def holder_color(inner):
        tree = Tree(100, 100)
        tree.render(box(key="holder", classes="a", stylesheet=inner))
        return tree.find("holder").inherited["color"]

    # ':root' counts as a class does, each time it is written.
    held = [
        ((rule(":root", color=one), rule(".a", color=two)), two),
        ((rule(":root:root", color=one), rule(".a", color=two)), one),
        ((rule(".a.a", color=one), rule(".a", color=two)), one),
        ((rule(":root.a", color=one), rule(".a.a", color=two)), two),
    ]
    assert [holder_color(inner) for inner, _ in held] == [expected for _, expected in held]


def test_type_a_rule_states_is_inherited_and_its_ems_and_rems_resolve_as_if_written_on_the_element():
    tree = Tree(200, 100, stylesheet=[rule(":root", font_size="12pt"), rule(".big", font_size=30),
                                      rule(".double", font_size="2em"),
                                      rule(".pad", padding="1em", width="1rem", letter_spacing="0.5em")])
    tree.render(box(text("a", key="inherits"), box(text("a", key="double", classes="double"), font_size=10),
                    box(key="pad", classes="pad", font_size=20), classes="big"))
    assert tree.root.inherited["font_size"] == 16.0
    assert tree.find("inherits").inherited["font_size"] == 30
    assert tree.find("double").inherited["font_size"] == 20
    pad = tree.find("pad")
    assert (pad.settings.padding, pad.settings.width, pad.inherited["letter_spacing"]) == ("20px", "16px", 10.0)
    # A rem is times the size a ':root' rule of the tree's stylesheet states, unless the tree's own keywords do.
    for declared, rem in {(): 16.0, (("font_size", 8),): 8.0}.items():
        tree = Tree(100, 100, stylesheet=[rule(":root", font_size="12pt")], **dict(declared))
        tree.render(box(key="b", width="1rem"))
        assert tree.find("b").settings.width == f"{rem:g}px"


def test_a_rules_wrong_value_is_refused_where_an_elements_is_naming_the_selector():
    written = {
        lambda: rule(".x", opacity="x"): "in the rule '.x': 'opacity' takes a number, not 'x'",
        lambda: rule(".x", mix_blend_mode="overly"): "in the rule '.x': 'mix_blend_mode' takes the name of a blend",
        lambda: rule(".x", background="#ff000"): "in the rule '.x': 'background' takes a colour",
        lambda: rule(".x", background=5): "in the rule '.x': 'background' takes a colour",
        lambda: rule(".x", border_color=(1, 0)): "in the rule '.x': 'border_color' takes a colour",
        lambda: rule(".x", color="nope"): "in the rule '.x': 'color' takes a colour",
        lambda: rule(".x", font_size="big"): "in the rule '.x': 'big' is not a length for 'font_size'",
        lambda: rule(".x", box_shadow="soft"): "in the rule '.x': ",
        lambda: rule(".x", rotate="far"): "in the rule '.x': ",
        lambda: rule(".x", border_shape=3): "in the rule '.x': ",
        lambda: rule(".x", letter_spacing="wide"): "in the rule '.x': ",
    }
    for call, sentence in written.items():
        with pytest.raises((TypeError, ValueError), match=sentence):
            call()

    def rendered(stylesheet, element):
        Tree(100, 100, stylesheet=stylesheet).render(element)

    refused = [
        (rule(".x", padd=3), box(classes="x"), "in the rule '.x': 'padd' is not something a box declares"),
        (rule(".x", padding="1ex"), box(classes="x"),
         "in the rule '.x': on a box under BoxLayout: '1ex' is not a value of 'padding'"),
        (rule("*", object_fit="cover"), box(), "in the rule '\\*': 'object_fit' is not something a box declares"),
        # The element's own setting is refused as it is without rules.
        (rule(".x", padding=2), box(classes="x", padding="1ex"), "^on a box under BoxLayout: '1ex' is not a value of 'padding'"),
    ]
    for stated, element, sentence in refused:
        with pytest.raises((TypeError, ValueError), match=sentence):
            rendered([stated], element)
    # A setting the element's own keyword replaces is not read.
    rendered([rule(".x", padding="1ex")], box(classes="x", padding=2))

    # An element's own colour or blend is refused where it is written, as a rule's is.
    for declared, sentence in {(("mix_blend_mode", "overly"),
                                ): "'mix_blend_mode' takes the name of a blend, such as 'multiply', "
                                                      "not 'overly': ",
                               (("background", "#ff000"),
                                ): "'background' takes a colour, a paint or a fill laid against the box, "
                                                      "not '#ff000'"}.items():
        with pytest.raises(ValueError, match=re.escape(sentence)):
            box(**dict(declared))
    with pytest.raises(ValueError, match="a shadow's color is a colour, not '#12'"):
        Shadow(color="#12")
    # A colour that is not text or numbers, such as a gradient or a function of the box's size, is a paint as written.
    assert box(background=Gradient.linear(0, 0, 1, 0, [("#f00", 0), ("#00f", 1)])).own["background"] is not None

    # How an image fits its box is refused where it is written, as every other declaration is.
    picture = _native.Image.from_rgba8(1, 1, bytes(4))
    with pytest.raises(ValueError, match="in the rule '.x': 'object_fit' takes the way an image fits its box"):
        rule(".x", object_fit="squash")
    with pytest.raises(ValueError, match="^'object_fit' takes the way an image fits its box"):
        image(picture, object_fit="squash")


def test_a_fill_border_color_or_color_taken_where_written_is_painted_and_any_other_is_refused_there_naming_it():
    gradient = Gradient.linear(0, 0, 40, 0, [("#f00", 0), ("#00f", 1)])
    picture = _native.Image.from_rgba8(1, 1, bytes(4))
    maker = Graphics(4, 4)
    # Colours in every form, a surface named with its size, a gradient, an image and a composition are
    # painted by all three; a fill laid against the box is the background's alone.
    colours = ["#ff0000", (1, 0, 0), [1, 0, 0], (1.0, 0.0, 0.0, 0.5), [numpy.float32(1), Fraction(0), 0, 1]]
    paints = colours + [("feed", 40, 40), ["feed", 40.0, 40.0], gradient, picture, maker]
    taken = {"background": paints + [linear_gradient("#f00", "#00f"), lambda width, height: "#ff0000"],
             "border_color": paints, "color": paints}
    for name, values in taken.items():
        for value in values:
            tree = Tree(40, 40)
            tree.render(box(text("a"), width=40, height=40, border_width=2, **{name: value}))
            tree.paint()
            if isinstance(value, (tuple, list)) and isinstance(value[0], str) and value[0] == "feed":
                assert "surface feed 40 by 40" in tree.paint().transcript(), (name, value)
            assert box(**{name: value}) == box(**{name: value}), (name, value)

    # Anything else is refused where it is written, on an element, in a rule and through set, naming it.
    refused = {"background": [(1, 2), ("feed", "x", 40), [1, "a", 0], (True, 0, 0), object(), 5],
               "border_color": [linear_gradient("#f00", "#00f"), lambda width, height: "#ff0000", (1, 2), object()],
               "color": [radial_gradient("#f00", "#00f"), lambda width, height: "#ff0000", ("feed", 40, -1), object()]}
    for name, values in refused.items():
        for value in values:
            with pytest.raises((TypeError, ValueError), match=f"^'{name}' takes "):
                box(**{name: value})
            with pytest.raises((TypeError, ValueError), match=f"^in the rule '.x': '{name}' takes "):
                rule(".x", **{name: value})
            tree = Tree(40, 40)
            tree.render(box(key="a"))
            with pytest.raises((TypeError, ValueError), match=f"'{name}' takes "):
                tree.find("a").set(**{name: value})


def test_placed_rules_are_the_rules_that_matched_weakest_first_and_the_placed_element_holds_what_was_written():
    kind, title = rule("text", color="#000001"), rule(".title", font_size=32, padding=4)
    both = rule("text.title", background="#ff0000")
    tree = Tree(100, 100, stylesheet=[both, title, kind, rule(".other", font_size=1)])
    tree.render(text("a", key="t", classes="title"))
    placed = tree.find("t")
    assert placed.rules == (kind, title, both)
    assert (placed.own, placed.inherited["font_size"], placed.inherited["color"], placed.settings.padding) == \
        ({"background": "#ff0000"}, 32, "#000001", "4px")
    assert (placed.element.own, placed.element.inherited, placed.element.settings) == ({}, {}, {})
    tree.render(text("a", key="t"))
    assert placed.rules == (kind,)


def test_an_element_is_measured_as_a_box_of_its_width_would_hold_it_before_it_is_described(instrument):
    tree = Tree(200, 100, padding=30, gap=9, align_items="center", font_family=instrument, font_size=20,
                stylesheet=[rule(".small", font_size=10), rule("box", padding=5), rule("*", margin=0)])
    tree.render(box(key="mounted"))
    mounted, before = tree.find("mounted"), tree.counts
    words = "aaaa " * 9
    measured = {
        "a word": (text("aaaa"), None), "by a rule": (text("aaaa", classes="small"), None),
        "broken": (text(words), 110), "a box": (box(text("aaaa"), row(box(width=70, height=8))), None),
        "a share": (box(width="50%", height=8), 100), "grown": (box(flex_grow=1), 40),
        "out of the flow": (box(position="absolute", width=20, height=30), None)}
    for name, (element, width) in measured.items():
        placed = Tree(200, 100, font_family=instrument, font_size=20, stylesheet=tree._declared["stylesheet"])
        placed.render(box(element.replace(), position="absolute", padding=0, width=width))
        assert tree.measure(element, width) == placed.root.children[0].children[0].place[2:4], name
        # Measured again after others, it is as large.
        assert tree.measure(element, width) == Tree(200, 100, font_family=instrument, font_size=20,
                                                    stylesheet=tree._declared["stylesheet"]).measure(element,
                                                                                                     width), name
    assert tree.measure(text("aaaa")) == (48, tree.measure("aaaa")[1])
    # As wide as it wants, and no wider than the surface as it is now.
    assert 110 < tree.measure(text(words))[0] <= 200 < tree.measure(box(width=300))[0]
    tree.resize(80, 100)
    assert tree.measure(text(words))[0] <= 80
    # What changes over time is as large as it comes to.
    assert tree.measure(box(width=30, height=4, transition="1s", starting_style=dict(width=0))) == (30, 10)
    assert tree.find("mounted") is mounted and tree.counts - before == Counts()

    with pytest.raises(TypeError, match="one element"):
        tree.measure([box(), box()])
    with pytest.raises(TypeError, match="under BoxLayout, not under Layout"):
        Tree(10, 10, layout=Layout()).measure(box())


def test_the_box_layout_rounds_every_edge():
    tree = Tree(100, 100)
    tree.render([box(width=10.4, height=10.6), box(width=33.33, height=5)])
    tree.lay_out()
    assert [boxed(placed) for placed in tree.root.children] == [(0, 0, 10, 11), (0, 11, 33, 5)]
    # How wide a box comes out depends on where it starts: one 10.4 wide from 0.4 ends at 10.8.
    tree.render(row(box(width=0.4), box(width=10.4), gap=0))
    tree.lay_out()
    assert boxed(tree.root.children[0].children[1]) == (0, 0, 11, 0)


def test_a_rem_is_times_the_size_any_rule_states_for_the_surface():
    for stylesheet in ([rule(":root", font_size=20)], [rule("box", font_size=20)], [rule("*", font_size=20)], []):
        tree = Tree(200, 100, stylesheet=stylesheet)
        tree.render(box(width="2rem", height=10))
        tree.lay_out()
        assert tree.root.children[0].place.width == (40 if stylesheet else 32), stylesheet


def test_a_canvas_starts_in_the_type_and_colour_of_its_element_and_follows_them(instrument):
    set_in = []

    def draw(graphics):
        graphics.no_stroke()
        graphics.rect(0, 0, 10, 10)
        set_in.append(graphics.text_layout("Hamburg").width)

    def described(ink, size):
        return box(canvas(draw, width=10, height=10), color=ink, font_size=size, font_family=instrument,
                   letter_spacing="0.1em")

    warm, cool = each_shown([described("#ff0000", 10), described("#0000ff", 20)])
    assert (warm.pixel(5, 5), cool.pixel(5, 5)) == ((255, 0, 0, 255), (0, 0, 255, 255))
    for size, width in zip((10, 20), sorted(set(set_in))):
        assert width == typesetting.layout("Hamburg", font_family=instrument, font_size=size,
                                           letter_spacing=size / 10).width


def test_an_element_copied_is_itself_as_any_value_that_does_not_change_is():
    described = box(text("a"), classes="held")
    assert copy.copy(described) is described and copy.deepcopy([described])[0] is described
