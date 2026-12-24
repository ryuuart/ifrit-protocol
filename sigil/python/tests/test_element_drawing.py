"""What a tree keeps of what it painted is what a tree that kept nothing paints, whoever wrote what paints it.

A tree put through a run of changes is held against another put through
the same run, which lets go of all it painted before each painting: by the
transcript of the frame each makes, which names every operation in it and
every composition, and by its pixels.
"""

from dataclasses import replace

import pytest

from sigil import _native
from sigil.elements import Element, Kind, Tree, box, clean, image, linear, paint, row, sweep, text
from sigil.elements.drawing import Drawing
from sigil.painter import Painter
from sigil.session import Frame
from sigil.signals import signal
from test_random_trees import HEIGHT, WIDTH, BoxLayout, Description, Stacked


def frame(tree, time=None):
    """The frame a tree makes, at the time it was last told or another, everything in it drawn from its recordings."""
    painter = Painter(time)
    composed = painter.composition(tree)
    return Frame(WIDTH, HEIGHT, 0.0, 0, painter.surfaces, composed)


def pixels(tree):
    return bytes(_native.render_cpu(tree.paint(), WIDTH, HEIGHT, 1.0, None, True).rgba8())


# -- what an author writes with the public names alone ------------------------------------


class Tied(Kind):
    """Shows a line from its own corner to each element it holds, over a ground as wide as the surface."""

    def paint(self, graphics, placed):
        graphics.fill("#30405080")
        graphics.rect(0, 0, graphics.width / 8, 6)
        graphics.stroke("#ffd060")
        graphics.stroke_weight(placed.element.options["weight"])
        for child in placed.children:
            graphics.line(0, 0, child.place.x, child.place.y)
        if placed.own.get("ink") is not None:
            graphics.circle(4, 4, 3)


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
    graphics.dash([3, 2])
    graphics.fill_rule("evenodd")
    paint.children(graphics, placed)


@holding
def the_first_alone(graphics, placed):
    for child in placed.children[:1]:
        paint.subtree(graphics, child, child.bounds[:2])


def over_a_line(graphics, placed):
    graphics.stroke("#ff4060")
    graphics.stroke_weight(2)
    graphics.line(0, 0, *(placed.children[-1].bounds[:2] if placed.children else (9, 9)))


STEPS = [[paint.box, paint.content, paint.children], twice, not_at_all, faded, dashed, the_first_alone,
         [paint.fill("#406080"), over_a_line], [paint.children, paint.box], []]
EFFECTS = {"filter": ["blur(2px)", "drop-shadow(2px 2px 2px #00000080)", "hue-rotate(40deg)"],
           "backdrop_filter": ["invert(1)", "blur(2px)"], "mask_image": [linear("#000000", "#00000000")]}


# -- a run of changes ------------------------------------------------------------------------


class Stage:
    """One tree a history is played to, with the signals and the inner tree its description is made with."""

    def __init__(self, layout, family):
        self.layout = layout
        self.fill, self.words, self.faded = signal("#406080"), signal("signal steady"), signal(0.5)
        self.inner = Tree(60, 40, fill="#202020")
        self.tree = Tree(WIDTH, HEIGHT, layout=layout(), family=family, size=10, fill="#101820")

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
        live = {"live fill": {"fill": self.fill}, "live opacity": {"opacity": self.faded}}.get(node.move, {})
        declared = {"key": node.key, "transition": "opacity 0.5s, fill 0.5s, translate_x 0.5s", **node.declared, **live}
        if node.move == "live words":
            return text(self.words, **declared)
        if node.move == "guest":
            return image(self.inner, **declared)
        if node.kind == "text" or node.kind in ("canvas", "image"):
            return description.element(node)
        held = [self.element(description, child) for child in node.held]
        if node.move == "tied":
            return Element(TIED, held, options={"weight": 1.0 + len(node.key) % 3}, **declared)
        return (box if node.kind == "box" else row)(*held, **declared)

    def set(self, key, stated):
        self.tree.find(key).set(**stated)

    def offset(self, key, by):
        self.tree.find(key).offset = by

    def write(self, name, value):
        getattr(self, name).set(value)

    def guest(self, fill):
        self.inner.render(box(width=20, height=20, fill=fill))

    def resize(self, *size):
        self.tree.resize(*size)

    def update(self, seconds):
        self.tree.update(seconds)

    def repaint(self, key):
        self.tree.find(key).repaint()


TIED = Tied()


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
                found.move = "tied"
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
            return "set", self.key(), self.restated(["fill", "opacity", "rotate", "translate_x", "blend", "border_radius",
                                                     "box_shadow", "ink", "z_index", "overflow", "blur", "stroke",
                                                     "outline_color", "outline_style"], None)
        if chance < 0.6:
            return "offset", self.key(), pick.choice([(3, 2), (0, 0), (-20, 8)])
        if chance < 0.75:
            return "write", *pick.choice([("fill", pick.choice(["#ff8040", "#406080"])), ("faded", pick.choice([0, 0.4, 1])),
                                          ("words", pick.choice(["written", "written anew at length"]))])
        if chance < 0.8:
            return "guest", pick.choice(["#ff0000", "#00ff00"])
        if chance < 0.84:
            return "resize", *pick.choice([(WIDTH, HEIGHT), (WIDTH - 40, HEIGHT)])
        if chance < 0.88:
            return "repaint", self.key()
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
            live.play(step)
            whole.play(step)
            if number % 4 == 3:
                # Most changes are painted as they come, and some several at once.
                continue
            whole.let_go()
            assert frame(live.tree).transcript() == frame(whole.tree).transcript(), (seed, number, step[:1])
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
        inner = box(key="in", width=5, height=5, fill=fill, translate_x=moved)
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
        tree.render([box([box(key=f"{section} {index}", width=4, height=4, fill="#406080") for index in range(20)])
                     for section in range(sections)])
        tree.paint()
        before, counts = tree._drawing.engine.counts(), tree.counts
        tree.find("0 3").set(fill="#ff0000")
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
        return [box(width=9, height=9, fill=fill), box(width=9, height=9, paint=step), box(width=9, height=9, fill=fill)]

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


def test_what_stands_on_a_turned_box_drawn_with_a_sweep_is_the_same_kept_and_new():
    def described(fill):
        return box(box(width=20, height=20, fill=sweep("#ff0000", "#0000ff")), box(width=9, height=9, fill=fill),
                   rotate="30deg", width=40, height=40)

    tree, afresh = Tree(60, 60), Tree(60, 60)
    for fill in ("#ffffff", "#808080", "#00ff00"):
        tree.render(described(fill))
        tree.paint()
    afresh.render(described("#00ff00"))
    assert tree.paint().transcript() == afresh.paint().transcript()
    assert pixels(tree) == pixels(afresh)


def test_steps_that_paint_what_filters_what_is_beneath_it_twice_show_two_compositions():
    tree = Tree(60, 60, fill="#ff0000")
    tree.render(box(box(width=20, height=20, backdrop_filter="invert(1)", filter="hue-rotate(90deg)", fill="#00ff0080"),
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


# -- the table of what each declaration reaches -------------------------------------------------------


def test_the_table_of_what_a_declaration_reaches_rules_on_every_name_the_package_declares():
    from sigil.elements import PAINT, INHERITED, transition

    # What an element hands to what it holds is told apart from what it declares, and reaches every part.
    unruled = (set(PAINT) | transition.NAMES) - set(INHERITED) - clean.REACHED.keys()
    assert not unruled, f"say in sigil.elements.clean.REACHED which parts these reach: {sorted(unruled)}"


#: For each part, a declaration that draws it and two values that differ in it.
DRAWN = {"BOX": ("fill", "#ff0000", "#00ff00"), "OVER": ("outline_color", "#ff0000", "#00ff00"),
         "CUT": ("border_radius", 0, 9), "EFFECT": ("filter", "blur(1px)", "blur(3px)"),
         "CONTENT": ("object_position", "left", "right")}


@pytest.mark.parametrize("part", DRAWN)
def test_a_part_that_is_not_marked_is_painted_as_it_was_kept(monkeypatch, part):
    """What the tests above rest on: were a change not to mark the part it reaches, they would see it."""
    name, before, after = DRAWN[part]

    def described(value):
        shown = image(PICTURE, key="a", width=30, height=20, fit="contain", **{name: value}) if part == "CONTENT" else \
            box(box(width=40, height=40, fill="#ffffff"), key="a", width=20, height=20, overflow="hidden",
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
