"""What an element shows that something else made: another tree, a page, a graphics or a maker of a sketch's own."""

import pytest

from sigil import Graphics, render_cpu
from sigil.elements import Tree, box, image
from sigil.page import Page, div
from sigil.page import image as page_image

RED, BLUE, WHITE = (255, 0, 0, 255), (0, 0, 255, 255), (255, 255, 255, 255)


def slider(color):
    """A box that goes from the left of a surface 40 wide to its right in a second."""
    return box(width=10, height=20, fill=color, translate_x=30, transition="1s linear",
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
    tree = Tree(40, 40, fill="white")
    tree.render([image(made()), slider("blue")])
    for seconds, red in ((0.0, 5), (1.0, 35)):
        tree.update(seconds)
        shown = render_cpu(tree.paint(), 40, 40)
        assert shown.pixel(red, 10) == RED and shown.pixel(40 - red, 10) == WHITE
        assert shown.pixel(red, 30) == BLUE


def test_a_guest_that_masks_an_element_is_as_it_is_at_the_time_the_tree_was_told():
    tree = Tree(40, 20, fill="white")
    tree.render(box(width=40, height=20, fill="blue", mask_image=guest_tree()))
    for seconds, seen in ((0.0, 5), (1.0, 35)):
        tree.update(seconds)
        shown = render_cpu(tree.paint(), 40, 20)
        assert shown.pixel(seen, 10) == BLUE and shown.pixel(40 - seen, 10) == WHITE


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
    guest.render(box(width=80, height=60, flex_shrink=0, fill="red"))
    return guest


def spilling_page():
    guest = Page(40, 20, stylesheet="body { margin: 0 }")
    guest.render(div(width=80, height=60, background="red"))
    return guest


SPILLING = [spilling_graphics, spilling_tree, spilling_page]


@pytest.mark.parametrize("made", SPILLING)
@pytest.mark.parametrize("stated", [
    {}, {"overflow": "hidden"}, {"border_radius": 1}, {"fit": "contain"}, {"fit": "none"}, {"fit": "cover"}], ids=str)
def test_a_guest_that_draws_past_its_own_size_is_cut_there(made, stated):
    tree = Tree(100, 80, fill="white")
    # Twice the guest's height, so that shown whole or at its own size it leaves room above it and below.
    tree.render(box(image(made(), width=40, height=40, **stated), padding=20))
    shown = render_cpu(tree.paint(), 100, 80)
    assert shown.pixel(40, 40) == RED
    assert [shown.pixel(*place) for place in ((40, 15), (40, 65), (15, 40), (65, 40))] == [WHITE] * 4
    whole = stated.get("fit") not in ("contain", "none")
    assert shown.pixel(40, 25) == shown.pixel(40, 55) == (RED if whole else WHITE)


@pytest.mark.parametrize("made", SPILLING)
def test_a_guest_of_a_page_that_draws_past_its_own_size_is_cut_there(made):
    page = Page(100, 80, stylesheet="body { margin: 0; background: white }")
    page.render(page_image(made(), display="block"))
    page.update()
    shown = render_cpu(page.paint(), 100, 80)
    assert shown.pixel(35, 15) == RED and shown.pixel(45, 15) == shown.pixel(35, 25) == WHITE


def test_a_guest_that_masks_an_element_is_a_mask_as_far_as_its_own_size():
    tree = Tree(60, 40, fill="white")
    tree.render(box(width=60, height=40, fill="blue", mask_image=spilling_graphics()))
    shown = render_cpu(tree.paint(), 60, 40)
    assert shown.pixel(35, 15) == BLUE and shown.pixel(45, 15) == shown.pixel(35, 25) == WHITE


def test_a_guest_that_stays_within_its_size_is_drawn_with_no_layer_round_it():
    guest = Graphics(40, 20)
    guest.clear("red")
    tree = Tree(100, 60)
    drawn = Graphics(100, 60)
    drawn.draw(guest)
    assert tree.picture(image(guest, width=40, height=20)).transcript() == drawn.finish().transcript()
