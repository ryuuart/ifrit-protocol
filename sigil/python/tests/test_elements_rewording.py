"""Texts changing inside decorated elements: what a tree keeps of the elements round them is what one made afresh paints."""

import random
from dataclasses import dataclass

import pytest

from sigil import _native
from sigil.elements import (BoxLayout, BoxSettings, Element, Kind, Layout, Place, Shadow, Tree, box,
                            linear_gradient, paint, row, rule, span, text, var)
from sigil.elements.fill import ConicGradient, LinearGradient, RadialGradient
from sigil.signals import signal

from conftest import Lamp
from test_random_trees import Description, Stacked


def shown(tree):
    """A tree's picture twice over: its pixels, and the text of everything recorded in it."""
    painted = tree.paint()
    return (bytes(_native.render_cpu(painted, int(tree.width), int(tree.height), 1.0, None, True).rgba8()),
            painted.transcript())


@pytest.fixture
def boxes(monkeypatch):
    """The keys of the elements whose own box was drawn, in order."""
    drawn, usual = [], paint.box
    monkeypatch.setattr(paint, "box", lambda graphics, placed: drawn.append(placed.key) or usual(graphics, placed))
    return drawn


STYLESHEET = [rule(".card", padding=6, gap=2, background="#203040", border_width=1, border_color="#5a6b7d",
                   border_radius=8),
         rule(".raised", box_shadow=Shadow(0, 4, 12, color="#00000066")), rule(".lit", background="#804020")]


def card(words, **declared):
    return box(text(words, key="words"), text("steady"), **{"key": "card", "classes": "card raised", **declared})


def tree_of(*described, **declared):
    tree = Tree(160, 100, **{"stylesheet": STYLESHEET, "font_size": 10, "color": "#e0e0e0", **declared})
    for description in described:
        tree.render(description)
        tree.paint()
    return tree


# -- the box of an element something in which changed ---------------------------------


def test_a_box_is_drawn_no_more_while_only_what_is_in_it_changes_and_again_once_it_is_another(boxes):
    tree = tree_of(*(box(card(f"words {number}", width=100)) for number in range(3)))
    assert boxes.count("card") == 1
    for number in range(3, 6):
        tree.render(box(card(f"words {number}", width=100)))
        assert shown(tree) == shown(tree_of(box(card(f"words {number}", width=100))))
    del boxes[:]
    for number, declared in enumerate((dict(background="#ff0000"), dict(classes="card lit"), dict(width=110),
                                       dict(height=60),
                                       dict(height=60, border_width=3), dict(border_radius=2), dict(border_color="currentcolor"),
                                       dict(border_color="currentcolor", color="#ff0000"),
                                       dict(box_shadow=Shadow(2, 2, 3)), dict(corner_shape="bevel"))):
        for again in range(4):
            description = box(card(f"words {number} {again}", **{"width": 100, **declared}))
            tree.render(description)
            before = len(boxes)
            tree.paint()
            assert boxes[before:].count("card") == (again < 1), (declared, again)
            assert shown(tree) == shown(tree_of(description)), (declared, again)


def test_a_color_from_the_element_round_it_repaints_a_box_that_takes_it():
    def described(number, ink):
        return box(card(f"words {number}", background=linear_gradient("currentcolor", "#00000000"),
                        border_color="currentcolor"),
                   color=ink)

    tree = tree_of(*(described(number, "#ff0000") for number in range(4)))
    for number, ink in enumerate(("#ff0000", "#00ff00", "#00ff00", "#00ff00", "#0000ff")):
        tree.render(described(number, ink))
        assert shown(tree) == shown(tree_of(described(number, ink))), number


def test_what_may_draw_otherwise_with_nothing_stated_otherwise_is_asked_at_every_painting(instrument):
    shade = ["#ff0000"]

    class Shaded(LinearGradient):
        def lay(self, width, height, ink=None):
            return (shade[0], None)

    class Wedge:
        """A shape that is one function throughout, and answers what ``shade`` says."""

        def __call__(self, width, height):
            return _native.Path.rect(0, 0, width if shade[0] == "#ff0000" else width / 2, height)

    wedge = Wedge()
    stated = {
        "a function": dict(background=lambda width, height: shade[0]),
        "a fill of an author's own class": dict(background=Shaded(0.0, ((0.0, "#000000"), (1.0, "#000000")))),
        "one of several": dict(background=["#ffffff20", lambda width, height: shade[0]]),
        "a shape": dict(background="#ff0000", border_shape=wedge),
    }
    for name, declared in stated.items():
        shade[0] = "#ff0000"
        tree = tree_of(*(box(card(f"words {number}", **declared)) for number in range(4)), font_family=instrument)
        shade[0] = "#00ff00"
        description = box(card("words 5", **declared))
        tree.render(description)
        assert shown(tree) == shown(tree_of(description, font_family=instrument)), name


@pytest.mark.parametrize("make",
                         (lambda stops, at: LinearGradient(0.0, stops), lambda stops, at: ConicGradient(stops, 0.0, at),
                                  lambda stops, at: RadialGradient(stops, at, "circle", "farthest-side")))
def test_a_fill_made_from_a_list_that_is_edited_later_stays_as_it_was_made(make):
    red, at = [1.0, 0.0, 0.0], [[0.5, True], [0.5, True]]
    stops = [[0.0, red], (1.0, "#00ff00")]
    fill, as_made = make(stops, at), make(((0.0, (1.0, 0.0, 0.0)), (1.0, "#00ff00")), ((0.5, True), (0.5, True)))
    tree = tree_of(*(box(card(f"words {number}", background=fill)) for number in range(4)))
    red[2], stops[1], at[0][0] = 1.0, (1.0, "#0000ff"), 0.0
    assert fill == as_made and hash(fill) == hash(as_made)
    tree.render(box(card("words 5", background=fill)))
    assert shown(tree) == shown(tree_of(box(card("words 5", background=fill)))) == shown(tree_of(box(card("words 5", background=as_made))))


def test_a_box_whose_layout_gives_its_border_in_a_list_is_drawn_with_what_the_list_holds_now():
    widths = [2.0, 2.0, 2.0, 2.0]

    class Edged(Layout):
        """Every element one inside another, with a border that is one list throughout."""

        @dataclass(frozen=True)
        class Settings:
            pass

        def arrange(self, root, width, height):
            waiting = [root]
            while waiting:
                placed = waiting.pop()
                placed.place = Place(5, 5, 60, 60, border=widths if placed.key == "card" else (0, 0, 0, 0))
                waiting += placed.children

    def described(number):
        return box(box(text(f"words {number}"), key="card", border_color="#ff0000", background="#203040"))

    tree = tree_of(*map(described, range(4)), layout=Edged(), stylesheet=None)
    widths[:] = [6.0] * 4
    tree.render(described(5))
    assert shown(tree) == shown(tree_of(described(5), layout=Edged(), stylesheet=None))


@pytest.mark.parametrize("declared",
                         ({"background": Lamp("#ff0000")}, {"color": Lamp("#ff0000"), "border_color": "currentcolor"}))
def test_a_box_that_shows_what_a_maker_makes_is_drawn_at_every_painting(declared, boxes):
    tree = tree_of(*(box(card(f"words {number}", **declared)) for number in range(4)))
    tree.paint()
    assert boxes.count("card") == 5


def test_steps_that_draw_a_box_draw_it_every_time_and_a_kind_that_says_it_is_volatile_what_it_shows_alone(boxes):
    class Restless(Kind):
        name = "restless"
        painted = 0

        def paint(self, graphics, placed):
            self.painted += 1

        def volatile(self, placed):
            return True

    restless = Restless()

    def described(number):
        return [Element(restless, (text(f"words {number}"),), key="restless", background="#ff0000"),
                box(text(f"words {number}"), key="stepped", background="#00ff00",
                    paint=lambda graphics, placed: paint.box(graphics, placed)),
                box(text(f"words {number}"), key="usual", background="#0000ff")]

    tree = tree_of(*map(described, range(6)))
    assert (boxes.count("restless"), boxes.count("stepped"), boxes.count("usual"), restless.painted) == (1, 6, 1, 6)
    assert shown(tree) == shown(tree_of(described(5)))


def test_a_repaint_asked_for_draws_the_box_again(boxes):
    tree = tree_of(*(box(card(f"words {number}")) for number in range(4)))
    before = boxes.count("card")
    tree.find("card").repaint()
    tree.paint()
    assert boxes.count("card") == before + 1


def test_an_element_that_paints_no_box_records_none_and_nothing_is_kept_of_one_let_go(boxes):
    tree = tree_of(*(box(card(f"words {number}"), key="plain", padding=3, opacity=0.5) for number in range(4)))
    assert set(boxes) == {"card"}
    assert len(tree._drawing.engine) == len(tree) == 5
    tree.render(box())
    assert len(tree._drawing.engine) == len(tree._drawing._placed) == len(tree) == 2


def test_a_box_whose_own_drawing_settings_differ_is_drawn_under_those_in_force():
    dash = [None]

    def step(graphics, placed):
        graphics.fill_rule("evenodd" if dash[0] else "nonzero")
        paint.children(graphics, placed)

    step.paints_children = True

    def described(number):
        star = _native.Path()
        for index, (x, y) in enumerate(((0, 0), (60, 0), (60, 40), (0, 40), (0, 0), (40, 0), (40, 30), (0, 30))):
            (star.line_to if index else star.move_to)(x, y)
        star.close()
        return box(card(f"words {number}", border_shape=star, border_width=0, box_shadow=None, classes="card"),
                   paint=step)

    tree = tree_of(*(described(number) for number in range(4)))
    for number, rule_of in enumerate((None, True, True, True, None)):
        dash[0] = rule_of
        tree.render(described(number + 5))
        assert shown(tree) == shown(tree_of(described(number + 5))), number


def test_a_box_on_its_way_to_another_paint_is_what_a_replay_painted_whole_at_every_frame_shows():
    """The same history on two trees, one of which has every element repainted at every frame."""
    def described(number, fill, width):
        return box(card(f"words {number}", background=fill, width=width, transition="background 1s linear, width 0.5s"),
                   color="#ffffff")

    kept, whole = tree_of(), tree_of()
    fills = ["#ff0000"] * 4 + ["#0000ff"] * 12 + ["#00ff00"] * 3 + ["#0000ff"] * 12
    for number, fill in enumerate(fills):
        for tree in (kept, whole):
            tree.render(described(number, fill, 60 if number < 20 else 90))
            tree.update(number / 8)
        for placed in whole._walk(whole.root):
            placed.repaint()
        assert shown(kept) == shown(whole), number


def test_an_element_on_its_way_to_another_opacity_has_its_box_drawn_only_once_it_is_another(boxes):
    tree, drawn = tree_of(), []
    for number in range(12):
        declared = dict(background="#ff0000", opacity=1.0) if number < 2 else dict(background="#0000ff", opacity=0.2)
        tree.render(box(card(f"words {number}", transition="opacity 0.25s linear 0.5s", **declared)))
        tree.update(number / 8)
        tree.paint()
        drawn.append(boxes.count("card"))
    assert drawn == [1, 1, *[2] * 10]


# -- a text of which only the words are others --------------------------------------------


@pytest.fixture
def reworded(monkeypatch):
    """The keys of the texts of which only the words were stated, in order."""
    taken, asked = [], Tree._reworded

    def noted(tree, placed, before, element):
        answered = asked(tree, placed, before, element)
        if answered:
            taken.append(placed.key)
        return answered

    monkeypatch.setattr(Tree, "_reworded", noted)
    return taken


def in_full(run):
    """What ``run`` answers where every text is stated in full, whatever of it is another."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(Tree, "_reworded", lambda *_: False)
        return run()


def stood(tree):
    """All that each mounted element holds of its statement, and the work the tree did."""
    held = [(placed.key, placed.shows, placed.depends, dict(placed.own), dict(placed.inherited), placed.settings,
             placed._sizes, placed.rules, placed._context[::2], placed.place,
             [getattr(placed._styled, slot) for slot in Element.__slots__ if slot != "children"])
            for placed in tree._walk(tree.root)]
    return held, tree.counts


def test_a_text_that_says_something_else_holds_all_that_one_stated_in_full_does(reworded, instrument):
    stylesheet = [*STYLESHEET, rule("text", letter_spacing=1), rule(".loud", font_size=var("loud", 14),
                                                                                      font_weight=700, padding="0.5em"),
             rule(".wide", letter_spacing="0.1em")]

    def described(number):
        words = f"words {number}"
        return box(text(words, key="plain"), card(words),
                   text(words, key="loud", classes="loud wide", text_indent="1em"),
                   text(words, key="own", background="#404040", color="currentcolor", width=50, padding="0.25rem"),
                   text(words, key="shifted", variables={"loud": 9}, classes="loud", text_align="end"),
                   text("steady", key="steady"), variables={"loud": 12})

    def run():
        tree, held = tree_of(stylesheet=stylesheet, font_family=instrument), []
        for number in range(5):
            tree.render(described(number))
            held.append((stood(tree), shown(tree)))
        return held

    whole = in_full(run)
    assert not reworded
    assert run() == whole
    assert reworded == ["plain", "words", "loud", "own", "shifted"] * 4


def test_what_is_another_beside_the_words_is_stated_too(reworded, instrument):
    first = dict(classes="card", background="#202020", text_align="start")
    others = (dict(classes="lit"), dict(background="#ff0000"), dict(text_align="end"), dict(font_size=20),
              dict(width=40), dict(stylesheet=[rule("text", color="#ff0000")]), dict(opacity=0.5),
              dict(paint=lambda graphics, placed: None),
              dict(text_shadow=Shadow(1, 1, 0)), dict(variables={"a": 1}), dict(background=None), dict(classes=None),
              dict(max_lines=1), dict(text_indent=5), dict(writing_mode="vertical-rl"),
              dict(move=lambda piece: {"tint": "#ff0000"}),
              dict(layout=BoxSettings(padding=5)), dict(transition="color 1s"), dict(flow_into="story"))
    for other in others:
        tree = tree_of(text("words", key="text", **first), font_family=instrument)
        for number, declared in enumerate(({**first, **other}, first)):
            tree.render(text(f"other {number}", key="text", **declared))
            assert shown(tree) == shown(tree_of(text(f"other {number}", key="text", **declared),
                                                font_family=instrument)), other
    assert not reworded


class Tinted:
    """A fill that equals every other, cannot be hashed and paints its own colour."""

    __hash__ = None

    def __init__(self, color):
        self.color = color

    def __eq__(self, other):
        return isinstance(other, Tinted)

    def __call__(self, width, height):
        return self.color


def test_a_text_that_states_more_than_words_do_is_stated_in_full_whatever_it_says(reworded, instrument):
    live = signal("#ff0000")
    colors = ("#ff0000", "#00ff00", "#0000ff")
    for name, declared in (("live", lambda color: dict(background=live)),
                           ("classes", lambda color: dict(classes=[signal("card")])),
                           ("a function", lambda color: dict(background=Tinted(color))),
                           ("a stylesheet", lambda color: dict(stylesheet=[rule("text", color="#ff0000")])),
                           ("a transition", lambda color: dict(transition="color 1s")),
                           ("a flow", lambda color: dict(flow_into="story")), ("a part", lambda color: dict(flow_from="story")),
                           ("steps", lambda color: dict(paint=[paint.box, paint.content]))):
        tree = tree_of(font_family=instrument)
        for number, color in enumerate(colors):
            described = text(f"words {number}", key="text", **declared(color)), text(f"other {number}", flow_into="other")
            tree.render(described)
            assert shown(tree) == shown(tree_of(described, font_family=instrument)), name
        spanned = [text(span("some ", span(f"words {number}", color=color)), key="spanned")
                   for number, color in enumerate(colors)]
        for described in spanned:
            tree.render(described)
            assert shown(tree) == shown(tree_of(described, font_family=instrument))
        assert not reworded, name


def test_what_reaches_a_text_anew_is_stated_with_its_words(reworded, instrument):
    def described(number, **declared):
        return box(text(f"words {number}", key="text"), **declared)

    tree = tree_of(described(0), font_family=instrument)
    for number, declared in enumerate((dict(color="#ff0000"), dict(font_size=16),
                                       dict(stylesheet=[rule("text", font_weight=700)]),
                                       dict(variables={"a": 1}), {}), 1):
        tree.render(described(number, **declared))
        assert shown(tree) == shown(tree_of(described(number, **declared), font_family=instrument)), declared
    assert not reworded


def test_a_text_that_was_restated_where_it_is_mounted_shows_what_its_description_states(reworded, instrument):
    tree = tree_of(text("words", key="text"), font_family=instrument)
    tree.find("text").set(color="#ff0000", content="other")
    tree.render(text("again", key="text"))
    assert shown(tree) == shown(tree_of(text("again", key="text"), font_family=instrument))
    assert not reworded


def test_a_text_in_a_transition_goes_on_with_it_whatever_it_says(instrument, reworded):
    def run():
        tree, frames = tree_of(font_family=instrument), []
        for number in range(12):
            tree.render(text(f"words {number}", key="text", font_size=10 if number < 3 else 20,
                             transition="font_size 1s linear"))
            tree.update(number / 8)
            frames.append(shown(tree))
        return frames

    assert run() == in_full(run)
    assert not reworded


class Lettered(BoxLayout):
    """Boxes a text in which is as wide as it has letters, which is read of it as it is stated."""

    def stated(self, placed, before):
        super().stated(placed, before)
        if placed.element.content is not None:
            told.append((placed.element.content, None if before is None else before.content))


told = []


def test_a_layout_that_reads_what_is_stated_is_told_of_every_text(reworded):
    del told[:]
    for layout in (Lettered(), BoxLayout()):
        layout.stated = getattr(layout, "stated") if type(layout) is Lettered else \
            lambda placed, before: told.append((placed.element.content, before and before.content))
        tree = tree_of(text("one"), text("two"), layout=layout)
        assert ("two", "one") in told
        del told[:]
    assert not reworded


def test_a_layout_given_a_stated_between_renders_is_told_from_the_next_one(reworded):
    del told[:]
    layout = BoxLayout()
    tree = tree_of(text("one"), text("two"), layout=layout)
    assert reworded and not told
    layout.stated = lambda placed, before: told.append((placed.element.content, before and before.content))
    tree.render(text("three"))
    assert ("three", "two") in told


class Counted(Kind):
    """A kind outside the package that shows a string as so many bars, and is asked of it as it is stated."""

    name = "counted"
    measured = True

    def depends(self, placed):
        return len(placed.shows)

    def measure(self, placed, known_width, known_height, width, height):
        return (len(placed.shows) * 4.0, 8.0)

    def paint(self, graphics, placed):
        graphics.fill("#ffffff")
        for index, letter in enumerate(placed.shows):
            graphics.rect(index * 4, 0, 3, 8 if letter.isupper() else 4)


def test_a_kind_of_an_authors_own_that_shows_a_string_is_stated_in_full(reworded):
    counted = Counted()
    words = ("ab", "AB", "ABc", "ABc", "a")
    tree = tree_of()
    for word in words:
        described = row(Element(counted, content=word, key="own"), text("after"))
        tree.render(described)
        assert shown(tree) == shown(tree_of(described)), word
    assert not reworded


def test_a_text_that_holds_elements_describes_them_with_its_words(reworded, instrument):
    def described(number):
        return Element(text("").kind, (box(key="inside", width=number, height=4, background="#ff0000"),), key="text",
                       content=f"words {number}", options=text("").options)

    tree = tree_of(*(described(number) for number in range(3)), font_family=instrument)
    assert shown(tree) == shown(tree_of(described(2), font_family=instrument))
    assert reworded == ["text", "text"] and tree.find("inside").place.width == 2


# -- random trees -------------------------------------------------------------------------


class Reworded(Description):
    """A random description nearly every text of which says something else at every step, beside one change or none."""

    def __init__(self, seed, layout):
        super().__init__(seed, layout)
        self.number, self.gone = 0, None

    def reword(self):
        self.number += 1
        for listed in self.lists():
            for node in listed:
                if node.kind == "text" and self.random.random() < 0.7:
                    node.shows = f"{self.random.choice(['signal', 'a b', 'WWW iiii'])} {self.number}"

    def step(self, tree):
        pick, chance = self.random, self.random.random()
        self.done.clear()
        if chance < 0.97:
            self.reword()
        nodes = [node for listed in self.lists() for node in listed]
        holders = [node for node in nodes if node.held] or nodes
        change = pick.random()
        if change < 0.5:
            pass
        elif change < 0.6:
            self.redescribed()
        elif change < 0.7:
            pick.choice(holders).declared["classes"] = pick.choice(self.PAINT["classes"])
        elif change < 0.75:
            pick.choice(holders).declared["color"] = pick.choice(self.PAINT["color"])
        elif change < 0.8:
            pick.choice(holders).declared["variables"] = pick.choice(self.PAINT["variables"])
        elif change < 0.85:
            self.size = pick.choice([(320, 240), (300, 240), (319.5, 230)])
            tree.resize(*self.size)
        elif change < 0.92:
            if self.gone is None:
                listed = pick.choice([listed for listed in self.lists() if listed])
                if len(listed) > 1:
                    self.gone = (listed, listed.pop())
            else:
                listed, node = self.gone
                listed.append(node)
                self.gone = None
        self.describe(tree)
        if change > 0.95:
            # One stated anew where it is mounted, by itself.
            names = ["background", "color", *(["border_color", "padding_left"] if self.layout is BoxLayout else [])]
            key, stated = pick.choice(nodes).key, self.restated(names, None)
            if tree.find(key) is not None:
                action = lambda tree: tree.find(key).set(**stated)
                action(tree)
                self.done.append(action)


def test_random_trees_whose_texts_change_paint_what_a_tree_made_afresh_paints(instrument, reworded):
    kept = 0
    for layout in (BoxLayout, Stacked):
        for seed in range(12):
            described = Reworded(seed, layout)
            live = described.tree(instrument)
            for number in range(30):
                described.step(live)
                assert shown(live) == shown(described.tree(instrument)), (layout.__name__, seed, number)
                kept += live.counts.kept
    # Runs in which nothing was painted from what was kept, or every text was stated in full, would prove nothing.
    assert kept > 1000 and len(reworded) > 1000
