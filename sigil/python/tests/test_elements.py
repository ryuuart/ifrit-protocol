import pytest

from sigil import Graphics
from sigil.elements import PAINT, BoxLayout, Tree, Element, Kind, LAYOUT, Placed, box, canvas, each, grid, image, row, text
from sigil.elements.layout import length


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


def test_what_an_element_cannot_declare_is_refused_by_the_layout_it_is_mounted_under():
    tree = Tree(100, 50)
    with pytest.raises(TypeError, match="'colour' is not something a box declares under BoxLayout. "
                                        "BoxLayout takes align_content, .*; a box itself declares border_color, "):
        tree.render(box(colour="red"))
    with pytest.raises(ValueError, match="on a row under BoxLayout: 'sideways' is not a value of 'flex-direction'"):
        tree.render(row(flex_direction="sideways"))
    with pytest.raises(TypeError, match="'width' takes a number or CSS text"):
        tree.render(box(width=True))
    with pytest.raises(TypeError, match="'margins' is not something a box declares under BoxLayout"):
        Tree(100, 50, margins=4)
    with pytest.raises(TypeError, match="a child is an element, text or a list of them"):
        box(object())

    # A refused description leaves nothing mounted, and the next starts afresh.
    tree.render(box(key="kept"))
    with pytest.raises(TypeError, match="'colour'"):
        tree.render([box(key="kept"), box(box(colour="red"))])
    assert (len(tree), tree.root, tree.find("kept"), len(tree.layout._boxes)) == (0, None, None, 1)

    # A refused restatement leaves the element as it was.
    tree.render(box(key="a", width=10, height=10))
    with pytest.raises(TypeError, match="'depth' is not something a box declares under BoxLayout"):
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

    described = box("heading", [channel("a"), None], each(["b"], channel), padding=8)
    assert [child.kind.name for child in described.children] == ["text", "row", "row"]
    assert described.children[0].content == "heading"
    assert described == box("heading", channel("a"), channel("b"), padding=8)
    assert described != box("heading", channel("a"), channel("b"), padding=9)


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


def test_describing_again_keeps_what_did_not_change():
    tree = Tree(200, 100)

    def described(order, wide):
        return row((box(key=name, width=40 if name == wide else 20, height=10) for name in order))

    tree.render(described("abc", "a"))
    placed = {name: tree.find(name) for name in "abc"}
    assert [tree.bounds(name)[0] for name in "abc"] == [0, 40, 60]

    tree.render(described("cab", "b"))
    # The same three, moved and restyled, not three new ones.
    assert {name: tree.find(name) for name in "abc"} == placed
    assert [tree.bounds(name)[0] for name in "cab"] == [0, 20, 40]
    assert tree.bounds("a")[2] == 20 and tree.bounds("b")[2] == 40

    tree.render(described("b", "b"))
    assert tree.find("b") is placed["b"] and tree.find("a") is None
    # The surface, the row and one box.
    assert len(tree) == 3

    # Children without keys keep their place by kind and order.
    tree.render(box(text("one"), box(), text("two")))
    first = tree.root.children[0].children
    tree.render(box(text("one"), text("three")))
    second = tree.root.children[0].children
    assert second[0] is first[0] and second[1] is first[2] and len(tree) == 4


def test_text_is_set_in_what_it_inherits_and_wraps_at_its_box(instrument):
    # Every letter of the instrument advances 0.6 em and a space 0.3 em.
    tree = Tree(200, 100, family=instrument, size=10, line_height=1.0)
    tree.render(box(
        text("abcde", key="plain"),
        box(text("abcde", key="large"), text("abcde", key="own", size=30), size=20, ink="#ff0000"),
        key="column", align_items="start",
    ))
    assert tree.bounds("plain") == (0, 0, 30, 10)
    # The inner box is as wide as its widest text, and stretches the other to it.
    assert tree.bounds("large") == (0, 10, 90, 20)
    assert [line.width for line in tree.find("large").text.lines] == [60]
    assert tree.bounds("own") == (0, 30, 90, 30)
    assert tree.find("plain").ink == "#000000" and tree.find("own").ink == "#ff0000"
    assert tree.find("large").text.text == "abcde" and len(tree.find("large").text.glyphs) == 5

    # Two words of 30 and a space of 3 do not fit in 40: the text wraps and the box grows down.
    tree.render(box(text("abcde abcde", key="wrapped"), width=40, key="narrow"))
    assert tree.bounds("wrapped") == (0, 0, 40, 20)
    assert [line.width for line in tree.find("wrapped").text.lines] == [30, 30]
    assert tree.bounds("narrow") == (0, 0, 40, 20)

    # The same element with other text is the same placed element, measured anew.
    wrapped = tree.find("wrapped")
    tree.render(box(text("abcde", key="wrapped"), width=40, key="narrow"))
    assert tree.find("wrapped") is wrapped and tree.bounds("wrapped") == (0, 0, 40, 10)


def test_each_element_paints_at_its_rectangle():
    tree = Tree(100, 60, fill="#000000")
    tree.render(row(
        box(key="a", width=20, height=20, fill="#ff0000"),
        box(key="b", width=20, height=20, fill="#00ff00", border_width=2, border_color="#0000ff"),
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
        expected.stroke_weight(2)
        expected.rect(1, 1, 18, 18)
    inner = Graphics(10, 10)
    inner.clear("#ffffff")
    expected.draw(inner.finish(), 75, 15)
    assert tree.paint().transcript() == expected.finish().transcript()


def test_a_sketch_moves_and_repaints_an_element_between_layout_and_paint():
    seen = []

    def marked(graphics, placed):
        seen.append(placed.bounds)
        placed.paint_own(graphics)
        graphics.no_stroke()
        graphics.fill("#ffffff")
        graphics.rect(0, 0, 4, 4)

    tree = Tree(100, 40)
    described = row(box(key="a", width=20, height=20, fill="#ff0000"),
               box(key="b", width=20, height=20, fill="#00ff00", paint=marked))
    tree.render(described)
    still = tree.paint()

    tree.find("b").offset = (0, 10)
    moved = tree.paint()
    assert moved != still and seen == [(20, 0, 20, 20)] * 2
    # Layout did not move: the offset is paint's alone, and it is hit where it is painted.
    assert tree.bounds("b") == (20, 0, 20, 20)
    assert tree.hit(25, 25) is tree.find("b") and tree.hit(25, 5) is None
    assert tree.hit(5, 5) is tree.find("a") and tree.hit(90, 5) is None

    # Describing again puts the element back where layout has it.
    tree.render(described)
    assert tree.find("b").offset == (0, 0) and tree.paint() == still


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

    tree.render(image(object(), width=10, height=10))
    with pytest.raises(TypeError, match="an image element shows an image or a maker"):
        tree.paint()


def test_a_tree_is_a_maker_a_session_shows():
    from sigil import sketch
    from sigil.session import Session

    @sketch(size=(64, 32))
    class Shown:
        def setup(self):
            self.tree = Tree(64, 32, fill="#102030")

        def draw(self):
            self.tree.render(box(width=10, height=10, fill="#ffffff"))
            return self.tree

    frame = Session(Shown).run_to(0.0)
    image = frame.render("cpu")
    assert (image.width, image.height) == (64, 32)
    pixels = image.rgba8()
    assert tuple(pixels[:4]) == (255, 255, 255, 255) and tuple(pixels[-4:]) == (0x10, 0x20, 0x30, 255)


def test_what_is_mounted_is_changed_in_place_with_no_new_description(instrument):
    tree = Tree(200, 100, family=instrument, size=10, line_height=1.0)
    tree.render(row(box(text("abc", key="label"), key="a", width=30, height=20), box(key="b", width=30, height=20)))
    a, label = tree.find("a"), tree.find("label")

    a.set(width=50, fill="#ff0000", size=20)
    assert tree.find("a") is a and tree.bounds("a") == (0, 0, 50, 20)
    assert tree.bounds("b") == (50, 0, 30, 20)
    # The type an element states reaches the text in it.
    assert tree.find("label") is label and label.bounds == (0, 0, 50, 20)
    assert [line.width for line in label.text.lines] == [36]
    assert "#ff0000" in tree.paint().transcript()

    label.set(content="abcde", size=10)
    assert label.text.text == "abcde" and [line.width for line in label.text.lines] == [30]
    assert label.bounds == (0, 0, 50, 10)
    # Taking a declaration back leaves what was changed inside the element as it is.
    a.set(width=None, fill=None)
    assert label.text.text == "abcde" and tree.bounds("a") == (0, 0, 30, 20) and "#ff0000" not in tree.paint().transcript()

    tree.resize(100, 50)
    assert tree.root.bounds == (0, 0, 100, 50) and tree.find("a") is a

    tree.render(row(box(key="b")))
    with pytest.raises(ValueError, match="no longer mounted"):
        a.set(width=10)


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
            super().paint(graphics, placed)
            x, y, width, height = placed.inner
            graphics.no_stroke()
            graphics.fill(placed.ink)
            graphics.rect(x, y, width, height)

    METER = Meter()

    def meter(level, **declared):
        return Element(METER, level=level, **declared)

    tree = Tree(200, 50, ink="#00ff00")
    tree.render(box(meter(0.5, key="half", fill="#222222", padding=2), meter(0.25, key="quarter"),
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
                child.place = Place(index * self.step[0], index * self.step[1], *size, z=child.settings.lift)
                self.fan(child)

    fan = Fan((10, 5))
    tree = Tree(100, 50, layout=fan, family=instrument, size=10, line_height=1.0)
    tree.render([box(text("abc", key="label"), key="a", width=20, height=20, fill="#ff0000"),
                     box(key="b", width=20, height=20)])
    assert tree.bounds("a") == (0, 0, 20, 20)
    assert tree.bounds("b") == (10, 5, 20, 20)
    assert tree.bounds("label") == (0, 0, 18, 10)
    assert tree.hit(25, 20) is tree.find("b")
    assert "#ff0000" in tree.paint().transcript()

    tree.render([box(key="b", width=20, height=20)])
    assert tree.bounds("b") == (0, 0, 20, 20)
    assert fan.told == [("mounted", None), ("mounted", "a"), ("mounted", "label"), ("mounted", "b"),
                        ("released", "label"), ("released", "a")]

    # A layout's settings are its own: the box layout's are not this one's, and the refusal says what is.
    assert Fan.settings() == {"width": "float", "height": "float", "lift": "float"}
    with pytest.raises(TypeError, match="'padding' is not something a box declares under Fan. "
                                        "Fan takes height, lift, width; a box itself declares"):
        tree.render(box(padding=4))

    # A setting named as a declaration of type would never reach its layout, so the tree refuses the layout.
    class Sized(Layout):
        @dataclass(frozen=True)
        class Settings:
            size: float = 0.0

    with pytest.raises(TypeError, match="Sized names a setting size, which every element already declares"):
        Tree(100, 50, layout=Sized())

    # The nearer of two that overlap is painted last and is the one a point hits.
    tree.render([box(key="near", width=20, height=20, lift=1, fill="#00ff00"),
                 box(key="far", width=20, height=20, fill="#0000ff")])
    assert tree.hit(15, 10) is tree.find("near")
    painted = tree.paint().transcript()
    assert painted.index("#0000ff") < painted.index("#00ff00")
