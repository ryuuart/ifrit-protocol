"""What a tree keeps of what it painted is what a tree that kept nothing paints, whoever wrote what paints it.

A tree put through a run of changes is held against another put through
the same run, which lets go of all it painted before each painting: by the
transcript of the frame each makes, which names every operation in it and
every composition, and by its pixels.
"""

from dataclasses import replace

import pytest

from sigil import _native
from sigil.draw import Graphics
from sigil.elements import Element, Kind, Tree, box, clean, conic_gradient, image, linear_gradient, paint, row, text
from sigil.elements.drawing import Drawing
from sigil.painter import Painter
from sigil.session import ComposedFrame
from sigil.signals import signal
from test_random_trees import HEIGHT, WIDTH, BoxLayout, Description, Stacked


def frame(tree, time=None):
    """The frame a tree makes, at the time it was last told or another, everything in it drawn from its recordings."""
    painter = Painter(time)
    composed = painter.composition(tree)
    return ComposedFrame(WIDTH, HEIGHT, 0.0, 0, painter.surfaces, composed)


def pixels(tree):
    return bytes(_native.render_cpu(tree.paint(), WIDTH, HEIGHT, 1.0, None, True).rgba8())


# -- what an author writes with the public names alone ------------------------------------


class Tied(Kind):
    """Shows a line from its own corner to each element it holds, over a ground as wide as the surface."""

    def paint(self, graphics, placed):
        graphics.fill("#30405080")
        graphics.rect(0, 0, graphics.width / 8, 6)
        graphics.stroke("#ffd060")
        graphics.stroke_width(placed.element.options["weight"])
        for child in placed.children:
            graphics.line(0, 0, child.place.x, child.place.y)
        if placed.own.get("color") is not None:
            graphics.circle(4, 4, 1.5)


class Framing(Kind):
    """Paints what it holds itself, further down than it stands, over a ground as strong as it is itself."""

    def paint(self, graphics, placed):
        graphics.rect(0, 0, 40 * placed.own.get("opacity", 1.0), 5)
        graphics.translate(3, 6)
        paint.children(graphics, placed)


def holding(step):
    step.paints_children = True
    return step


@holding
def twice(graphics, placed):
    paint.box(graphics, placed)
    paint.children(graphics, placed)
    with graphics.state():
        graphics.translate(9, 5)
        graphics.scale(0.5)
        paint.children(graphics, placed)


@holding
def not_at_all(graphics, placed):
    graphics.rect(2, 2, 11, 7)


@holding
def faded(graphics, placed):
    with graphics.layer(opacity=0.6):
        graphics.rotate(0.1)
        paint.children(graphics, placed)
    paint.box(graphics, placed)


@holding
def dashed(graphics, placed):
    graphics.stroke_dasharray([3, 2])
    graphics.fill_rule("evenodd")
    paint.children(graphics, placed)


@holding
def the_first_alone(graphics, placed):
    for child in placed.children[:1]:
        paint.subtree(graphics, child, child.bounds[:2])


@holding
def one_by_one(graphics, placed):
    for child in placed.children:
        paint.subtree(graphics, child)


def over_a_line(graphics, placed):
    graphics.stroke("#ff4060")
    graphics.stroke_width(2)
    graphics.line(0, 0, *(placed.children[-1].bounds[:2] if placed.children else (9, 9)))


STEPS = [[paint.box, paint.content, paint.children], twice, not_at_all, faded, dashed, the_first_alone, one_by_one,
         [paint.fill("#406080"), over_a_line], [paint.children, paint.box], []]
EFFECTS = {"filter": ["blur(2px)", "drop-shadow(2px 2px 2px #00000080)", "hue-rotate(40deg)"],
           "backdrop_filter": ["invert(1)", "blur(2px)"], "mask_image": [linear_gradient("#000000", "#00000000")]}


# -- a run of changes ------------------------------------------------------------------------


class Stage:
    """One tree a history is played to, with the signals and the inner tree its description is made with."""

    def __init__(self, layout, family):
        self.layout = layout
        self.fill, self.words, self.faded = signal("#406080"), signal("signal steady"), signal(0.5)
        self.inner, self.asides = Tree(60, 40, background="#202020"), []
        self.tree = Tree(WIDTH, HEIGHT, layout=layout(), font_family=family, font_size=10, background="#101820")

    def let_go(self):
        """Has the trees keep nothing of what they painted, everything mounted in them standing as it does."""
        for tree in (self.tree, self.inner):
            tree._drawing = Drawing(tree)
            if tree.root is not None:
                for placed in tree._walk(tree.root):
                    placed._draws = (0, 0, False)
                    tree._drawing.mount(placed)

    def play(self, step):
        name, *given = step
        getattr(self, name)(*given)

    def describe(self, description, nodes):
        self.tree.render([self.element(description, node) for node in nodes])

    def element(self, description, node):
        """An element as :class:`Description` has it, or one of what an author writes."""
        live = {"live fill": {"background": self.fill}, "live opacity": {"opacity": self.faded}}.get(node.move, {})
        declared = {"key": node.key, "transition": "opacity 0.5s, background 0.5s, translate_x 0.5s",
                    **node.declared, **live}
        if node.move == "live words":
            return text(self.words, **declared)
        if node.move == "guest":
            return image(self.inner, **declared)
        if node.kind == "text" or node.kind in ("canvas", "image"):
            return description.element(node)
        held = [self.element(description, child) for child in node.held]
        if node.move == "tied":
            return Element(TIED, held, options={"weight": 1.0 + len(node.key) % 3}, **declared)
        if node.move == "framing":
            return Element(FRAMING, held, **declared)
        return (box if node.kind == "box" else row)(*held, **declared)

    def set(self, key, stated):
        self.tree.find(key).set(**stated)

    def offset(self, key, by):
        self.tree.find(key).offset = by

    def write(self, name, value):
        getattr(self, name).set(value)

    def guest(self, fill):
        self.inner.render(box(width=20, height=20, background=fill))

    def resize(self, *size):
        self.tree.resize(*size)

    def update(self, seconds):
        self.tree.update(seconds)

    def repaint(self, key):
        self.tree.find(key).repaint()

    def aside(self, key, whole):
        """Paints an element, or what it holds, onto a graphics of nobody's, between paints."""
        placed, graphics = self.tree.find(key), Graphics(WIDTH, HEIGHT)
        (paint.subtree if whole else paint.children)(graphics, placed)
        self.asides.append(frame(graphics).transcript())


TIED, FRAMING = Tied(), Framing()


class Authored(Description):
    """A random description with steps, kinds, effects and live values in it, and the steps of a history of it."""

    PAINT = {**Description.PAINT, "stroke": ["#ff40c0", ["#40ffc0", "#ffffff40"]], "stroke_width": [1, 3],
             "outline_color": ["#ffffff", "currentcolor"], "outline_style": ["solid", "dashed"]}

    def __init__(self, seed, layout, effects):
        self.effects, self.time = effects, 0.0
        super().__init__(seed, layout)

    def node(self, depth):
        found, pick = super().node(depth), self.random
        if found.kind in ("box", "row"):
            chance = pick.random()
            if chance < 0.2:
                found.declared["paint"] = pick.choice(STEPS)
            elif chance < 0.35:
                found.move = pick.choice(["tied", "framing"])
            elif chance < 0.5:
                found.move = pick.choice(["live fill", "live opacity"])
            if pick.random() < self.effects:
                name = pick.choice(list(EFFECTS))
                found.declared[name] = pick.choice(EFFECTS[name])
        elif found.kind == "image" and pick.random() < 0.7:
            found.move = "guest"
        elif found.kind == "text" and pick.random() < 0.3:
            found.move = "live words"
        return found

    def described(self):
        return "describe", self, self.copied(self.nodes)

    def copied(self, nodes):
        return [replace(node, declared=dict(node.declared), held=self.copied(node.held)) for node in nodes]

    def next(self):
        """The next step of the history."""
        pick = self.random
        chance = pick.random()
        if chance < 0.25:
            self.redescribed()
            return self.described()
        if chance < 0.3:
            return self.described()
        if chance < 0.35 and self.effects:
            name = pick.choice(list(EFFECTS))
            return "set", self.key(), {name: pick.choice([*EFFECTS[name], None])}
        if chance < 0.5:
            return "set", self.key(), self.restated(["background", "opacity", "rotate", "translate_x", "mix_blend_mode",
                                                     "border_radius",
                                                     "box_shadow", "color", "z_index", "overflow", "blur", "stroke",
                                                     "outline_color", "outline_style"], None)
        if chance < 0.6:
            return "offset", self.key(), pick.choice([(3, 2), (0, 0), (-20, 8)])
        if chance < 0.75:
            return "write", *pick.choice([("fill", pick.choice(["#ff8040", "#406080"])),
                                          ("faded", pick.choice([0, 0.4, 1])),
                                          ("words", pick.choice(["written", "written anew at length"]))])
        if chance < 0.8:
            return "guest", pick.choice(["#ff0000", "#00ff00"])
        if chance < 0.84:
            return "resize", *pick.choice([(WIDTH, HEIGHT), (WIDTH - 40, HEIGHT)])
        if chance < 0.88:
            return "repaint", self.key()
        if chance < 0.94:
            return "aside", self.key(), pick.random() < 0.7
        self.time += 0.2
        return "update", self.time


@pytest.mark.parametrize("layout", (BoxLayout, Stacked))
@pytest.mark.parametrize("effects", (0.0, 0.25))
def test_a_tree_put_through_any_run_of_changes_paints_what_one_that_keeps_nothing_it_painted_does(instrument, layout, effects):
    kept = 0
    for seed in range(20):
        described = Authored(seed, layout, effects)
        live, whole = Stage(layout, instrument), Stage(layout, instrument)
        for number in range(25):
            step = described.next() if number else described.described()
            if step[0] == "aside":
                whole.let_go()
            live.play(step)
            whole.play(step)
            if number % 4 == 3:
                # Most changes are painted as they come, and some several at once.
                continue
            whole.let_go()
            assert frame(live.tree).transcript() == frame(whole.tree).transcript(), (seed, number, step[:1])
            assert live.asides == whole.asides, (seed, number)
            if not effects:
                whole.let_go()
                assert pixels(live.tree) == pixels(whole.tree), (seed, number, step[:1])
        kept += live.tree.counts.kept
    # Runs in which nothing was painted from what was kept would prove nothing.
    assert kept > 500


# -- what is run, and when --------------------------------------------------------------------------


def test_what_stands_beside_a_change_and_what_holds_it_are_not_drawn_again_and_an_authors_kind_that_holds_it_is():
    painted = []

    class Noted(Kind):
        def paint(self, graphics, placed):
            painted.append(placed.key)
            graphics.rect(0, 0, 4, 4)

    noted = Noted()

    def described(fill, moved=0):
        inner = box(key="in", width=5, height=5, background=fill, translate_x=moved)
        return Element(noted, (Element(noted, (inner,), key="holds"),
                               Element(noted, key="beside", width=9, height=9)), key="all")

    tree = Tree(60, 60)
    tree.render(described("#ff0000"))
    tree.paint()
    assert painted == ["all", "holds", "beside"]
    for changed in (described("#00ff00"), described("#00ff00", 4)):
        del painted[:]
        tree.render(changed)
        tree.paint()
        # It may read what it holds, so it is painted anew with it, and no other is.
        assert painted == ["all", "holds"]


def test_a_change_comes_to_the_elements_it_is_in_and_to_nothing_beside_them():
    def visited(sections):
        tree = Tree(400, 400)
        tree.render([box([box(key=f"{section} {index}", width=4, height=4, background="#406080")
                          for index in range(20)])
                     for section in range(sections)])
        tree.paint()
        before, counts = tree._drawing.engine.counts(), tree.counts
        tree.find("0 3").set(background="#ff0000")
        tree.paint()
        after = tree._drawing.engine.counts()
        assert (tree.counts - counts).recorded == 1
        return after["visited"] - before["visited"]

    assert visited(2) == visited(50) <= 6


@pytest.mark.parametrize("raised", (ValueError, KeyboardInterrupt))
def test_a_step_that_raises_leaves_what_was_not_drawn_to_be_drawn_at_the_next_painting(raised):
    failing = signal(False)

    def step(graphics, placed):
        if failing.peek():
            raise raised("the step's own")
        graphics.rect(0, 0, 5, 5)

    def described(fill):
        return [box(width=9, height=9, background=fill), box(width=9, height=9, paint=step),
                box(width=9, height=9, background=fill)]

    tree, afresh = Tree(40, 40), Tree(40, 40)
    tree.render(described("#ff0000"))
    tree.paint()
    tree.render(described("#00ff00"))
    failing.set(True)
    with pytest.raises(raised, match="the step's own"):
        tree.paint()
    failing.set(False)
    afresh.render(described("#00ff00"))
    assert tree.paint().transcript() == afresh.paint().transcript()


def painted_anew(*descriptions):
    """The transcript of a tree given descriptions one after another, painted after each, and that of one given the last."""
    kept, fresh = Tree(120, 90), Tree(120, 90)
    for description in descriptions:
        kept.render(description)
        shown = frame(kept).transcript()
    fresh.render(descriptions[-1])
    return shown, frame(fresh).transcript()


def test_an_authors_kind_is_painted_again_when_the_last_it_held_goes():
    def described(held, **declared):
        return Element(TIED, [box(key="held", width=9, height=9, **declared)] if held else [], key="ties", width=30, height=30,
                       options={"weight": 1.0})

    kept, fresh = painted_anew(described(True), described(False))
    assert kept == fresh

    # So it is when the last of it goes later than its description does, once it has faded.
    tree = Tree(120, 90)
    leaving = dict(transition="opacity 0.2s", ending_style={"opacity": 0.0})
    for time, held in enumerate((True, False, False, False)):
        tree.render(described(held, **leaving))
        tree.update(float(time))
        shown = tree.paint().transcript()
    assert not tree.find("ties").children
    fresh = Tree(120, 90)
    fresh.render(described(False))
    assert shown == fresh.paint().transcript()


@pytest.mark.parametrize("stated",
                         ({"opacity": 0.25}, {"rotate": "10deg"}, {"mix_blend_mode": "multiply"},
                          {"background": "#ff0000"}))
def test_an_authors_kind_is_painted_again_when_anything_it_states_is_another(stated):
    class Reading(Kind):
        def paint(self, graphics, placed):
            graphics.text(repr(sorted(placed.own.items())), 0, 0)

    reading = Reading()
    described = [Element(reading, key="reads", width=20, height=20, **own) for own in ({}, stated)]
    kept, fresh = painted_anew(*described)
    assert kept == fresh


# -- what an author paints of what an element holds ------------------------------------------------


class Ruled(Kind):
    """Draws a line with the settings it is handed."""

    def paint(self, graphics, placed):
        graphics.line(0, 5, 20, 5)


@pytest.mark.parametrize("each", (False, True))
def test_a_setting_a_step_has_in_force_reaches_an_authors_drawing_in_it_and_none_of_the_packages_own(each):
    @holding
    def penned(graphics, placed):
        graphics.stroke("#ff0000")
        graphics.stroke_width(4)
        graphics.stroke_dasharray([3, 2])
        graphics.fill_rule("evenodd")
        if each:
            one_by_one(graphics, placed)
        else:
            paint.children(graphics, placed)

    bordered = dict(width=20, height=20, border_width=1, border_color="#00ff00")
    # Wound twice round its middle, which is inside by the one rule and outside by the other.
    wound = _native.Path.from_svg("M0 0H20V20H0ZM5 5H15V15H5Z")

    def described(steps, fill="#ffffff"):
        return box(box(Element(Ruled(), key="ruled", width=20, height=10), key="around", filter="opacity(0.5)"),
                   box(key="edged", background=fill, outline_width=1, outline_color="#0000ff", **bordered),
                   box(key="stepped", background=fill, paint=[paint.box], **bordered),
                   box(key="wound", background=fill, paint=[paint.box], border_shape=wound, **bordered),
                   width=60, height=80, paint=steps)

    def lines(description):
        tree = Tree(120, 90)
        tree.render(description)
        shown, seen = pixels_of(tree), []
        for key in ("edged", "stepped", "wound"):
            left, top, _, _ = tree.bounds(key)
            seen += [shown(int(left) + x, int(top) + y) for x, y in (*((x, 0) for x in range(20)), (10, 10))]
        return ([line.strip() for line in tree.paint().transcript().splitlines() if "stroke " in line],
                [shown(x, 5) for x in (1, 4, 6, 9)], seen)

    (plain, whole, boxes), (drawn, dashes, boxes_penned) = lines(described([paint.children])), lines(described(penned))
    assert plain[0] == "stroke path of 2 in (0, 5, 20, 5) #000000 width 1" and len(set(whole)) == 1
    assert drawn[0] == "stroke path of 2 in (0, 5, 20, 5) #ff0000 width 4"
    # Three units are drawn and two are not.
    assert [colour[3] > 0 for colour in dashes] == [True, False, True, False]
    # What the package draws, asked for by a step too, is what it is with no such step.
    assert len(plain) > 3 and (drawn[1:], boxes_penned) == (plain[1:], boxes)
    # Neither drawing stands in for the other, in the next paint or for another step.
    kept, fresh = painted_anew(described([paint.children]), described(penned), described(penned, "#808080"))
    assert kept == fresh
    kept, fresh = painted_anew(described(penned), described([paint.children]))
    assert kept == fresh


@pytest.mark.parametrize("weight", (None, 3))
@pytest.mark.parametrize("each", (False, True))
def test_what_a_step_paints_of_what_it_holds_is_drawn_again_only_where_it_is_another(each, weight):
    @holding
    def painting(graphics, placed):
        if weight is not None:
            graphics.stroke_width(weight)
        (one_by_one if each else paint.children)(graphics, placed)

    tree = Tree(400, 400)
    tree.render(box([box(text("held"), box(width=4, height=4, background="#406080"), key=f"held {index}",
                         border_width=1)
                     for index in range(20)], paint=painting))
    tree.paint()
    for change, drawn in ((lambda: None, 1), (lambda: tree.find("held 7").set(background="#ff0000"), 2)):
        before = tree.counts
        change()
        tree.paint()
        # The step itself is run in every paint.
        assert (tree.counts - before).recorded == drawn


@pytest.mark.parametrize("order", ("aapaapppp", "paapp", "papaapp", "ppapap"))
@pytest.mark.parametrize("steps", ([paint.children], twice))
def test_an_element_painted_aside_between_paints_changes_nothing_of_them(order, steps):
    tree = Tree(120, 90)
    tree.render(box(box(key="held", width=20, height=20, background="#ff0000", filter="invert(1)"), width=40, height=40,
                    paint=steps))
    shown, aside = set(), []
    for each in order:
        if each == "p":
            shown.add(frame(tree).transcript())
        else:
            aside.append(Graphics(120, 90))
            paint.subtree(aside[-1], tree.find("held"))
    assert len(shown) == 1
    assert len({frame(each).transcript() for each in aside}) == 1
    # Of what was painted aside nothing is kept once the tree is painted.
    assert len(tree._drawing._shows) == 1


def test_an_element_painted_aside_twice_on_one_graphics_is_there_twice(needs_device):
    tree, both = Tree(120, 90), Graphics(120, 90)
    tree.render(box(key="held", width=20, height=20, background="#ff0000", filter="invert(1)"))
    for across, fill in ((0, "#ff0000"), (30, "#00ff00")):
        tree.find("held").set(background=fill)
        paint.subtree(both, tree.find("held"), (-across, 0))
    shown = pixels_of(both, "device")
    assert [shown(x, 10) for x in (10, 40)] == [(0, 255, 255, 255), (255, 0, 255, 255)]


@pytest.mark.parametrize("change", ("let go", "no effect"))
def test_an_element_with_an_effect_painted_aside_may_go_before_the_next_paint(change):
    beside, held = box(key="beside", width=5, height=5,
                       background="#0000ff"), dict(key="held", width=20, height=20, background="#ff0000")
    tree = Tree(120, 90)
    tree.render([beside, box(filter="blur(2px)", **held)])
    tree.paint()
    paint.subtree(Graphics(120, 90), tree.find("held"))
    last = [beside] if change == "let go" else [beside, box(**held)]
    tree.render(last)
    fresh = Tree(120, 90)
    fresh.render(last)
    assert tree.paint().transcript() == fresh.paint().transcript()


def pixels_of(shown, target="cpu"):
    """The colour a tree or a graphics has at a pixel of its surface, by a function of the pixel."""
    painter = Painter()
    composed = painter.composition(shown)
    drawn = bytes(ComposedFrame(120, 90, 0.0, 0, painter.surfaces, composed).render(target).rgba8())
    return lambda x, y: tuple(drawn[(y * 120 + x) * 4:][:4])


@pytest.mark.parametrize("boxed", (False, True))
def test_what_filters_what_is_beneath_it_finds_that_in_a_kind_that_paints_what_it_holds_as_in_a_step(needs_device, boxed):
    class Lowering(Kind):
        def paint(self, graphics, placed):
            graphics.translate(0, 20)
            paint.children(graphics, placed)

    @holding
    def lowering(graphics, placed):
        if boxed:
            paint.box(graphics, placed)
        graphics.translate(0, 20)
        paint.children(graphics, placed)

    declared = dict(width=40, height=40, left=10, top=10, position="absolute",
                    **({"background": "#0000ff"} if boxed else {}))
    glass = box(width=20, height=20, backdrop_filter="invert(1)")
    shown = []
    for around in (Element(Lowering(), (glass,), **declared), box(glass, paint=lowering, **declared)):
        tree = Tree(120, 90)
        tree.render([box(width=60, height=60, background="#ff0000", position="absolute", left=0, top=0), around])
        shown.append(pixels_of(tree, "device")(15, 40))
    # Red is beneath the glass there, or the blue box it is in.
    assert shown == [(255, 255, 0, 255) if boxed else (0, 255, 255, 255)] * 2


def test_what_stands_on_a_turned_box_drawn_with_a_sweep_is_the_same_kept_and_new():
    def described(fill):
        return box(box(width=20, height=20, background=conic_gradient("#ff0000", "#0000ff")),
                   box(width=9, height=9, background=fill), rotate="30deg", width=40, height=40)

    tree, afresh = Tree(60, 60), Tree(60, 60)
    for fill in ("#ffffff", "#808080", "#00ff00"):
        tree.render(described(fill))
        tree.paint()
    afresh.render(described("#00ff00"))
    assert tree.paint().transcript() == afresh.paint().transcript()
    assert pixels(tree) == pixels(afresh)


def test_steps_that_paint_what_filters_what_is_beneath_it_twice_show_two_compositions():
    tree = Tree(60, 60, background="#ff0000")
    tree.render(box(box(width=20, height=20, backdrop_filter="invert(1)", filter="hue-rotate(90deg)",
                        background="#00ff0080"),
                    width=40, height=40, paint=twice))
    shown = [frame(tree) for _ in range(3)]
    # Each time it is painted it inverts what is beneath it then and turns the hue of what it draws.
    assert len(shown[0].composed()) == 4
    assert [each.transcript() for each in shown] == [shown[0].transcript()] * 3
    # What is no longer painted is let go.
    tree.render(box())
    tree.paint()
    tree.paint()
    assert not tree._drawing._shows


@pytest.mark.parametrize("name", ("background", "filter"))
def test_a_composition_is_let_go_when_the_element_that_showed_it_draws_the_part_no_more(name):
    shown = Graphics(10, 10)
    shown.rect(0, 0, 5, 5)
    tree = Tree(60, 60)
    for value in (shown if name == "background" else "invert(1)", None):
        tree.render(box(text("held"), key="stays", width=20, height=20, **({} if value is None else {name: value})))
        tree.paint()
        assert bool(tree._drawing._shows) == (value is not None)
        assert bool(tree._drawing._names) == (value is not None)


# -- the table of what each declaration reaches -------------------------------------------------------


def test_the_table_of_what_a_declaration_reaches_rules_on_every_name_the_package_declares():
    from sigil.elements import PAINT, INHERITED, transition

    # What an element hands to what it holds is told apart from what it declares, and reaches every part.
    unruled = (set(PAINT) | transition.NAMES) - set(INHERITED) - clean.REACHED.keys()
    assert not unruled, f"say in sigil.elements.clean.REACHED which parts these reach: {sorted(unruled)}"


#: For each part, a declaration that draws it and two values that differ in it.
DRAWN = {"BOX": ("background", "#ff0000", "#00ff00"), "OVER": ("outline_color", "#ff0000", "#00ff00"),
         "CUT": ("border_radius", 0, 9), "EFFECT": ("filter", "blur(1px)", "blur(3px)"),
         "CONTENT": ("object_position", "left", "right")}


@pytest.mark.parametrize("part", DRAWN)
def test_a_part_that_is_not_marked_is_painted_as_it_was_kept(monkeypatch, part):
    """What the tests above rest on: were a change not to mark the part it reaches, they would see it."""
    name, before, after = DRAWN[part]

    def described(value):
        shown = image(PICTURE, key="a", width=30, height=20, object_fit="contain",
                      **{name: value}) if part == "CONTENT" else \
            box(box(width=40, height=40, background="#ffffff"), key="a", width=20, height=20, overflow="hidden",
                outline_width=2, outline_style="solid", **{name: value})
        return shown

    def painted(*values):
        tree = Tree(60, 60)
        for value in values:
            tree.render(described(value))
            shown = tree.paint().transcript()
        return shown

    assert painted(before, after) == painted(after) != painted(before)
    monkeypatch.setitem(clean.REACHED, name, clean.REACHED[name] & ~getattr(_native.Tree, part))
    assert painted(before, after) != painted(after)


PICTURE = _native.Image.from_rgba8(1, 1, bytes((255, 0, 0, 255)))
