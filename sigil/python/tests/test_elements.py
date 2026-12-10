import pytest

from sigil import Graphics
from sigil.elements import PAINT, Composer, Element, Kind, LAYOUT, Placed, box, canvas, each, grid, image, row, text
from sigil.elements.style import length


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


def test_what_an_element_cannot_declare_is_refused_where_it_is_written():
    with pytest.raises(TypeError, match="'colour' is not something a box declares"):
        box(colour="red")
    with pytest.raises(ValueError, match="on a row: 'sideways' is not a value of 'flex-direction'"):
        row(flex_direction="sideways")
    with pytest.raises(TypeError, match="'width' takes a number or CSS text"):
        box(width=True)
    with pytest.raises(TypeError, match="a child is an element, text or a list of them"):
        box(object())


def test_elements_are_values_and_children_are_flattened():
    def channel(name):
        return row(text(name), key=name, gap=4)

    tree = box("heading", [channel("a"), None], each(["b"], channel), padding=8)
    assert [child.kind.name for child in tree.children] == ["text", "row", "row"]
    assert tree.children[0].content == "heading"
    assert tree == box("heading", channel("a"), channel("b"), padding=8)
    assert tree != box("heading", channel("a"), channel("b"), padding=9)


def test_a_description_is_laid_out_as_boxes():
    composer = Composer(200, 100)
    composer.render(row(box(key="a", width=30, height=20), box(key="b", flex_grow=1, height=20),
                        gap=10, padding=5, key="row"))
    assert composer.bounds("row") == (0, 0, 200, 30)
    assert composer.bounds("a") == (5, 5, 30, 20)
    assert composer.bounds("b") == (45, 5, 150, 20)
    assert composer.find("a").content == (5, 5, 30, 20)
    assert composer.bounds("missing") is None

    composer.render(grid((box(key=name, height=10) for name in "abc"), grid_template_columns="1fr 1fr", gap=20))
    assert [composer.bounds(name) for name in "abc"] == [(0, 0, 90, 10), (110, 0, 90, 10), (0, 30, 90, 10)]


def test_describing_again_keeps_what_did_not_change():
    composer = Composer(200, 100)

    def tree(order, wide):
        return row((box(key=name, width=40 if name == wide else 20, height=10) for name in order))

    composer.render(tree("abc", "a"))
    placed = {name: composer.find(name) for name in "abc"}
    assert [composer.bounds(name)[0] for name in "abc"] == [0, 40, 60]

    composer.render(tree("cab", "b"))
    # The same three, moved and restyled, not three new ones.
    assert {name: composer.find(name) for name in "abc"} == placed
    assert [composer.bounds(name)[0] for name in "cab"] == [0, 20, 40]
    assert composer.bounds("a")[2] == 20 and composer.bounds("b")[2] == 40

    composer.render(tree("b", "b"))
    assert composer.find("b") is placed["b"] and composer.find("a") is None
    # The surface, the row and one box.
    assert len(composer) == 3

    # Children without keys keep their place by kind and order.
    composer.render(box(text("one"), box(), text("two")))
    first = composer.root.children[0].children
    composer.render(box(text("one"), text("three")))
    second = composer.root.children[0].children
    assert second[0] is first[0] and second[1] is first[2] and len(composer) == 4


def test_text_is_set_in_what_it_inherits_and_wraps_at_its_box(instrument):
    # Every letter of the instrument advances 0.6 em and a space 0.3 em.
    composer = Composer(200, 100, family=instrument, size=10, line_height=1.0)
    composer.render(box(
        text("abcde", key="plain"),
        box(text("abcde", key="large"), text("abcde", key="own", size=30), size=20, ink="#ff0000"),
        key="column", align_items="start",
    ))
    assert composer.bounds("plain") == (0, 0, 30, 10)
    # The inner box is as wide as its widest text, and stretches the other to it.
    assert composer.bounds("large") == (0, 10, 90, 20)
    assert [line.width for line in composer.find("large").text.lines] == [60]
    assert composer.bounds("own") == (0, 30, 90, 30)
    assert composer.find("plain").ink == "#000000" and composer.find("own").ink == "#ff0000"
    assert composer.find("large").text.text == "abcde" and len(composer.find("large").text.glyphs) == 5

    # Two words of 30 and a space of 3 do not fit in 40: the text wraps and the box grows down.
    composer.render(box(text("abcde abcde", key="wrapped"), width=40, key="narrow"))
    assert composer.bounds("wrapped") == (0, 0, 40, 20)
    assert [line.width for line in composer.find("wrapped").text.lines] == [30, 30]
    assert composer.bounds("narrow") == (0, 0, 40, 20)

    # The same element with other text is the same placed element, measured anew.
    wrapped = composer.find("wrapped")
    composer.render(box(text("abcde", key="wrapped"), width=40, key="narrow"))
    assert composer.find("wrapped") is wrapped and composer.bounds("wrapped") == (0, 0, 40, 10)


def test_each_element_paints_at_its_rectangle():
    composer = Composer(100, 60, fill="#000000")
    composer.render(row(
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
    assert composer.paint().transcript() == expected.finish().transcript()


def test_a_sketch_moves_and_repaints_an_element_between_layout_and_paint():
    seen = []

    def marked(graphics, placed):
        seen.append(placed.bounds)
        placed.paint_own(graphics)
        graphics.no_stroke()
        graphics.fill("#ffffff")
        graphics.rect(0, 0, 4, 4)

    composer = Composer(100, 40)
    tree = row(box(key="a", width=20, height=20, fill="#ff0000"),
               box(key="b", width=20, height=20, fill="#00ff00", paint=marked))
    composer.render(tree)
    still = composer.paint()

    composer.find("b").offset = (0, 10)
    moved = composer.paint()
    assert moved != still and seen == [(20, 0, 20, 20)] * 2
    # Layout did not move: the offset is paint's alone, and it is hit where it is painted.
    assert composer.bounds("b") == (20, 0, 20, 20)
    assert composer.hit(25, 25) is composer.find("b") and composer.hit(25, 5) is None
    assert composer.hit(5, 5) is composer.find("a") and composer.hit(90, 5) is None

    # Describing again puts the element back where layout has it.
    composer.render(tree)
    assert composer.find("b").offset == (0, 0) and composer.paint() == still


def test_an_image_element_takes_its_source_size_and_shows_a_maker():
    dial = Graphics(40, 20)
    dial.clear("#336699")
    composer = Composer(200, 60)
    composer.render(row(image(dial, key="natural"), image(dial, key="scaled", width=80), align_items="start"))
    assert composer.bounds("natural") == (0, 0, 40, 20)
    assert composer.bounds("scaled") == (40, 0, 80, 40)
    assert isinstance(composer.find("scaled"), Placed)

    shown = composer.picture().transcript()
    assert shown.count("#336699") == 2

    composer.render(image(object(), width=10, height=10))
    with pytest.raises(TypeError, match="an image element shows an image or a maker"):
        composer.paint()


def test_a_composer_is_a_maker_a_session_shows():
    from sigil import sketch
    from sigil.session import Session

    @sketch(size=(64, 32))
    class Shown:
        def setup(self):
            self.composer = Composer(64, 32, fill="#102030")

        def draw(self):
            self.composer.render(box(width=10, height=10, fill="#ffffff"))
            return self.composer

    frame = Session(Shown).run_to(0.0)
    image = frame.render("cpu")
    assert (image.width, image.height) == (64, 32)
    pixels = image.rgba8()
    assert tuple(pixels[:4]) == (255, 255, 255, 255) and tuple(pixels[-4:]) == (0x10, 0x20, 0x30, 255)


def test_what_is_mounted_is_changed_in_place_with_no_new_description(instrument):
    composer = Composer(200, 100, family=instrument, size=10, line_height=1.0)
    composer.render(row(box(text("abc", key="label"), key="a", width=30, height=20), box(key="b", width=30, height=20)))
    a, label = composer.find("a"), composer.find("label")

    a.set(width=50, fill="#ff0000", size=20)
    assert composer.find("a") is a and composer.bounds("a") == (0, 0, 50, 20)
    assert composer.bounds("b") == (50, 0, 30, 20)
    # The type an element states reaches the text in it.
    assert composer.find("label") is label and label.bounds == (0, 0, 50, 20)
    assert [line.width for line in label.text.lines] == [36]
    assert "#ff0000" in composer.paint().transcript()

    label.set(content="abcde", size=10)
    assert label.text.text == "abcde" and [line.width for line in label.text.lines] == [30]
    assert label.bounds == (0, 0, 50, 10)
    # Taking a declaration back leaves what was changed inside the element as it is.
    a.set(width=None, fill=None)
    assert label.text.text == "abcde" and composer.bounds("a") == (0, 0, 30, 20) and "#ff0000" not in composer.paint().transcript()

    composer.resize(100, 50)
    assert composer.root.bounds == (0, 0, 100, 50) and composer.find("a") is a

    composer.render(row(box(key="b")))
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

    composer = Composer(200, 50, ink="#00ff00")
    composer.render(box(meter(0.5, key="half", fill="#222222", padding=2), meter(0.25, key="quarter"),
                        align_items="start"))
    assert composer.bounds("half") == (0, 0, 54, 8)
    assert composer.find("half").inner == (2, 2, 50, 4)
    assert composer.bounds("quarter") == (0, 8, 25, 8)

    expected = Graphics(200, 50)
    expected.no_stroke()
    expected.fill("#222222")
    expected.rect(0, 0, 54, 8)
    expected.fill("#00ff00")
    expected.rect(2, 2, 50, 4)
    with expected.state():
        expected.translate(0, 8)
        expected.rect(0, 0, 25, 8)
    assert composer.paint().transcript() == expected.finish().transcript()

    # The same placed element measures anew when what its size depends on changes.
    composer.find("quarter").set(level=1.0)
    assert composer.bounds("quarter") == (0, 8, 100, 8)
    with pytest.raises(TypeError, match="'level' is not something a box declares"):
        box(level=1)


def test_a_composer_places_by_whatever_layout_it_is_given(instrument):
    from sigil.elements import Layout, Place

    class Fan(Layout):
        """Every element at its declared size, or its content's; children fanned out by a step from the corner."""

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
                    float(child.element.layout.get("width", "0px")[:-2]), float(child.element.layout.get("height", "0px")[:-2]))
                child.place = Place(index * self.step[0], index * self.step[1], *size)
                self.fan(child)

    fan = Fan((10, 5))
    composer = Composer(100, 50, layout=fan, family=instrument, size=10, line_height=1.0)
    composer.render([box(text("abc", key="label"), key="a", width=20, height=20, fill="#ff0000"),
                     box(key="b", width=20, height=20)])
    assert composer.bounds("a") == (0, 0, 20, 20)
    assert composer.bounds("b") == (10, 5, 20, 20)
    assert composer.bounds("label") == (0, 0, 18, 10)
    assert composer.hit(25, 20) is composer.find("b")
    assert "#ff0000" in composer.paint().transcript()

    composer.render([box(key="b", width=20, height=20)])
    assert composer.bounds("b") == (0, 0, 20, 20)
    assert fan.told == [("mounted", None), ("mounted", "a"), ("mounted", "label"), ("mounted", "b"),
                        ("released", "label"), ("released", "a")]
