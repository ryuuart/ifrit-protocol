"""Live values in a tree: signals and computeds given to elements where a value goes."""

import gc
import random
import weakref
from collections.abc import Mapping
from dataclasses import dataclass

import pytest

import sigil
from sigil import Session, _native, sketch, world
from sigil.elements import (PAINT, BoxLayout, BoxSettings, Element, Kind, Layout, Place, Shadow, Stroke, Tree, box,
                            canvas, image, row, rule, span, text, var)
from sigil.signals import Watcher, computed, signal

from conftest import GAUGE, Lamp, pixels
from test_random_trees import Description, Stacked


def shown(description, width=40, height=20, **declared):
    """A new tree with a description in it."""
    tree = Tree(width, height, **declared)
    tree.render(description)
    return tree


def moved(tree, do):
    """How many elements a tree stated and how often it arranged for what ``do`` did, once laid out and painted."""
    tree.paint()
    before = tree.counts
    do()
    tree.lay_out()
    tree.paint()
    after = tree.counts - before
    return after.stated, after.arranged


def same_as(tree, description, **declared):
    """Whether a tree paints the pixels of one made afresh from a description."""
    return pixels(tree) == pixels(shown(description, int(tree.width), int(tree.height), **declared))


# -- where a live value goes ---------------------------------------------------


@pytest.mark.parametrize("name, values", [
    ("background", ("#ff0000", "#00ff00", "currentcolor")), ("opacity", (0.25, 1, 0.5)), ("rotate", (0, "90deg", 1)),
    ("color", ("#ff0000", "#0000ff")), ("font_size", (8, "2em", 12)), ("width", (10, "50%", 30)),
    ("padding", (0, (2, 4), [1, 2])),
    ("border", ((1, "solid", "#ff0000"), "2px dashed blue", None)), ("border_width", (1, (1, 2, 3, 4))),
    ("variables", ({"accent": "#ff0000"}, {"accent": "#00ff00"})), ("translate_x", (3, "1em")),
    ("box_shadow", (Shadow(2, 2, color="#ff0000"), None)), ("overflow", ("hidden", "visible")),
])
def test_a_declaration_shows_the_present_value_of_the_signal_it_is_given(instrument, name, values):
    def described(value):
        return box(text("x"), box(width=6, height=4, background=var("accent", "#808080")),
                   **{"key": "card", "background": "#202020", "height": 16, "border_style": "solid", name: value})

    value = signal(values[0])
    tree = shown(described(value), font_family=instrument)
    assert same_as(tree, described(values[0]), font_family=instrument)
    for each in (*values[1:], values[0]):
        value.set(each)
        assert same_as(tree, described(each), font_family=instrument), each


def test_classes_are_followed_whole_or_one_among_them():
    lit, stylesheet = signal(None), [rule(".lit", background="#ff0000"), rule(".wide", width=20)]
    whole = computed(lambda: ["lit", "wide"] if lit() else None)
    tree = shown(box(box(key="whole", height=5, classes=whole), box(key="one", height=5, classes=["wide", lit]),
                     box(key="set", height=5, classes={"wide", lit}), stylesheet=stylesheet))
    assert (tree.find("whole").element.classes, tree.bounds("whole")[2]) == (frozenset(), 40)
    assert tree.find("one").element.classes == tree.find("set").element.classes == {"wide"}
    lit.set("lit")
    assert tree.bounds("whole") == (0, 0, 20, 5)
    assert all(tree.find(key).element.classes == {"lit", "wide"} for key in ("whole", "one", "set"))
    assert same_as(tree, box(*(box(height=5, classes="lit wide") for _ in range(3)), stylesheet=stylesheet))


def test_a_value_of_a_kinds_own_is_plain_wherever_the_kind_reads_it():
    seen = []

    class Meter(Kind):
        """An element as wide as its level."""

        name = "meter"
        declares = PAINT | {"level"}

        def paint(self, graphics, placed):
            seen.append(placed.own["level"])

    level = signal(0.25)
    tree = shown(Element(Meter(), key="meter", level=level, height=10))
    tree.paint()
    level.set(0.75)
    tree.paint()
    assert set(seen) == {0.25, 0.75} and tree.find("meter").own["level"] == 0.75


@pytest.mark.parametrize("described, shows", [
    (lambda level: level, lambda level: level),
    (lambda level: [level, 2], lambda level: (level, 2)),
    (lambda level: {"levels": [(0, level), (1, 2)], "name": "a"}, lambda level: {"levels": ((0, level), (1, 2)), "name": "a"}),
])
def test_what_a_kind_of_a_sketchs_own_shows_is_followed_whole_or_in_a_list_or_a_dictionary(described, shows):
    seen = []

    class Spark(Kind):
        name = "spark"

        def paint(self, graphics, placed):
            seen.append(placed.shows)

    spark, level = Spark(), signal(1)
    tree = shown(Element(spark, content=described(level), key="spark", height=10))
    tree.paint()
    assert moved(tree, lambda: tree.render(Element(spark, content=described(level), key="spark", height=10))) == (0, 0)
    level.set(5)
    tree.paint()
    tree.find("spark").set(content=described(computed(lambda: level() + 1)))
    tree.paint()
    assert seen == [shows(1), shows(5), shows(6)]


def test_a_list_a_kind_shows_with_nothing_live_in_it_is_the_very_list_it_was_given():
    points = [(0, 1), (1, 2)]
    tree = shown(Element(GAUGE, content=points, key="gauge"))
    assert tree.find("gauge").shows is points


def test_a_text_shows_a_signal_as_all_it_says_a_part_of_it_or_a_part_of_a_span():
    count = signal(1)
    tree = shown(box(text(count, key="all"), text("of ", count, " and ", span(count, font_weight=700), key="part"),
                     text(span("tinted", color=computed(lambda: "red" if count() else "blue")), key="ink")))
    assert (tree.find("all").shows, tree.find("part").shows) == \
        ("1", span("of ", "1", " and ", span("1", font_weight=700)))
    count.set(None)
    tree.lay_out()
    assert (tree.find("all").shows, tree.find("part").shows) == ("", "of  and ")
    assert tree.find("ink").shows == span(span("tinted", color="blue"))
    count.set(span("bold", font_weight=700))
    tree.lay_out()
    assert tree.find("all").shows == span(span("bold", font_weight=700))


def test_a_text_is_as_large_as_what_its_signal_says_now(instrument):
    word = signal("ab")
    tree = shown(row(text(word, key="word", font_size=10)), font_family=instrument)
    assert tree.bounds("word")[2] == pytest.approx(12)
    word.set("abcd")
    assert tree.bounds("word")[2] == pytest.approx(24)


def test_an_image_and_a_canvas_show_the_present_value_of_a_signal():
    lamp, draw = signal(Lamp("#ff0000")), signal(lambda graphics: graphics.clear("#00ff00"))
    tree = shown(row(image(lamp), canvas(draw, width=10, height=10)))
    lamp.set(Lamp("#0000ff", width=20))
    draw.set(lambda graphics: graphics.clear("#ffff00"))
    assert same_as(tree, row(image(Lamp("#0000ff", width=20)), canvas(lambda graphics: graphics.clear("#ffff00"),
                                                                     width=10, height=10)))


def test_a_background_that_was_a_colour_becomes_a_paint_and_a_colour_again():
    def paint(width, height):
        return sigil.Gradient.linear(0, 0, width, height, [("#ff0000", 0), ("#0000ff", 1)])

    fill = signal("#00ff00")
    tree = shown(box(width=20, height=20, background=fill))
    for given in (paint, "#00ff00", paint):
        fill.set(given)
        assert same_as(tree, box(width=20, height=20, background=given))


def test_a_live_value_goes_in_a_list_or_a_dictionary_of_a_declaration():
    colour, width = signal("#ff0000"), signal(2)

    def described(colour, width):
        return box(key="card", height=16, border=(width, "solid", colour), border_left=(4, "solid", "#0000ff"),
                   padding=(width, 3), variables={"accent": colour}, background=[var("accent"), "#808080"])

    tree = shown(described(colour, width))
    colour.set("#00ff00")
    width.set(3)
    assert same_as(tree, described("#00ff00", 3))
    assert tree.find("card").own["border_color"] == "#00ff00" and tree.find("card").own["border_left_color"] == "#0000ff"


def test_a_rule_takes_a_live_value_through_a_variable():
    accent = signal("#ff0000")

    def described(accent):
        return box(box(height=10, classes="lit"), variables={"accent": accent},
                   stylesheet=[rule(".lit", background=var("accent"))])

    tree = shown(described(accent))
    accent.set("#00ff00")
    assert same_as(tree, described("#00ff00"))


def test_a_layout_setting_given_beside_a_layout_object_is_followed():
    width = signal(10)
    tree = shown(box(box(key="card", layout=BoxSettings(height=5), width=width)))
    width.set(20)
    assert tree.bounds("card") == (0, 0, 20, 5)


@pytest.mark.parametrize("described, named", [
    (lambda live: rule(".lit", background=live), "in the rule '.lit': 'background' .* var"),
    (lambda live: rule(".lit", border=(1, "solid", live)), "in the rule '.lit': 'border_color' .* var"),
    (lambda live: var("accent", live), "'var' takes a fallback .* 'variables'"),
    (lambda live: Tree(10, 10, background=live), "'background' is stated of a tree's surface.* outermost element"),
    (lambda live: box(layout=BoxSettings(width=live)), "'width' is a setting of a BoxSettings"),
    (lambda live: Element(GAUGE, options={"scale": live}), "'scale' is given to gauge"),
    (lambda live: text("a", move=live), "'move' is given to text"),
    (lambda live: box(paint=live), "'paint' takes the steps"),
    (lambda live: box(paint=[live]), "'paint' takes the steps"),
    (lambda live: Stroke(live), "'stroke' takes .* follows a signal"),
])
def test_a_signal_is_refused_where_it_is_written_when_nothing_would_follow_it_there(described, named):
    with pytest.raises(TypeError, match=named):
        described(signal("a"))


def test_a_bare_function_is_a_paint_of_the_boxs_size_and_no_live_value():
    shade, calls = signal("#ff0000"), []

    def fill(width, height):
        calls.append((width, height))
        return shade()

    tree = shown(box(background=fill, height=10))
    before = tree.paint()
    shade.set("#00ff00")
    assert tree.paint() is before and set(calls) == {(40, 10)}


def test_a_paint_step_that_calls_a_signal_itself_shows_what_it_holds_at_each_painting():
    length = signal(5)

    def bar(graphics, placed):
        graphics.no_stroke()
        graphics.fill("#ff0000")
        graphics.rect(0, 0, length(), 10)

    tree = shown(box(paint=bar, height=10))
    tree.paint()
    length.set(20)
    assert same_as(tree, box(box(width=20, height=10, background="#ff0000")))


# -- what a write does ---------------------------------------------------------


def test_a_write_states_the_element_that_follows_once_and_no_other():
    fill, label = signal("#ff0000"), signal("a")
    tree = shown(box([box(height=1) for _ in range(5)], box(key="live", background=fill, height=4, opacity=computed(
        lambda: 0.5 if fill() == "#ff0000" else 1)), text(label)))
    tree.paint()
    assert moved(tree, lambda: (fill.set("#00ff00"), fill.set("#0000ff"), fill.set("#00ffff"))) == (1, 0)
    assert moved(tree, lambda: (fill.set("#ff0000"), label.set("b"))) == (2, 1)
    assert moved(tree, lambda: None) == (0, 0)


def test_a_write_of_the_value_there_was_and_a_computed_that_comes_to_the_same_change_nothing():
    count = signal(1)
    tree = shown(box(background=computed(lambda: "#ff0000" if count() > 0 else "#00ff00"), height=10))
    painted = tree.paint()
    assert moved(tree, lambda: count.set(1)) == (0, 0)
    assert moved(tree, lambda: count.set(2)) == (0, 0)
    assert tree.paint() is painted
    count.set(-1)
    assert tree.paint() is not painted


def test_one_write_among_two_thousand_elements_states_one():
    fill = signal("#ff0000")
    tree = Tree(400, 400)
    tree.render([row(box(background=fill if (line, place) == (20, 20) else "#202020", width=6, height=6)
                     for place in range(50))
                 for line in range(40)])
    tree.paint()
    assert moved(tree, lambda: fill.set("#00ff00"))[0] == 1


def test_a_tree_told_the_time_first_states_what_changed():
    level = signal(0)
    tree = shown(box(key="card", height=10, width=10, translate_x=level, transition="translate_x 1s linear"))
    tree.update(0)
    level.set(10)
    tree.update(1)
    tree.update(1.5)
    assert same_as(tree, box(height=10, width=10, translate_x=5))


def test_a_rules_transition_plays_for_a_live_value_as_for_one_set():
    lit, stylesheet = signal(False), [rule(".card", opacity=1, height=10, background="#ff0000",
                                           transition="opacity 1s linear"),
                                 rule(".lit", opacity=0)]
    live = shown(box(classes=["card", computed(lambda: "lit" if lit() else None)], stylesheet=stylesheet))
    tree = shown(box(classes="card", key="card", stylesheet=stylesheet))
    for each in (live, tree):
        each.update(0)
        each.paint()
    lit.set(True)
    tree.render(box(classes="card lit", key="card", stylesheet=stylesheet))
    for now in (2, 2.25, 2.5, 3, 4):
        live.update(now)
        tree.update(now)
        assert pixels(live) == pixels(tree), now
    assert pixels(live) == pixels(shown(box(height=10)))


def test_no_function_of_an_authors_runs_inside_a_write():
    count, runs = signal(0), []

    @computed
    def label():
        runs.append(count())
        return f"{count()}"

    tree = shown(text(label))
    assert runs == [0]
    count.set(1)
    count.set(2)
    assert runs == [0]
    tree.paint()
    assert runs == [0, 2]


def test_what_a_paint_step_writes_is_shown_from_the_next_paint_on():
    fill = signal("#ff0000")
    tree = shown(box(canvas(lambda graphics: fill.set("#00ff00"), height=5), box(background=fill, height=5)))
    tree.paint()
    assert same_as(tree, box(box(height=5), box(background="#00ff00", height=5)))


# -- described again, let go ----------------------------------------------------


def test_the_same_signal_described_again_is_followed_on_and_states_nothing():
    fill, runs = signal("#ff0000"), []
    width = computed(lambda: runs.append(1) or 10)

    def described(**declared):
        return box(box(key="card", background=fill, width=width, height=10, **declared))

    tree = shown(described())
    card, before = tree.find("card"), tree.counts
    tree.render(described())
    assert tree.find("card") is card and (tree.counts - before).stated == 0
    fill.set("#00ff00")
    tree.render(described())
    assert same_as(tree, box(box(background="#00ff00", width=10, height=10)))
    tree.render(described(opacity=0.5))
    assert same_as(tree, box(box(background="#00ff00", width=10, height=10, opacity=0.5))) and runs == [1]


def test_another_value_described_takes_the_place_of_a_live_one():
    first, second = signal("#ff0000"), signal("#00ff00")
    tree = shown(box(key="card", height=10, background=first))
    tree.render(box(key="card", height=10, background=second))
    assert moved(tree, lambda: first.set("#ffffff")) == (0, 0) and tree.find("card").own["background"] == "#00ff00"
    second.set("#0000ff")
    assert same_as(tree, box(height=10, background="#0000ff"))
    tree.render(box(key="card", height=10, background="#0000ff"))
    assert moved(tree, lambda: second.set("#ffffff")) == (0, 0) and tree.find("card").own["background"] == "#0000ff"
    tree.render(box(key="card", height=10, background=second))
    assert tree.find("card").own["background"] == "#ffffff"


@pytest.mark.parametrize("take", [
    lambda tree, value: tree.render(box(key="card", height=10, background=value)),
    lambda tree, value: tree.find("card").set(background=value),
])
@pytest.mark.parametrize("value", ["#0000ff", None])
def test_a_plain_value_takes_the_place_of_a_live_one_written_since_the_last_paint(take, value):
    fill = signal("#ff0000")
    tree = shown(box(key="card", height=10, background=fill))
    tree.paint()
    fill.set("#00ff00")
    take(tree, value)
    assert same_as(tree, box(height=10, background=value)) and tree.bounds("card") == (0, 0, 40, 10)
    tree.update(1)
    fill.set("#ffffff")
    assert same_as(tree, box(height=10, background=value))


@pytest.mark.parametrize("give", [
    lambda tree, **declared: tree.render([box(key="card", height=10, **declared), box(key="other", height=4)]),
    lambda tree, **declared: tree.find("card").set(**{"background": None, "width": None, **declared}),
])
def test_a_signal_written_and_given_for_another_declaration_shows_what_it_holds_now(give):
    value = signal("#ff0000")
    tree = shown([box(key="card", height=10, background=value), box(key="other", height=4)])
    tree.paint()
    value.set(12)
    give(tree, width=value)
    assert tree.bounds("card") == (0, 0, 12, 10)
    value.set("#00ff00")
    give(tree, background=value)
    assert same_as(tree, [box(height=10, background="#00ff00"), box(height=4)])


def test_an_element_described_otherwise_is_stated_once_with_values_of_one_moment():
    seen = []

    class Pair(Kind):
        name = "pair"
        declares = PAINT | {"first", "second"}
        measured = True

        def depends(self, placed):
            seen.append((placed.own["first"], placed.own["second"]))

    pair, count = Pair(), signal(1)
    tree = shown(Element(pair, key="pair", first=count, second=0))
    count.set(2)
    tree.render(Element(pair, key="pair", first=count, second=computed(lambda: count() * 10)))
    tree.paint()
    assert seen == [(1, 0), (2, 20)]


def test_a_set_that_is_refused_leaves_a_write_before_it_to_be_shown():
    fill = signal("#ff0000")
    tree = shown(box(key="card", height=10, background=fill))
    tree.paint()
    fill.set("#00ff00")
    with pytest.raises(ValueError, match="'nonsense'"):
        tree.find("card").set(width="nonsense")
    assert same_as(tree, box(height=10, background="#00ff00"))
    fill.set("#0000ff")
    assert same_as(tree, box(height=10, background="#0000ff"))


def test_set_gives_an_element_a_live_value_and_takes_one_back():
    fill, width = signal("#ff0000"), signal(10)
    tree = shown(box(key="card", height=10, background=fill))
    card = tree.find("card")
    card.set(width=width)
    fill.set("#00ff00")
    width.set(20)
    assert same_as(tree, box(height=10, background="#00ff00", width=20))
    card.set(background="#0000ff")
    assert moved(tree, lambda: fill.set("#ffffff")) == (0, 0)
    assert same_as(tree, box(height=10, background="#0000ff", width=20))
    card.set(width=None)
    assert moved(tree, lambda: width.set(30)) == (0, 0) and tree.bounds("card")[2] == 40
    tree.render(box(key="card", height=10, background=fill))
    assert same_as(tree, box(height=10, background="#ffffff"))


def test_set_gives_a_text_a_live_content_and_takes_it_back():
    word = signal("a")
    tree = shown(text("b", key="word"))
    placed = tree.find("word")
    placed.set(content=word)
    word.set("c")
    tree.lay_out()
    assert placed.shows == "c"
    placed.set(content="d")
    assert moved(tree, lambda: word.set("e")) == (0, 0) and placed.shows == "d"


def test_an_element_that_leaves_is_kept_alive_by_nothing_and_a_write_does_nothing():
    fill, runs = signal("#ff0000"), []
    opacity = computed(lambda: runs.append(fill()) or 1)
    tree = shown(box(box(key="card", background=fill, opacity=opacity)))
    gone = weakref.ref(tree.find("card"))
    tree.render(box())
    gc.collect()
    assert gone() is None
    assert moved(tree, lambda: fill.set("#00ff00")) == (0, 0) and runs == ["#ff0000"]


@pytest.mark.parametrize("let_go", ["emptied", "dropped"])
def test_a_tree_let_go_is_kept_alive_by_nothing_it_followed(let_go):
    fill, runs = signal("#ff0000"), []
    tree = shown(box(key="card", background=fill, opacity=computed(lambda: runs.append(fill()) or 1)))
    gone = weakref.ref(tree.find("card") if let_go == "emptied" else tree)
    if let_go == "emptied":
        tree.render(None)
    else:
        del tree
    gc.collect()
    assert gone() is None
    fill.set("#00ff00")
    assert runs == ["#ff0000"]


def test_an_element_on_its_way_out_leaves_as_it_was_and_follows_again_when_it_comes_back():
    fill = signal("#ff0000")

    def described():
        return box(box(box(key="inside", background=fill, height=10), key="card", ending_style={"opacity": 0},
                       transition="opacity 1s linear"))

    tree = shown(described())
    tree.update(0)
    tree.paint()
    inside = tree.find("inside")
    tree.render(box())
    tree.update(0.25)
    fill.set("#00ff00")
    tree.paint()
    assert inside.own["background"] == "#ff0000"
    tree.render(described())
    assert tree.find("inside") is inside and inside.own["background"] == "#00ff00"
    fill.set("#0000ff")
    tree.update(5)
    tree.update(9)
    assert same_as(tree, described())


def test_what_a_tree_measures_it_does_not_follow(instrument):
    word, runs = signal("ab"), []
    label = computed(lambda: runs.append(1) or word())
    tree = Tree(100, 20, font_family=instrument, font_size=10)
    assert tree.measure(text(label))[0] == pytest.approx(12)
    word.set("abc")
    assert tree.measure(text(label))[0] == pytest.approx(18)
    word.set("abcd")
    assert len(runs) == 2


# -- what is refused ------------------------------------------------------------


@pytest.mark.parametrize("name, good, bad, kind", [
    ("background", "#ff0000", "nonsense", ValueError), ("opacity", 1, "x", TypeError),
    ("width", 10, "nonsense", ValueError),
    ("font_size", 10, "x", ValueError), ("classes", "a", 3, TypeError), ("content", "a", object(), TypeError),
    ("border", "1px solid red", "1px nonsense", ValueError), ("variables", {}, 4, TypeError),
])
def test_a_value_an_element_cannot_take_is_refused_when_it_is_stated_and_leaves_what_there_was(name, good, bad, kind):
    value, fill = signal(good), signal("#101010")
    given = {} if name == "content" else {name: value}
    described = box(text(value if name == "content" else "a", key="card", height=10, **given),
                    box(key="other", background=fill))
    tree = shown(described)
    before = pixels(tree)
    value.set(bad)
    with pytest.raises(kind, match=f"key='card'.*'{name}' follows"):
        tree.paint()
    assert pixels(tree) == before
    fill.set("#202020")
    tree.lay_out()
    assert tree.find("other").own["background"] == "#202020"
    value.set(good)
    tree.paint()
    value.set(bad)
    with pytest.raises(kind, match=f"key='card'.*'{name}' follows"):
        tree.update(1)


def test_what_a_kind_of_a_sketchs_own_cannot_show_is_refused_as_what_an_image_cannot():
    class Swatch(Kind):
        name = "swatch"

        def check_content(self, content):
            if not isinstance(content, str):
                raise TypeError(f"swatch shows the name of a colour, not {content!r}")

        def paint(self, graphics, placed):
            graphics.no_stroke()
            graphics.fill(placed.shows)
            graphics.rect(0, 0, 5, 5)

    swatch, shows = Swatch(), signal("red")
    tree = shown(Element(swatch, content=shows, key="swatch", height=10))
    before = pixels(tree)
    shows.set(4)
    with pytest.raises(TypeError, match="key='swatch'.*'content' follows.*swatch shows the name of a colour, not 4"):
        tree.paint()
    assert pixels(tree) == before
    shows.set("blue")
    assert same_as(tree, Element(swatch, content="blue", height=10))
    for written in (lambda: Element(swatch, content=4), lambda: tree.find("swatch").set(content=4)):
        with pytest.raises(TypeError, match="^swatch shows the name of a colour, not 4"):
            written()


def test_one_value_refused_does_not_keep_another_from_showing():
    fill, width = signal("#ff0000"), signal(10)
    tree = shown(box(key="card", background=fill, width=width, height=10))
    fill.set("nonsense")
    width.set(20)
    with pytest.raises(ValueError, match="'background' follows"):
        tree.lay_out()
    assert tree.bounds("card")[2] == 20 and tree.find("card").own["background"] == "#ff0000"


def test_a_computed_that_raises_is_refused_naming_the_element_and_leaves_what_there_was():
    count = signal(1)
    tree = shown(box(key="card", height=10, width=computed(lambda: 10 / count())))
    count.set(0)
    with pytest.raises(RuntimeError, match="key='card'.*'width' follows.*ZeroDivisionError") as raised:
        tree.lay_out()
    assert isinstance(raised.value.__cause__, ZeroDivisionError)
    assert tree.bounds("card") == (0, 0, 10, 10)
    count.set(2)
    assert tree.bounds("card") == (0, 0, 5, 10)


def test_a_refusal_at_the_mount_leaves_the_tree_to_be_described_again():
    count, runs = signal(0), []
    tree = Tree(40, 20)
    with pytest.raises(RuntimeError, match="'width' follows.*ZeroDivisionError"):
        tree.render(box(box(key="card", background="#ff0000", height=10,
                            width=computed(lambda: runs.append(1) or 10 / count()))))
    assert tree.root is None
    count.set(1)
    assert runs == [1]
    tree.render(box(box(key="card", background="#ff0000", height=10, width=count)))
    assert same_as(tree, box(box(background="#ff0000", height=10, width=1)))


def test_a_set_that_is_refused_follows_nothing_new():
    fill, bad = signal("#ff0000"), signal("nonsense")
    tree = shown(box(key="card", height=10, background=fill))
    with pytest.raises(ValueError, match="'background' follows"):
        tree.find("card").set(background=bad)
    assert moved(tree, lambda: bad.set("#0000ff")) == (0, 0)
    fill.set("#00ff00")
    assert same_as(tree, box(height=10, background="#00ff00"))


def test_a_signal_in_a_signal_is_refused_naming_the_declaration():
    with pytest.raises(TypeError, match="'background' follows.*not another signal"):
        shown(box(background=signal(signal("#ff0000"))))


def test_a_computed_that_asks_the_tree_that_follows_it_to_render_is_refused():
    tree, count = Tree(40, 20), signal(0)
    tree.render(box(height=10, width=computed(lambda: tree.render(None) if count() else 5)))
    count.set(1)
    with pytest.raises(RuntimeError, match="the function of a computed"):
        tree.paint()
    assert tree.root is not None


@pytest.mark.parametrize("described, written", [
    (lambda live: box(background="#ff0000", height=live), int),
    (lambda live: box(live), lambda height: box(background="#ff0000", height=height)),
])
def test_a_watcher_that_asks_the_tree_inside_a_write_is_refused_and_the_tree_goes_on_following(described, written):
    live = signal(written(5))
    tree = shown(described(live), 40, 40)
    asking = Watcher(live, lambda: tree.lay_out())
    asking.read()
    with pytest.raises(RuntimeError, match="while watchers are being told"):
        live.set(written(20))
    asking.close()
    assert pixels(tree) == pixels(shown(described(written(20)), 40, 40))
    live.set(written(30))
    assert pixels(tree) == pixels(shown(described(written(30)), 40, 40))


# -- wherever a tree is shown -----------------------------------------------------


def test_a_tree_shown_inside_another_shows_a_live_value_as_it_is_now():
    fill = signal("#ff0000")
    guest = shown(box(background=fill, height=20), 20, 20)
    host = shown(row(image(guest, key="guest"), box(width=5, height=5, background="#808080")))
    first = pixels(host)
    fill.set("#00ff00")
    assert pixels(host) != first
    assert same_as(host, row(image(shown(box(background="#00ff00", height=20), 20, 20)),
                             box(width=5, height=5, background="#808080")))


def test_a_tree_worn_by_a_world_shows_a_live_value_as_it_is_now(needs_device):
    fill = signal("#ff0000")
    tree = shown(box(background=fill, height=64, width=64), 64, 64)
    worn = world.World(64, 64)

    @sketch(size=(64, 64))
    class Shown:
        def draw(self):
            worn.render(world.scene(world.plane(4, 3, material=world.material(color_texture=tree, unlit=True)),
                                    world.camera((0, 0, 3), (0, 0, 0))))
            return worn

    session = Session(Shown)
    first, again = (session.frame(0).render("device").rgba8() for _ in range(2))
    fill.set("#00ff00")
    assert first == again != session.frame(0).render("device").rgba8()


def test_what_setup_describes_shows_what_update_writes():
    @sketch(size=(40, 20))
    class Described:
        def setup(self):
            self.fill = signal("#ff0000")
            return box(background=self.fill, key="card")

        def update(self):
            if self.context.clock.time >= 1:
                self.fill.set("#00ff00")

    session = Session(Described)
    first = session.frame(0).render("cpu").rgba8()[:3]
    counts = session.context.tree.counts
    last = session.frame(1).render("cpu").rgba8()[:3]
    assert (bytes(first), bytes(last)) == (b"\xff\x00\x00", b"\x00\xff\x00")
    assert (session.context.tree.counts - counts).stated == 1


def test_a_layout_of_a_sketchs_own_is_told_of_a_changed_setting_as_of_one_set():
    class Lanes(Layout):
        """Each element across from the one before it by its lane."""

        @dataclass(frozen=True)
        class Settings:
            lane: float = 0.0

        def __init__(self):
            self.told = []

        def stated(self, placed, before):
            self.told.append((placed.key, getattr(before, "lane", None), getattr(placed.settings, "lane", None)))

        def arrange(self, root, width, height):
            root.place = Place(0, 0, width, height)
            for outermost in root.children:
                outermost.place = Place(10 * outermost.settings.lane, 0, 10, height)

    lane = signal(1)
    told = []
    for by_signal in (True, False):
        layout = Lanes()
        tree = Tree(40, 20, layout=layout)
        tree.render(box(key="card", lane=lane if by_signal else 1))
        assert tree.bounds("card")[0] == 10
        layout.told.clear()
        lane.set(3) if by_signal else tree.find("card").set(lane=3)
        assert tree.bounds("card")[0] == 30
        told.append(layout.told)
    assert told[0] == told[1]


# -- a value that a kind or a layout follows itself -------------------------------


class Followed(Kind):
    """A bar as long as a value no element states, which the kind follows for each element it is painted in."""

    name = "bar"

    def __init__(self, level, measured=False):
        self.level, self.measured, self.painted = level, measured, 0

    def now(self, placed):
        if "level" not in placed.state:
            placed.state["level"] = Watcher(self.level, placed.remeasure if self.measured else placed.repaint)
        return placed.state["level"].read()

    def measure(self, placed, known_width, known_height, width, height):
        return (self.now(placed), 10)

    def paint(self, graphics, placed):
        self.painted += 1
        graphics.no_stroke()
        graphics.fill("#ff0000")
        graphics.rect(0, 0, self.now(placed), 10)


class Lanes(Layout):
    """Each element across from the one before it by a gap that no element states."""

    def __init__(self, gap):
        self.gap = Watcher(gap, self.rearrange)

    def arrange(self, root, width, height):
        root.place, gap = Place(0, 0, width, height), self.gap.read()
        for index, outermost in enumerate(root.children):
            outermost.place = Place(index * gap, 0, 5, 5)


def test_a_kind_that_follows_a_value_has_its_element_painted_again_when_it_changes_and_not_otherwise():
    level = signal(5)
    kind = Followed(level)
    tree = shown(box(Element(kind, height=10), box(height=5, background="#0000ff")))
    assert tree.paint() is tree.paint() and kind.painted == 1
    assert moved(tree, lambda: level.set(20)) == (0, 0) and kind.painted == 2
    assert same_as(tree, box(Element(Followed(signal(20)), height=10), box(height=5, background="#0000ff")))
    level.set(8)
    level.set(9)
    assert same_as(tree, box(Element(Followed(signal(9)), height=10), box(height=5, background="#0000ff")))


def test_a_measured_kind_that_follows_a_value_is_measured_again_when_it_changes():
    level = signal(5)
    tree = shown(row(Element(Followed(level, True), key="bar"),
                     box(key="next", width=3, height=3, background="#0000ff")))
    assert tree.bounds("next")[0] == 5
    assert moved(tree, lambda: level.set(20)) == (0, 1)
    assert tree.bounds("bar") == (0, 0, 20, 10) and tree.bounds("next")[0] == 20
    assert same_as(tree, row(Element(Followed(signal(20), True)), box(width=3, height=3, background="#0000ff")))
    level.set(7)
    assert tree.bounds("next")[0] == 7


def test_a_layout_that_follows_a_value_places_anew_when_it_changes_in_every_tree_it_is_given_to():
    gap = signal(6)
    layout = Lanes(gap)
    trees = [shown([box(key="a"), box(key="b", background="#ff0000")], layout=layout) for _ in range(2)]
    assert [tree.bounds("b")[0] for tree in trees] == [6, 6]
    for tree in trees:
        assert moved(tree, lambda: gap.set(gap.peek() + 6)) == (0, 1)
        assert same_as(tree, [box(), box(background="#ff0000")], layout=Lanes(signal(gap.peek())))
    assert moved(trees[0], lambda: None) == (0, 0)


def test_a_layout_does_not_keep_a_tree_it_was_given_to():
    layout = Lanes(signal(6))
    gone = weakref.ref(shown(box(), layout=layout))
    gc.collect()
    assert gone() is None
    layout.rearrange()


def test_an_element_asked_to_be_painted_again_while_it_is_painted_is_at_the_next_painting():
    level = signal(5)

    class Written(Followed):
        """A bar whose value is written once more as it is painted."""

        def paint(self, graphics, placed):
            super().paint(graphics, placed)
            level.set(20)

    kind = Written(level)
    tree = shown(Element(kind, height=10))
    tree.paint()
    assert same_as(tree, box(box(width=20, height=10, background="#ff0000"))) and kind.painted == 2
    assert tree.paint() is tree.paint() and kind.painted == 2


def test_an_element_no_longer_mounted_is_asked_nothing():
    level = signal(5)
    for measured in (False, True):
        tree = shown(box(Element(Followed(level, measured), key="bar", height=10)))
        tree.paint()
        bar = tree.find("bar")
        tree.render(box())
        assert moved(tree, lambda: level.set(level.peek() + 1)) == (0, 0)
        bar.repaint()
        bar.remeasure()
        assert moved(tree, lambda: None) == (0, 0)


def test_a_kind_that_raises_as_it_is_measured_anew_is_asked_again():
    class Counted(Kind):
        name = "counted"
        measured = True
        size = 5

        def depends(self, placed):
            return 10 // self.size

        def measure(self, placed, *room):
            return (self.size, 5)

    kind = Counted()
    tree = shown(row(Element(kind, key="counted")))
    assert tree.bounds("counted")[2] == 5
    kind.size = 0
    tree.find("counted").remeasure()
    for ask in (tree.paint, tree.lay_out):
        with pytest.raises(ZeroDivisionError):
            ask()
    kind.size = 8
    assert tree.bounds("counted")[2] == 8


# -- kept equals fresh ---------------------------------------------------------------


class Given(Mapping):
    """Declarations as they are read when a call is given them: with signals in them, or with their present values."""

    def __init__(self, live, stated):
        self.live, self.stated = live, stated

    def __getitem__(self, name):
        value = self.live.given(self.stated[name])
        if name == "classes" and self.live.present and value.__class__ is list:
            # A live class among several names any number of them, and one that is written names one.
            names, conditions = value[:-1], value[-1]
            return " ".join(filter(None, (*names, *(each for each, holds in conditions.items() if holds))))
        return value

    def __iter__(self):
        return iter(self.stated)

    def __len__(self):
        return len(self.stated)


class Live(Description):
    """A random description with live values at random places in it, written at random."""

    def __init__(self, seed, layout):
        self.signals, self.present = {}, False
        source = random.Random(seed)

        def with_live(name, values):
            followed = signal(source.choice(values))
            self.signals[followed] = values
            found = [followed, computed(lambda: followed())]
            if name in ("padding", "margin", "border_width"):
                sides = [value for value in values if not isinstance(value, (tuple, list))]
                one = signal(source.choice(sides))
                self.signals[one] = sides
                found.append((one, 2))
            if name == "variables":
                accent = signal("#ff8000")
                self.signals[accent] = ["#ff8000", "#0080ff", None, var("word", "#ffffff")]
                found.append({"accent": accent, "gutter": 3})
            if name == "classes":
                holds = signal(True)
                self.signals[holds] = [True, False, 0, 2]
                found += [["dim", followed, {}], ["dim", {"lit": holds}]]
            if name == "stylesheet":
                found += [[values[0], followed], [computed(lambda: followed() if followed() is not values[1] else None),
                                                  values[2]]]
            return [*values, *found]

        self.SETTINGS = {layout: {name: with_live(name, values) for name, values in self.SETTINGS[layout].items()}}
        self.PAINT = {name: with_live(name, values) for name, values in self.PAINT.items()}
        self.word = signal("steady")
        self.signals[self.word] = ["steady", "a longer word", 7, None, span("spanned", color="#00ff00")]
        super().__init__(seed, layout, frozenset({"stylesheet"}))

    def node(self, depth):
        found = super().node(depth)
        if found.kind == "text" and self.random.random() < 0.4:
            found.shows = self.random.choice([self.word, span("so ", self.word, "!", font_size="1.2em")])
        return found

    def given(self, value):
        if not self.present:
            return value
        if type(value) in (sigil.signals.Signal, sigil.signals.Computed):
            return value.peek()
        if isinstance(value, (tuple, list)):
            return type(value)(map(self.given, value))
        if isinstance(value, dict):
            return {name: self.given(part) for name, part in value.items()}
        return value

    def element(self, node):
        declared, shows = node.declared, node.shows
        node.declared = Given(self, declared)
        if self.present:
            node.shows = (span("so ", self.word.peek(), "!", font_size="1.2em")
                          if isinstance(shows, type(span())) and self.word in shows.parts else self.given(shows))
        try:
            return super().element(node)
        finally:
            node.declared, node.shows = declared, shows

    def restated(self, names, *others):
        return Given(self, super().restated(names, *others))

    def write(self, several=4):
        for followed in self.random.sample(list(self.signals), several):
            followed.set(self.random.choice(self.signals[followed]))

    def afresh(self, family):
        """A tree made afresh from what is described and done, with each signal's present value where it stands."""
        self.present = True
        try:
            return self.tree(family)
        finally:
            self.present = False


def test_a_tree_of_live_values_paints_the_very_pixels_of_one_made_afresh_with_their_present_values(instrument):
    restated = 0
    for seed in range(240):
        described = Live(seed, Stacked if seed % 4 == 0 else BoxLayout)
        live = described.tree(instrument)
        for number in range(8):
            if number % 2:
                # As a sketch does it: what is written has not been shown when the tree is described or set. All
                # of it is, since few steps change what an element that follows a signal is given.
                described.write(len(described.signals))
                described.step(live)
            else:
                described.step(live)
                before = live.counts.stated
                described.write()
                live.lay_out()
                restated += live.counts.stated - before
            if number % 3 == 1:
                assert picture(live) == picture(described.afresh(instrument)), (seed, number)
    assert restated > 1000


def picture(tree):
    return bytes(_native.render_cpu(tree.paint(), 320, 240, 1.0, None, True).rgba8())
