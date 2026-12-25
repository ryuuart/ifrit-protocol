"""What an element shows that something else made: another tree, a page, a graphics or a maker of a sketch's own."""

import re
from dataclasses import dataclass

import numpy
import pytest

from sigil import Graphics, Path, Session, io, render_cpu, sketch
from sigil.compositor import stack
from sigil.elements import PAINT, Element, Kind, Tree, box, image, rule, text, var
from sigil.elements.kind import IMAGE
from sigil.page import Page, div
from sigil.page import image as page_image
from sigil.shapes import contain, inscribed
from sigil.signals import signal

RED, BLUE, WHITE = (255, 0, 0, 255), (0, 0, 255, 255), (255, 255, 255, 255)


def slider(color):
    """A box that goes from the left of a surface 40 wide to its right in a second."""
    return box(width=10, height=20, background=color, translate_x=30, transition="1s linear",
               starting_style={"translate_x": 0})


def guest_tree():
    guest = Tree(40, 20)
    guest.render(slider("red"))
    return guest


def guest_page():
    guest = Page(40, 20, stylesheet="""
        body { margin: 0 }
        #moving { width: 10px; height: 20px; background: red; animation: across 1s linear forwards }
        @keyframes across { from { transform: translateX(0) } to { transform: translateX(30px) } }""")
    guest.render(div(id="moving"))
    return guest


# -- the time a guest is painted at -------------------------------------------


@pytest.mark.parametrize("made", [guest_tree, guest_page])
def test_a_guest_of_a_tree_painted_with_no_frame_is_as_it_is_at_the_time_the_tree_was_told(made):
    tree = Tree(40, 40, background="white")
    tree.render([image(made()), slider("blue")])
    for seconds, red in ((0.0, 5), (1.0, 35)):
        tree.update(seconds)
        shown = render_cpu(tree.paint(), 40, 40)
        assert shown.pixel(red, 10) == RED and shown.pixel(40 - red, 10) == WHITE
        assert shown.pixel(red, 30) == BLUE


def test_a_guest_that_masks_an_element_is_as_it_is_at_the_time_the_tree_was_told():
    tree = Tree(40, 20, background="white")
    tree.render(box(width=40, height=20, background="blue", mask_image=guest_tree()))
    for seconds, seen in ((0.0, 5), (1.0, 35)):
        tree.update(seconds)
        shown = render_cpu(tree.paint(), 40, 20)
        assert shown.pixel(seen, 10) == BLUE and shown.pixel(40 - seen, 10) == WHITE


def through_a_page(guest):
    page = Page(40, 20, stylesheet="body { margin: 0 }")
    page.render(page_image(guest, display="block"))
    return page


@pytest.mark.parametrize("shown_by", [lambda guest: guest, through_a_page], ids=["itself", "through a page"])
@pytest.mark.parametrize("masking", [False, True], ids=["shown", "masking"])
def test_a_guest_of_a_tree_that_was_never_told_the_time_rests_as_what_is_beside_it_does(shown_by, masking):
    maker = shown_by(guest_tree())
    tree = Tree(40, 40, background="white")
    tree.render([box(width=40, height=20, background="red", mask_image=maker) if masking
                 else image(maker), slider("blue")])

    shown = render_cpu(tree.paint(), 40, 40)
    assert [[shown.pixel(x, y) for x in (5, 20, 35)] for y in (10, 30)] == [[WHITE, WHITE, RED], [WHITE, WHITE, BLUE]]


@pytest.mark.parametrize("made", [guest_tree, guest_page])
def test_a_guest_told_the_time_itself_is_as_it_was_told_in_a_tree_that_was_told_none(made):
    guest = made()
    tree = Tree(40, 20, background="white")
    tree.render(image(guest))
    guest.update(0.0)
    guest.update(0.5)
    shown = render_cpu(tree.paint(), 40, 20)
    assert [shown.pixel(x, 10) for x in (5, 20, 35)] == [WHITE, RED, WHITE]


@pytest.mark.parametrize("made", [guest_tree, guest_page])
def test_a_guest_of_a_page_painted_with_no_frame_is_as_it_is_at_the_time_the_page_was_told(made):
    page = Page(40, 20, stylesheet="body { margin: 0; background: white }")
    page.render(page_image(made(), display="block"))
    for seconds, red in ((0.0, 5), (1.0, 35)):
        page.update(seconds)
        shown = render_cpu(page.paint(), 40, 20)
        assert shown.pixel(red, 10) == RED and shown.pixel(40 - red, 10) == WHITE


# -- a guest ends at its own size ---------------------------------------------


def spilling_graphics():
    guest = Graphics(40, 20)
    guest.no_stroke()
    guest.fill("red")
    guest.rect(-30, -30, 130, 100)
    return guest


def spilling_tree():
    guest = Tree(40, 20)
    guest.render(box(width=80, height=60, flex_shrink=0, background="red"))
    return guest


def spilling_page():
    guest = Page(40, 20, stylesheet="body { margin: 0 }")
    guest.render(div(width=80, height=60, background="red"))
    return guest


SPILLING = [spilling_graphics, spilling_tree, spilling_page]


@pytest.mark.parametrize("made", SPILLING)
@pytest.mark.parametrize("stated", [
    {}, {"overflow": "hidden"}, {"border_radius": 1}, {"object_fit": "contain"}, {"object_fit": "none"},
    {"object_fit": "cover"}], ids=str)
def test_a_guest_that_draws_past_its_own_size_is_cut_there(made, stated):
    tree = Tree(100, 80, background="white")
    # Twice the guest's height, so that shown whole or at its own size it leaves room above it and below.
    tree.render(box(image(made(), width=40, height=40, **stated), padding=20))
    shown = render_cpu(tree.paint(), 100, 80)
    assert shown.pixel(40, 40) == RED
    assert [shown.pixel(*place) for place in ((40, 15), (40, 65), (15, 40), (65, 40))] == [WHITE] * 4
    whole = stated.get("object_fit") not in ("contain", "none")
    assert shown.pixel(40, 25) == shown.pixel(40, 55) == (RED if whole else WHITE)


@pytest.mark.parametrize("made", SPILLING)
def test_a_guest_of_a_page_that_draws_past_its_own_size_is_cut_there(made):
    page = Page(100, 80, stylesheet="body { margin: 0; background: white }")
    page.render(page_image(made(), display="block"))
    page.update()
    shown = render_cpu(page.paint(), 100, 80)
    assert shown.pixel(35, 15) == RED and shown.pixel(45, 15) == shown.pixel(35, 25) == WHITE


def test_a_guest_that_masks_an_element_is_a_mask_as_far_as_its_own_size():
    tree = Tree(60, 40, background="white")
    tree.render(box(width=60, height=40, background="blue", mask_image=spilling_graphics()))
    shown = render_cpu(tree.paint(), 60, 40)
    assert shown.pixel(35, 15) == BLUE and shown.pixel(45, 15) == shown.pixel(35, 25) == WHITE


def multiplying_graphics(width):
    guest = Graphics(20, 20)
    guest.no_stroke()
    guest.fill("#ffff00")
    with guest.layer(blend_mode="multiply"):
        guest.rect(0, 0, width, 20)
    return guest


def multiplying_tree(width):
    guest = Tree(20, 20)
    guest.render(box(width=width, height=20, flex_shrink=0, background="#ffff00", mix_blend_mode="multiply"))
    return guest


@pytest.mark.parametrize("made", [multiplying_graphics, multiplying_tree])
def test_what_a_guest_blends_meets_nothing_beneath_the_guest_whether_or_not_it_runs_past_its_size(made):
    for width in (19, 20, 21, 40):
        tree = Tree(40, 20, background="#00ffff")
        tree.render(image(made(width), width=20, height=20))
        page = Page(40, 20, stylesheet="body { margin: 0; background: #00ffff }")
        page.render(page_image(made(width), display="block"))
        page.update()
        for surface in (tree, page):
            shown = render_cpu(surface.paint(), 40, 20)
            assert (shown.pixel(10, 10), shown.pixel(30, 10)) == ((255, 255, 0, 255), (0, 255, 255, 255))


def test_a_guest_that_stays_within_its_size_is_drawn_with_no_layer_round_it():
    guest = Graphics(40, 20)
    guest.clear("red")
    tree = Tree(100, 60)
    drawn = Graphics(100, 60)
    drawn.draw(guest)
    assert tree.picture(image(guest, width=40, height=20)).transcript() == drawn.finish().transcript()


# -- what cannot be shown is refused where it is written ----------------------


PICTURE = spilling_graphics().finish()


@pytest.mark.parametrize("source, told", [
    (None, "None: name a file"), (numpy.zeros((4, 4)), "as an array is, with sigil.io.image"),
    (PICTURE, "image() is not given a Picture, which has no size of its own")], ids=["none", "array", "picture"])
def test_an_image_element_refuses_what_it_cannot_show_where_it_is_written(source, told):
    with pytest.raises(TypeError, match=re.escape(told)):
        image(source)
    with pytest.raises(TypeError, match=re.escape(told)):
        image(source, width=20, height=20)
    tree = Tree(40, 40, background="white")
    tree.render(image(Graphics(20, 20), key="shown"))
    if source is not None:
        with pytest.raises(TypeError, match=re.escape(told)):
            tree.find("shown").set(content=source)
        # An element made of the kind itself is refused as it is described.
        with pytest.raises(TypeError, match=re.escape(told)):
            Tree(40, 40).render(Element(IMAGE, content=source))
    tree.find("shown").set(content=spilling_graphics())
    assert render_cpu(tree.paint(), 40, 40).pixel(10, 10) == RED


def test_an_image_element_shows_the_file_it_is_named(tmp_path, monkeypatch):
    file = tmp_path / "red.png"
    io.save(io.image(numpy.full((4, 6, 3), (255, 0, 0), numpy.uint8)), file)
    monkeypatch.chdir(tmp_path)
    tree = Tree(40, 40)
    tree.render([image("red.png", key="named", align_self="flex-start"), image(file, width=20, key="path")])
    assert tree.bounds("named")[2:] == (6, 4) and render_cpu(tree.paint(), 40, 40).pixel(10, 10) == RED
    # Both show the one picture that was read.
    assert tree.find("named").element.content is tree.find("path").element.content
    with pytest.raises(FileNotFoundError, match="blue.png"):
        image("blue.png")
    # What a signal holds is a picture and no file's name.
    with pytest.raises(TypeError, match=re.escape("not 'red.png': name a file where image(...) is called")):
        Tree(40, 40).render(image(signal("red.png")))


def test_a_composition_is_shown_in_the_room_the_element_declares():
    tree = Tree(40, 40)
    tree.render([image(stack(Graphics(20, 20)), key="unsized", align_self="flex-start"),
                 image(stack(Graphics(20, 20)), key="sized", width=30, height=10)])
    assert tree.bounds("unsized")[2:] == (0, 0) and tree.bounds("sized")[2:] == (30, 10)


# -- a maker of a sketch's own that lacks something ---------------------------


class Maker:
    """A maker that answers what it was made with."""

    width = height = 10

    def __init__(self, answers=None, **sizes):
        self.answers = answers
        self.__dict__.update(sizes)

    def _paint(self, painter):
        return self.answers


class NoSize:
    def _paint(self, painter):
        return PICTURE


@pytest.mark.parametrize("shows", [
    image, page_image, lambda maker: Graphics(40, 40).image(maker, 0, 0)], ids=["element", "page", "graphics"])
@pytest.mark.parametrize("maker, told", [
    (NoSize(), "a NoSize has no 'width'"), (Maker(width=None), "'Maker.width' takes a number of units from zero"),
    (Maker(height="tall"), "'Maker.height' takes a number of units from zero"), (Maker(width=-4), "'Maker.width'"),
    (Maker(height=float("nan")), "'Maker.height'")], ids=["none", "nothing", "text", "negative", "nan"])
def test_a_maker_with_no_size_is_refused_where_it_is_given_by_its_class(shows, maker, told):
    with pytest.raises((TypeError, ValueError), match=re.escape(told)):
        shows(maker)


def test_a_maker_of_no_width_shows_nothing():
    maker = Maker(PICTURE, width=0)
    tree = Tree(40, 40, background="white")
    tree.render(image(maker, width=20, height=20))
    assert render_cpu(tree.paint(), 40, 40).pixel(10, 10) == WHITE
    page = Page(40, 40, stylesheet="body { margin: 0; background: white }")
    page.render(page_image(maker, display="block", width=20, height=20))
    page.update()
    assert render_cpu(page.paint(), 40, 40).pixel(10, 10) == WHITE


@pytest.mark.parametrize("answers", [None, Graphics(4, 4), "red"], ids=["nothing", "a graphics", "text"])
def test_a_maker_that_answers_no_picture_is_refused_by_its_class_and_the_tree_goes_on(answers):
    told = "a Maker painted .*: what a maker's '_paint' answers is a Picture"
    maker = Maker(answers)
    tree = Tree(40, 40, background="white")
    tree.render(image(maker))
    with pytest.raises(TypeError, match=told):
        tree.paint()
    page = Page(40, 40)
    page.render(page_image(maker))
    with pytest.raises(TypeError, match=told):
        page.update()

    @sketch(size=(40, 40))
    class Shows:
        def draw(self):
            return maker

    with pytest.raises(TypeError, match=told):
        Session(Shows).frame(0)
    maker.answers = PICTURE
    assert render_cpu(tree.paint(), 40, 40).pixel(5, 5) == RED


def test_a_graphics_is_told_what_it_cannot_draw_as_an_image():
    graphics = Graphics(40, 40)
    with pytest.raises(TypeError, match=r"image\(\) draws an Image, a composition or a maker, not 'portrait.png'"):
        graphics.image("portrait.png")
    with pytest.raises(TypeError, match=r"draw\(\) draws a Picture"):
        graphics.image(PICTURE, 0, 0, 10, 10)


# -- a function that may change between the times it is given ------------------


@dataclass
class Leveled:
    """Answers one of two values by the last of its levels; equal to another with equal levels, and not hashable."""

    levels: list
    low: object
    high: object

    def __call__(self, *given):
        return self.high if self.levels[-1] > 0.5 else self.low


LEVELED = {
    "a fill": lambda level: box(width=40, height=40, background=level("red", "blue")),
    "a fill in a list": lambda level: box(width=40, height=40, background=[level("red", "blue"), "transparent"]),
    "a shape": lambda level: box(width=40, height=40, background="blue",
                                 border_shape=level(Path.circle(10, 10, 5), Path.rect(0, 0, 30, 30))),
    "a fill beside a transition": lambda level: box(width=40, height=40, background=level("red", "blue"),
                                                    transition="opacity 1s"),
    "a fill over a rule's": lambda level: box(width=40, height=40, classes="dim", background=level("red", "blue")),
}


@pytest.mark.parametrize("anew", [True, False], ids=["an equal function", "the same function"])
@pytest.mark.parametrize("described", LEVELED.values(), ids=LEVELED)
def test_a_declared_function_that_cannot_be_hashed_is_asked_again_at_each_description(described, anew):
    levels, one = [0.2], {}

    def level(low, high):
        return Leveled(levels, low, high) if anew else one.setdefault("level", Leveled(levels, low, high))

    def drawn(tree):
        tree.render(box(described(level)))
        shown = render_cpu(tree.paint(), 40, 40)
        return [shown.pixel(x, y) for x, y in ((20, 20), (2, 2))]

    def fresh():
        return Tree(40, 40, stylesheet=rule(".dim", opacity=0.9))

    kept = fresh()
    before = drawn(kept)
    levels.append(0.9)
    after = drawn(kept)
    assert after == drawn(fresh()) != before
    levels.append(0.1)
    assert drawn(kept) == drawn(fresh()) == before


class Dot(Kind):
    """Fills its box with what the function in its ``look`` answers."""

    name, declares = "dot", PAINT | {"look"}

    def paint(self, graphics, placed):
        graphics.no_stroke()
        graphics.fill(placed.own["look"]["fill"](1, 1))
        graphics.rect(*placed.inner)


DOT = Dot()


def square(**declared):
    return box(width=40, height=40, **declared)


# Each is what is described, and what the tree is made with, given the function.
REACHED = {
    "a rule of the tree": (lambda level: square(classes="x"),
                           lambda level: dict(stylesheet=rule(".x", background=level))),
    "a rule of an element": (lambda level: box(square(classes="x"), stylesheet=rule(".x", background=level)), None),
    "a variable": (lambda level: box(square(background=var("level")), variables={"level": level}), None),
    "a variable past an element with a type of its own": (
        lambda level: box(box(square(background=var("level")), font_size=20), variables={"level": level}), None),
    "a variable past an element with one of its own": (
        lambda level: box(box(square(background=var("level")), variables={"other": 1}),
                          variables={"level": level}), None),
    "a variable a rule states": (lambda level: box(box(square(background=var("level")), font_size=20), classes="x"),
                                 lambda level: dict(stylesheet=rule(".x", variables={"level": level}))),
    "a variable of the surface": (lambda level: square(background=var("level")),
                                  lambda level: dict(variables={"level": level})),
    "a fallback": (lambda level: square(background=var("level", level)), None),
    "a dictionary": (lambda level: Element(DOT, width=40, height=40, look={"fill": level}), None),
    "a dictionary's variable": (lambda level: box(Element(DOT, width=40, height=40, look={"fill": var("level")}),
                                                  variables={"level": level}), None),
}


@pytest.mark.parametrize("anew", [True, False], ids=["an equal function", "the same function"])
@pytest.mark.parametrize("described, made", REACHED.values(), ids=REACHED)
def test_a_function_that_cannot_be_hashed_is_asked_again_whatever_it_reaches_the_element_by(described, made, anew):
    levels = [0.2]
    one = Leveled(levels, "red", "blue")

    def level():
        return Leveled(levels, "red", "blue") if anew else one

    def fresh():
        return Tree(40, 40, **({} if made is None else made(level())))

    def drawn(tree):
        tree.render(described(level()))
        return render_cpu(tree.paint(), 40, 40).pixel(20, 20)

    kept = fresh()
    for given, color in ((0.2, RED), (0.9, BLUE), (0.1, RED)):
        levels.append(given)
        assert drawn(kept) == drawn(fresh()) == color


def test_a_shape_fitted_to_a_box_that_is_written_anew_is_the_one_before_until_its_path_is_changed():
    def described(make, path):
        return box(square(background="blue", border_shape=make(path)), stylesheet=rule(".x", border_shape=make(path)))

    for make in (contain, inscribed, lambda path: contain(path, view_box=(0, 0, 10, 10))):
        path = Path.polygon([(0, 0), (10, 0), (10, 10)])
        tree = Tree(40, 40)
        first = tree.picture(described(make, path))
        stated = tree.counts.stated
        assert tree.picture(described(make, path)) is first and tree.counts.stated == stated
        path.line_to(0, 10)
        fresh = Tree(40, 40).picture(described(make, path))
        assert tree.picture(described(make, path)).transcript() == fresh.transcript() != first.transcript()


def test_a_function_that_moves_a_text_and_cannot_be_hashed_is_asked_again_at_each_description(instrument):
    levels = [0.2]
    describe = lambda: text("ab", move=Leveled(levels, None, {"tint": "#ff0000"}))
    kept = Tree(40, 40, font_family=instrument)
    before = kept.picture(describe()).transcript()
    levels.append(0.9)
    assert kept.picture(describe()).transcript() == Tree(40, 40, font_family=instrument).picture(
        describe()).transcript() != before


def test_elements_built_alike_are_equal_though_their_functions_cannot_be_hashed():
    levels = [0.2]
    assert box(background=Leveled(levels, "red", "blue")) == box(background=Leveled(levels, "red", "blue"))


def test_a_function_that_can_be_hashed_leaves_an_equal_description_unpainted():
    def fill(width, height):
        return "red"

    tree = Tree(40, 40)
    first = tree.picture(box(width=20, height=20, background=fill))
    assert tree.picture(box(width=20, height=20, background=fill)) is first
