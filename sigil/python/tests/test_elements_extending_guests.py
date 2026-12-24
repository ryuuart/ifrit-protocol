"""What an element shows that something else made: another tree, a page, a graphics or a maker of a sketch's own."""

import pytest

from sigil import render_cpu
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
