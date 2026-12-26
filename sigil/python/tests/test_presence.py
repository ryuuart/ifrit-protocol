"""Elements that enter, leave and change over time."""

import gc
import math
import random
import weakref

import pytest

from sigil import sketch
from sigil.elements import BoxLayout, Shadow, Span, Tree, box, row, rule, span, text
from sigil.painter import Painter
from sigil.session import Session

from conftest import boxed


def shown(tree, description, seconds):
    """Describes a tree and tells it the time, as a frame does."""
    tree.render(description)
    tree.update(seconds)
    return tree


def own(tree, name, key="a"):
    return tree.find(key).own.get(name)


def test_a_changed_declaration_passes_through_the_values_between_and_ends_as_stated():
    tree = Tree(100, 100)
    a = lambda opacity: box(key="a", opacity=opacity, transition="opacity 1s linear")
    shown(tree, a(0.0), 5.0)
    assert own(tree, "opacity") == 0.0  # nothing it changes from, so it is there at once
    tree.render(a(1.0))
    assert own(tree, "opacity") == 0.0  # until the time is told, what it changes from
    assert [round(own(shown(tree, a(1.0), 6.0 + at), "opacity"), 6) for at in (0.0, 0.25, 0.5, 1.0, 9.0)] == [
        0.0, 0.25, 0.5, 1.0, 1.0]


def test_a_radius_in_percent_changes_through_percentages_and_none_and_a_length_have_nothing_between():
    def half(start, end):
        tree = Tree(100, 100)
        for value, at in ((start, 0.0), (end, 0.0), (end, 0.5)):
            shown(tree, box(key="a", transition="1s linear", border_radius=value), at)
        return own(tree, "border_radius")

    assert half("20%", "50%") == ((0.35, True),) * 4 and half(None, "50%") == ((0.25, True),) * 4
    assert half(("50%", 8), (0, 4)) == ((0.25, True), 6.0, (0.25, True), 6.0)
    assert half("20%", 8) == 8.0


def test_a_transition_of_a_flex_is_of_the_three_it_states():
    def widths(share, seconds):
        shown(tree, row(box(key="a", flex=share, transition="flex 1s linear"), box(key="b", flex=1)), seconds).lay_out()
        return [tree.find(key).place.width for key in "ab"]

    tree = Tree(100, 10)
    assert widths(1, 5.0) == [50, 50] == widths(3, 6.0)
    assert widths(3, 6.5) == [67, 33] and widths(3, 7.0) == [75, 25]


def test_each_kind_of_value_is_mixed_and_what_has_nothing_between_changes_at_once():
    shadow = Shadow(0, 8, blur=4, color="#000000")
    cases = {
        "translate_x": (0, "50%", (0.25, True)),
        "translate_y": ("1em", 0, (8.0, False)),
        "rotate": (None, "90deg", math.pi / 4),
        "scale": (None, 3, 2.0),
        "transform_origin": (("0%", "0%"), ("100%", "50%"), ((0.5, True), (0.25, True))),
        "border_radius": (0, (8, 4, 0, 0), (4.0, 2.0, 0.0, 0.0)),
        "background": ("#000000", "#ffffff", (0.5, 0.5, 0.5, 1.0)),
        "border_color": (None, "white", (0.5, 0.5, 0.5, 1.0)),
        "box_shadow": (None, shadow, (Shadow(0, 4, blur=2, color=(0, 0, 0, 0.5)),)),
        "stroke_dasharray": ((0, 4), (4, 8), (2.0, 6.0)),
        "mix_blend_mode": ("normal", "multiply", "multiply"),
        "opacity": (None, 0, 0.5),
        # Of the type in force and of the layout's settings.
        "font_weight": (400, 800, 600.0),
        "letter_spacing": (None, 2, 1.0),
        "font_size": (10, "30px", 20.0),
        "width": (10, "30px", "20px"),
        "height": ("auto", 30, "30px"),
        "padding": (8, "16px 8px", "12px 8px 12px 8px"),
        "margin_top": (None, 10, "5px"),
        "left": ("0", "50%", "25%"),
        "flex_grow": (None, 1, "0.5"),
        "grid_template_columns": ("1fr 1fr", "1fr 3fr", "1fr 2fr"),
        "z_index": (0, 4, "2"),
    }
    for name, (start, end, half) in cases.items():
        tree = Tree(100, 100)
        for value, at in ((start, 0.0), (end, 0.0), (end, 0.5)):
            shown(tree, box(key="a", transition="1s linear", **{name: value}), at)
        placed = tree.find("a")
        found = placed.own.get(name, placed.inherited.get(name, getattr(placed.settings, name, None)))
        assert found == (pytest.approx(half) if isinstance(half, float) else half), name


def test_a_value_with_nothing_between_changes_half_way_where_it_is_allowed_to():
    tree = Tree(100, 100)
    seen = []
    for blend, display, at in (("normal", "flex", 0.0), ("multiply", "none", 0.0), ("multiply", "none", 0.4),
                               ("multiply", "none", 0.6), ("multiply", "none", 1.0)):
        shown(tree, box(key="a", mix_blend_mode=blend, display=display, transition="1s linear allow-discrete"), at)
        seen.append((own(tree, "mix_blend_mode"), tree.find("a").settings.display))
    assert seen == [("normal", "flex"), ("normal", "flex"), ("normal", "flex"), ("multiply", "flex"),
                    ("multiply", "none")]


def test_a_colour_that_comes_from_transparent_is_the_colour_all_the_way():
    tree = Tree(100, 100)
    for fill, at in ((None, 0.0), ("#ff0000", 0.0), ("#ff0000", 0.5)):
        shown(tree, box(key="a", background=fill, transition="background 1s linear"), at)
    assert own(tree, "background") == pytest.approx((1.0, 0.0, 0.0, 0.5))


def test_the_properties_are_lists_and_the_shorthand_states_them_all():
    whole = box(transition="opacity 300ms ease-out 1s, translate-x 2s cubic-bezier(0.2, 0, 0, 1)")
    apart = box(transition_property=("opacity", "translate_x"), transition_duration=(0.3, "2s"),
                transition_timing_function=("ease-out", "cubic-bezier(0.2, 0, 0, 1)"), transition_delay="1s, 0s",
                transition_behavior=("normal", "normal"))
    assert whole == apart
    # A shorter list is repeated, and a name states what it is the whole of.
    tree = Tree(100, 100)
    for value, at in ((0, 0.0), (8, 0.0), (8, 0.5)):
        shown(tree, box(key="a", translate_x=value, rotate=value, scale=1 + value, blur=value,
                        transition_property="translate, rotate, transform", transition_duration="1s, 2s",
                        transition_timing_function="linear"), at)
    assert (own(tree, "translate_x"), own(tree, "rotate"), own(tree, "blur")) == ((4.0, False), 4.0, 8.0)
    for wrong in ("opacity 1s 2s 3s", "opacity ease linear", "opacity width 1s", "opacity -1s", ""):
        with pytest.raises(ValueError, match="'transition' takes"):
            box(transition=wrong)
    with pytest.raises(ValueError, match="declares no 'opactiy'"):
        Tree(10, 10).render(box(transition="opactiy 1s"))


def test_a_change_of_mind_starts_from_where_the_value_is_and_one_turned_back_takes_as_long_as_it_had():
    a = lambda opacity: box(key="a", opacity=opacity, transition="opacity 1s linear")
    tree = Tree(100, 100)
    for value, at in ((0.0, 0.0), (1.0, 0.0)):
        shown(tree, a(value), at)
    assert own(shown(tree, a(0.0), 0.4), "opacity") == pytest.approx(0.4)
    assert own(shown(tree, a(0.0), 0.6), "opacity") == pytest.approx(0.2)
    assert own(shown(tree, a(0.0), 0.8), "opacity") == 0.0
    # To a third value it takes the whole time, from where it is.
    for value, at in ((1.0, 1.0), (0.1, 1.5)):
        shown(tree, a(value), at)
    assert own(tree, "opacity") == pytest.approx(0.5)
    assert own(shown(tree, a(0.1), 2.0), "opacity") == pytest.approx(0.3)


def test_a_moving_width_moves_what_stands_beside_it_and_moving_type_reaches_what_is_inside():
    tree = Tree(200, 100)
    for wide, at in ((20, 0.0), (60, 0.0), (60, 0.5)):
        shown(tree, box(box(key="a", width=wide, transition="width 1s linear"), box(key="b", width=10),
                        flex_direction="row", height=10), at)
    assert tree.bounds("b")[0] == 40.0
    tree = Tree(200, 100)
    for size, at in ((10, 1.0), (30, 1.0), (30, 1.5)):
        # What is inside states a transition of its own, and follows the type it is in.
        shown(tree, box(text("a", key="a", transition="all 5s"), font_size=size, transition="font_size 1s linear"), at)
    assert tree.find("a").inherited["font_size"] == 20.0


def test_a_length_in_ems_is_times_the_size_its_type_has_come_to():
    tree = Tree(200, 100)
    for size, at in ((10, 0.0), (20, 0.0), (20, 0.5), (20, 1.0)):
        shown(tree, text("a ", span("b", font_size="2em"), key="a", font_size=size, width="4em", letter_spacing="0.1em",
                         border_radius="1em", transition="font_size 1s linear"), at)
        placed, now = tree.find("a"), 10 + 10 * at if size == 20 else 10
        assert (placed.inherited["font_size"], placed.inherited["letter_spacing"], placed.own["border_radius"],
                placed.settings.width) == (now, now / 10, now, f"{4 * now:g}px")
        assert placed.shows == Span("a ", span("b", font_size=2 * now))


def test_an_element_enters_from_its_starting_style_whether_it_or_a_rule_states_it():
    stylesheet = [rule(".card", transition="1s linear", starting_style=dict(opacity=0, translate_y=20)),
             rule(".low", starting_style=dict(translate_y=40))]
    for card in (box(key="a", classes="card low", opacity=0.8),
                 box(key="a", opacity=0.8, transition="1s linear", starting_style=dict(opacity=0, translate_y=40))):
        tree = Tree(100, 100, stylesheet=stylesheet)
        shown(tree, None, 0.0)
        shown(tree, card, 1.0)
        assert (own(tree, "opacity"), own(tree, "translate_y")) == (0.0, (40.0, False))
        tree.update(1.5)
        assert (own(tree, "opacity"), own(tree, "translate_y")) == (pytest.approx(0.4), (20.0, False))
        tree.update(2.0)
        assert (own(tree, "opacity"), own(tree, "translate_y")) == (0.8, None)
        # It is there now, and does not enter again.
        assert own(shown(tree, card, 3.0), "opacity") == 0.8


def test_a_declaration_taken_back_in_a_starting_or_an_ending_style_is_not_stated_at_that_moment():
    tree = Tree(100, 100, color="#ffffff", stylesheet=[rule(".card", padding=8, opacity=0.5)])
    card = box(key="a", classes="card", width=40, height=40, color="#000000", padding_left=12, transition="1s linear",
               starting_style=dict(opacity=None, padding=None, color=None),
               ending_style=dict(opacity=None, padding_left=None))
    shown(tree, None, 0.0)
    shown(tree, card, 1.0)
    held = tree.find("a")
    assert (own(tree, "opacity"), held.padding, held.inherited["color"]) == (1, (0, 0, 0, 0), (1, 1, 1, 1))
    tree.update(1.5)
    assert own(tree, "opacity") == pytest.approx(0.75)
    tree.update(2.0)
    assert (own(tree, "opacity"), held.padding, held.inherited["color"]) == (0.5, (8, 8, 8, 12), "#000000")
    shown(tree, None, 3.0)
    tree.update(3.5)
    assert held.leaving and (held.own["opacity"], held.padding) == (pytest.approx(0.75), (8, 8, 8, 10))
    tree.update(5.0)
    assert not held.leaving and held.parent is None


def test_a_side_no_longer_stated_changes_to_what_every_sides_comes_to():
    ways = [(dict(padding=(8, 6), padding_left=12), dict(padding=(8, 6)), 9), (dict(padding_left=12), dict(padding=4), 8),
            (dict(padding=4), dict(padding=4, padding_left=12), 8), (dict(padding_left=12), {}, 6),
            (dict(padding=(1, 2, 3, 8), padding_left=12), dict(padding=(1, 2, 3, 8)), 10)]
    for before, after, half in ways:
        tree = Tree(100, 100)
        shown(tree, box(key="a", width=60, height=60, transition="1s linear", **before), 0.0)
        shown(tree, box(key="a", width=60, height=60, transition="1s linear", **after), 1.0)
        tree.update(1.5)
        assert tree.find("a").padding[3] == half, (before, after)


ROW = dict(width=10, height=10, transition="opacity 1s linear", ending_style=dict(opacity=0))


def test_an_element_leaves_in_its_place_and_is_let_go_once_it_has():
    tree = Tree(100, 100)
    shown(tree, [box(key=name, **ROW) for name in "abc"], 0.0)
    b = tree.find("b")
    shown(tree, [box(key=name, **ROW) for name in "ac"], 1.0)
    tree.update(1.5)
    assert b.leaving and b.own["opacity"] == 0.5 and tree.root.children[1] is b
    assert tree.bounds("c")[1] == 20.0
    # No question of the description finds it.
    assert tree.find("b") is None and tree.hit_test(5, 15) is None
    tree.update(2.0)
    assert not b.leaving and b.parent is None and tree.bounds("c")[1] == 10.0 and len(tree) == 3


def test_what_an_element_holds_follows_the_type_it_leaves_in_at_once_or_over_time():
    tree = Tree(100, 100, color="#ffffff")

    def described(held, transition):
        return held and box(box(text("a", key="inside"), key="between"), key="a", height=10, transition=transition,
                            ending_style=dict(opacity=0, color="#000000", font_size=8))

    shown(tree, described(True, "opacity 1s linear"), 0)
    inside = tree.find("inside")
    shown(tree, described(False, "opacity 1s linear"), 1)
    assert inside.color == inside.parent.color == "#000000" and inside.inherited["font_size"] == 8
    shown(tree, described(True, "1s linear"), 1)
    tree.update(5)
    assert tree.find("inside") is inside and inside.color == "#ffffff"
    shown(tree, described(False, "1s linear"), 5)
    tree.update(5.5)
    assert inside.color == inside.parent.parent.color == (0.5, 0.5, 0.5, 1.0) and inside.inherited["font_size"] == 12


def test_an_element_that_leaves_out_of_the_flow_stands_where_it_stood():
    gone = {**ROW, "ending_style": dict(opacity=0, position="absolute")}
    for around in ({}, {"position": "relative"}):
        tree = Tree(100, 100, padding=5)
        for names, at in (("abc", 0.0), ("ac", 1.0)):
            shown(tree, box((box(key=name, margin_left=3, **gone) for name in names), margin=7, border_width=2,
                            **around), at)
            if at == 0.0:
                b = tree.find("b")
                stood = boxed(b)
        tree.update(1.5)
        assert b.leaving and boxed(b) == stood and tree.bounds("c")[1] == stood[1]


def test_an_element_with_a_key_described_again_as_it_leaves_turns_back_and_one_without_is_another():
    tree = Tree(100, 100)
    for keyed in (True, False):
        row = box(key="a" if keyed else None, **ROW)
        shown(tree, row, 0.0)
        first = tree.root.children[0]
        shown(tree, None, 1.0)
        shown(tree, row, 1.25)
        assert (first in tree.root.children[:1] and not first.leaving) is keyed
        assert first.own["opacity"] == 0.75
        tree.update(1.5)
        assert first.own.get("opacity") == (None if keyed else 0.5)
        shown(tree, None, 9.0), tree.update(20.0)


def test_an_element_with_nothing_stated_for_its_leaving_is_let_go_in_the_same_render():
    tree = Tree(100, 100)
    tree.render(box(box(key="inside", **ROW), key="a"))
    a, inside = tree.find("a"), tree.find("inside")
    tree.render(None)
    assert a.parent is None and inside.parent is None and len(tree) == 1
    gone = weakref.ref(a)
    gc.disable()
    try:
        del a, inside
        assert gone() is None
    finally:
        gc.enable()


def test_a_tree_painted_with_no_clock_shows_what_is_stated():
    tree = Tree(100, 100)
    for opacity in (0.0, 1.0):
        tree.picture(box(key="a", opacity=opacity, transition="opacity 1s", starting_style=dict(opacity=0.5),
                         ending_style=dict(opacity=0)))
        assert own(tree, "opacity") == opacity
    tree.render(None)
    tree.paint()
    assert len(tree) == 1


def test_nothing_is_stated_or_painted_again_once_nothing_changes():
    tree = Tree(100, 100)
    description = box(box(key="a", background="#ff0000", width=10, height=10, transition="opacity 1s",
                          starting_style=dict(opacity=0)))
    tree.render(description)
    moving = [Painter(at).paint(tree) for at in (0.0, 0.5, 1.0)]
    assert moving[0] is not moving[1] is not moving[2]
    before = tree.counts
    assert Painter(1.5).paint(tree) is Painter(2.0).paint(tree)
    after = tree.counts
    assert (after.stated, after.arranged) == (before.stated, before.arranged)


def test_what_changes_and_what_leaves_go_on_in_a_part_described_again_as_it_was():
    def described(opacity, held):
        return box(box(box(key="a", opacity=opacity, transition="opacity 1s linear"),
                       held and box(key="b", opacity=1, transition="opacity 1s linear", ending_style=dict(opacity=0)),
                       key="inner"), key="outer")

    for kept in (None, described(1.0, False)):
        tree = Tree(100, 100)
        shown(tree, described(0.0, True), 0.0)
        shown(tree, described(1.0, False), 1.0)
        leaving = tree.find("inner").children[1]
        before = tree.counts
        for at in (0.25, 0.5):
            shown(tree, kept or described(1.0, False), 1.0 + at)
            assert (own(tree, "opacity"), leaving.leaving, leaving.own["opacity"]) == (at, True, 1.0 - at)
        assert (tree.counts - before).stated == 0
        # Described again before it has gone it turns back, and what it left with is not taken for what it has.
        shown(tree, described(1.0, True), 1.5)
        shown(tree, described(1.0, True), 3.0)
        assert tree.find("b") is leaving and leaving.own["opacity"] == 1
        shown(tree, kept or described(1.0, False), 4.0)
        shown(tree, kept or described(1.0, False), 5.0)
        assert [child.key for child in tree.find("inner").children] == ["a"]


def test_what_was_given_beside_an_element_that_leaves_is_each_known_as_what_it_was_given_to():
    red, blue = box(background="#ff0000"), box(background="#0000ff")

    def described(leaves, *held):
        return box(leaves and box(key="b", opacity=1, transition="opacity 1s", ending_style=dict(opacity=0)), *held,
                   key="inner")

    tree = Tree(100, 100)
    tree.render(described(True, box(background="#ff0000"), box(background="#0000ff")))
    tree.render(described(False, box(background="#ff0000"), box(background="#0000ff")))
    tree.render(described(False, red, blue))
    # Neither has a key, so the one left is the first of the two, and is blue.
    tree.render(described(False, blue))
    assert [(child.leaving, child.own.get("background")) for child in tree.find("inner").children] == [
        (True, None), (False, "#0000ff")]


def test_a_sketch_shows_its_transitions_on_its_own_clock():
    @sketch(size=(40, 40))
    class Fading:
        def setup(self):
            self.tree = Tree(40, 40)

        def draw(self):
            present = self.context.clock.time >= 0.5
            self.tree.render(present and box(key="a", width=40, height=40, background="#ffffff",
                                             transition="opacity 1s linear", starting_style=dict(opacity=0)))
            return self.tree

    session = Session(Fading)
    levels = [session.run_to(at).render("cpu").pixel(20, 20)[3] for at in (0.4, 1.0, 2.0)]
    assert levels[0] == 0 and abs(levels[1] - 128) <= 3 and levels[2] == 255


def _described(chance, depth=0):
    """A description drawn by chance, whose elements change, enter, leave and turn back."""
    values = {"opacity": (0, 0.5, 1), "width": (10, 40, "50%"), "height": (8, 20), "translate_x": (0, 10, "50%"),
              "background": ("#ff0000", "transparent", None), "font_size": (8, "2em"), "color": ("#ffffff", "#00ff00"),
              "padding": (0, "4px 8px"), "z_index": (0, 3), "margin_top": (2, "1em"), "rotate": (0, "90deg"),
              "position": (None, "relative", "absolute"), "border_width": (0, 2)}

    def some(most):
        return {name: chance.choice(values[name]) for name in chance.sample(sorted(values), chance.randint(0, most))}

    children = []
    for key in chance.sample("abcde", chance.randint(0, 4)):
        declared = some(5)
        if chance.random() < 0.7:
            declared["transition"] = chance.choice(("1s", "opacity 1s, width 2s 0.5s", "all 0.5s steps(3)", "color 1s"))
        if chance.random() < 0.4:
            declared["starting_style"] = some(3)
        if chance.random() < 0.5:
            declared["ending_style"] = some(3)
        inside = [text("word"), *_described(chance, depth + 1)] if depth < 2 else [text("word")]
        children.append(box(inside, key=chance.choice((key, None)), **declared))
    return children


def test_once_everything_has_changed_a_tree_is_the_one_its_description_makes_afresh():
    def standing(placed):
        own = {name: value for name, value in placed.own.items() if value is not None}
        return (placed.key, boxed(placed), own, placed.inherited, placed.settings,
                [standing(child) for child in placed.children])

    for seed in range(40):
        chance = random.Random(seed)
        tree, now = Tree(200, 200), 0.0
        for _ in range(12):
            description = _described(chance)
            tree.render(description)
            if chance.random() < 0.8:
                now += chance.choice((0.0, 0.1, 0.7))
                Painter(now).paint(tree)
        tree.update(now), tree.update(now + 100.0)
        afresh = Tree(200, 200)
        afresh.render(description)
        afresh.update(0.0), afresh.update(100.0)
        assert standing(tree.root) == standing(afresh.root), seed
        assert len(tree) == len(afresh) and not tree._moving
        assert tree.paint().transcript() == afresh.paint().transcript(), seed


def test_a_value_on_its_way_is_painted_at_every_moment_of_the_way():
    """Its first frame and its last among them, and those where an easing carries it past either end."""
    changes = {
        "border_radius": [(0, (12, 2)), (None, ("8px", "8px", 0, 0))],
        "aspect_ratio": [(0.5, 4), (1, 2.5)], "width": [(2, 40)], "padding": [(0, 10)], "font_size": [(4, 20)],
        "line_height": [(0.2, 2)], "flex_grow": [(0, 1)], "gap": [(0, 5)], "blur": [(0, 3)],
    }
    for name, pairs in changes.items():
        for start, end in [turned for pair in pairs for turned in (pair, pair[::-1])]:
            for easing in ("linear", "elastic-in", "cubic-bezier(0.3, -3, 0.6, 4)"):
                for cut in (None, "bevel"):
                    tree = Tree(100, 100)
                    element = lambda value: box(text("a"), key="a", **{
                        "width": 40, "background": "red", "corner_shape": cut, "transition": f"1s {easing}",
                        name: value})
                    shown(tree, element(start), 0.0)
                    tree.render(element(end))
                    for moment in range(21):
                        Painter(moment / 20).paint(tree)


def test_a_count_on_its_way_passes_through_whole_numbers():
    for name, start, end in (("column_count", 2, 4), ("orphans", 1, 3), ("widows", 1, 3)):
        tree = Tree(200, 100)
        element = lambda value: text("one two three four five six", key="a", transition="1s linear",
                                     **{"width": 90, "column_count": 2, name: value})
        shown(tree, element(start), 0.0)
        tree.render(element(end))
        found = []
        for at in (0.0, 0.2, 0.3, 0.7, 0.8, 1.0):
            Painter(at).paint(tree)
            found.append(getattr(tree.find("a").settings, name))
        assert found == [start, start, start + 1, start + 1, end, end] and {type(each) for each in found} == {int}, name


def test_an_element_that_leaves_out_of_the_flow_stands_where_it_stood_whether_or_not_that_was_asked():
    found = []
    for asked in (False, True):
        tree = Tree(100, 100)
        above = box(width=20, height=30)
        shown(tree, [above, box(key="a", width=20, height=10, transition="1s",
                                ending_style=dict(position="absolute", opacity=0))], 0.0)
        placed = tree.find("a")
        if asked:
            tree.lay_out()
        shown(shown(tree, [above], 0.0), [above], 0.5)
        found.append(boxed(placed))
    assert found == [(0, 30, 20, 10)] * 2


class Ordered(BoxLayout):
    """Boxes that note each time an element's children are given to them in order."""

    def __init__(self):
        super().__init__()
        self.orders = []

    def ordered(self, placed):
        self.orders.append(len(placed.children))
        super().ordered(placed)


def test_a_thousand_elements_that_have_left_in_one_frame_are_taken_out_with_one_order():
    tree = Tree(100, 100, layout=Ordered())
    stays = box(box(key="stays", height=4), key="other")

    def described(count):
        rows = [box(box(key=("inside", index), height=1), key=index, height=1, transition="opacity 1s", ending_style={"opacity": 0})
                for index in range(count)]
        return [box(rows, key="list", height=20), stays]

    shown(tree, described(1000), 0)
    shown(tree, described(0), 1)
    assert len(tree.find("list").children) == 1000 and tree.find(7) is None is tree.find(("inside", 7))
    tree.layout.orders.clear()
    tree.update(3)
    assert tree.layout.orders == [0] and len(tree) == 4
    assert [child.key for child in tree.root.children] == ["list", "other"] and tree.bounds("stays")[1] == 20


def test_an_element_and_one_in_it_that_have_left_in_the_same_frame_go_together():
    tree = Tree(100, 100)
    leaves = dict(transition="opacity 1s", ending_style={"opacity": 0})
    held = lambda *inside: box(box(*inside, key="outer", **leaves), key="page")
    shown(tree, held(box(key="inner", height=4, **leaves), box(key="late", height=4, **leaves)), 0)
    shown(tree, held(box(key="late", height=4, **leaves)), 1)
    shown(tree, box(key="page"), 1)
    assert len(tree) == 5
    tree.update(2)
    assert len(tree) == 2 and tree.find("page").children == []


def test_an_ending_style_says_how_the_element_changes_as_it_leaves():
    """A list that enters first to last and leaves last to first."""
    def item(index):
        return box(key=str(index), opacity=1, transition=f"opacity 1s linear {index}s", starting_style=dict(opacity=0),
                   ending_style=dict(opacity=0, transition_delay=2 - index))

    tree = Tree(100, 100)
    items = [item(index) for index in range(3)]
    shown(tree, items, 0.0)
    assert [own(shown(tree, items, 1.5), "opacity", str(index)) for index in range(3)] == [1.0, 0.5, 0.0]
    held = [tree.find(str(index)) for index in range(3)]
    shown(tree, items, 9.0)
    shown(tree, [], 10.0)
    tree.update(11.5)
    assert [placed.own["opacity"] for placed in held] == [1.0, 0.5, 0.0]

    whole = box(key="a", opacity=1, ending_style=dict(opacity=0, transition="opacity 1s linear"))
    tree = shown(Tree(100, 100), whole, 0.0)
    held = tree.find("a")
    shown(tree, [], 1.0)
    tree.update(1.25)
    assert held.leaving and held.own["opacity"] == 0.75
    with pytest.raises(TypeError, match="'starting_style' takes declarations that can change, and 'transition_delay'"):
        box(starting_style=dict(transition_delay=1))
    with pytest.raises(ValueError, match="declares no 'opcity'"):
        shown(Tree(100, 100), box(ending_style=dict(opacity=0, transition="opcity 1s")), 0.0)
