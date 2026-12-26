"""The Library of Babel as an architect's section, over the squared notebook of the man who walks in it.

An architect chose an eye, and the building without end stopped by itself along a line. The eye stands before a plane that goes
along one row of rooms, level with a floor, and looks down past it. A row that never ends runs to a point, a well that never ends
runs to another, and the whole building lies on one side of the line between those two: it needs no other edge. The rest of the
sheet is paper.

WHAT THE TALE COUNTS. A room has six sides: four are books from floor to ceiling and two stand free. A wall has five shelves, a
shelf thirty-two books of one format, a book 410 pages, a page forty lines of some eighty letters, and there are twenty-five
symbols. The storey is hardly more than a librarian. A very low rail goes round a wide well. A free side gives on a hall: a
closet at either hand, one to sleep in standing, a stair that winds up and down, and a mirror. Two round lamps to a room, whose
light is too little and never stops.

WHAT IT LEAVES A BUILDER. The size: a shelf says it, so the size of a leaf of paper is chosen here, and the shelf, the wall, the
storey, the well and the hall follow. How rooms join: whoever crosses a room from one free side to the next turns by the same
angle every time, so free sides that touch bring him back after three rooms and those with one wall between after six. Only
opposite sides go on. So there are rows, side by side, that never meet, and one of them is cut here.

HOW THE SHEET IS MADE. Set out in lead, from the plan and the eye to the two points; inked, heaviest where the plane cuts, less
where a form ends against depth, a hair within a form; then washed. A coat of ink keeps back a part of the light. How many coats a
place of a wall has is how few lux the two lamps leave it, worked out for one room and laid in all, so that a coat ends where a
line of equal light runs. One coat more for every floor down is no light that fails, for all floors are lit alike: it is the
draughtsman's convention for depth. Lamps, and the pools under them, stay paper to the last floor, and round a lamp there is one
coat of thin yellow, led out with water. What the plane cuts is carmine, thinly. One man is blue, and what he has walked is the
one red line.

WHO IS IN IT. A body is what is tailored round its joints; its hair, its collar, its hands and its face are so much of a surface
as is turned to the eye. A face has a brow, a nose and a mouth and the shade under each, laid with the brush first, and hair has
lines only on the side that the lamp leaves dark.

A BOOK IS ITS PLACE. Room, wall, shelf and volume are one number; written in base twenty-five it is as long as a book, and a
shuffle that can be undone makes the text of it. The traveller opens in every room the volume at the same place, finds where most
of the word he looks for stands in it, copies that page and goes on. Below his page is what he has worked out of it.

EDIT THESE FIRST
  SOUGHT: the words he looks for, one after another, in the symbols below: twenty-two small letters, of which k, q, w and x are
    none, the comma, the full stop and the space.
  START, PLACE: the room he sets out from, and in each the wall, 1 or 2 since the cut takes the others away, the shelf from the
    floor and the volume that he opens. The sheet begins two rooms on.
  LEAF, PAGE: how thick a leaf is and how wide and high a page, in metres. The library is as large as they say, and says so where
    a man could not stand in it or the plane would miss its wells.
  LUMENS: the light of a lamp.
  AWAY, YAW, DIP: how far the eye stands before the plane in metres, and how far it is turned along the row and down, in degrees.
  LEAD, INK, LIGHT, DEPTH, RED, WORDS, MAN: from which second to which each is done.
"""

from functools import cache
from math import exp, radians

import numpy as np
from borges_library import notebook
from borges_library.bodies import Dress
from borges_library.board import BARE, HEIGHT, WIDTH, Board, View, over
from borges_library.building import COATS, TREADS, Library, Mason
from borges_library.numbering import Search
from borges_library.people import Person
from borges_library.sheet import INKED, SHOWN, Sheet
from borges_library.traveller import Moving, Way
from sigil.compositor import shader
from sigil.elements import box, canvas

from sigil import Path, motion, sketch, use_time

SOUGHT, START, PLACE = ("babel", "orden", "libro"), 1941, (2, 4, 20)
LEAF, PAGE, LUMENS = 0.0002, (0.235, 0.315), 220
AWAY, YAW, DIP = 4.3, 48, 40

LEAD, INK, LIGHT, DEPTH, RED, WORDS, MAN = (0.0, 2.6), (2.6, 8.6), (9.0, 15.4), (15.6, 22.6), (22.4, 24.0), (22.8, 25.0), (24.2, 25.8)
COPIES, FOUND, LEAVES = (4.0, 25.4), 26.4, 30.5              # the page of the first room, the word in it, and when he goes on
ROOMS, OFF, TAKEN = 3, 2.6, 1.3                              # rooms to a sheet, and the seconds in which he leaves it and it is taken away
FASTER = 2.0                                                 # how much sooner every later sheet is made

PAPER = "#f2ebd9"


def cast(of):
    """Who is there, by room along the row and storey: what each does, where, and which way he faces."""
    lane, rail, shelf = of.ring * 3**0.5 / 2, of.well + 0.27, of.reach - of.deep - 0.34
    at = lambda turn, far: (far * np.cos(radians(turn)), far * np.sin(radians(turn)))
    tread = 0.24                                             # the turn of the stair at the middle of its first tread
    smock, cap, clerk = Dress("thin", coat="pale", belt=False, stout=1.12), Dress("cropped", True, "slate", 1.12), Dress("parted", coat="umber", long=0.62, belt=False)
    scholar = Dress("cropped", coat="slate", long=1.1)
    old, porter, dust = Dress("grey", coat="slate", long=1.22, collar="up"), Dress("cropped", True, "brown", 0.55, belt=False, stout=1.1), Dress("parted")
    return {
        (0, 0): [Person("sleeps", (-0.62, -of.reach - 0.37), radians(82), dust)],
        (0, -1): [Person("reaches", at(210, shelf + 0.02), radians(-120), scholar), Person("sits", at(152, shelf + 0.02), radians(42), clerk)],
        (0, -2): [Person("lets go", at(207, rail), radians(62), smock)],
        (0, -3): [Person("reads", at(236, lane), radians(110), porter)],
        (0, -4): [Person("crouches", at(205, shelf - 0.05), radians(-118), clerk)],
        (0, -5): [Person("carries", at(246, lane), radians(-30), old)],
        (0, -7): [Person("leans", at(212, rail + 0.10), radians(62), smock)],
        (1, 0): [Person("climbs", (of.shaft[0] + 0.36 * np.cos(tread), of.shaft[1] - 0.36 * np.sin(tread)), radians(-150), clerk, up=of.storey / TREADS)],
        (1, -1): [Person("lets go", at(245, rail), radians(25), cap)],
        (1, -2): [Person("leans", at(247, rail + 0.10), radians(23), dust)],
        (1, -3): [Person("reads", at(262, lane), radians(-10), old)],
        (1, -5): [Person("carries", at(240, lane), radians(100), porter)],
        (2, -1): [Person("lets go", at(256, rail), radians(14), smock)],
        (2, -2): [Person("sits", at(262, lane + 0.05), radians(75), clerk)],
        (2, -4): [Person("reads", at(262, lane), radians(35), dust)],
        (3, 0): [Person("reaches", at(212, shelf), radians(-120), porter)],
        (3, -1): [Person("stands", at(262, lane), radians(40), cap)],
    }


def part(time, hours):
    """How much of a piece of work is done."""
    return min(max((time - hours[0]) / (hours[1] - hours[0]), 0.0), 1.0)


def seen_of(library, view, people):
    """How many of the people the eye reaches: those of whom it has the head or the breast before it."""
    count = 0
    for room, who in people.items():
        for each in who:
            places = library.base(*room) + [(each.place[0], each.up + up, each.place[1]) for up in (0.5, 1.0, 1.4)]
            count += bool(library.reached(view, places).any()) and each.shown
    return count


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=28.6, tags=("Studies/Literature", "Diagrams/Architecture"))
def borges_library():
    time = use_time()
    search = Search(SOUGHT, START, PLACE)
    of = Library(LEAF, PAGE, LUMENS)
    view = View((of.cut + AWAY, of.storey - of.floor / 2, 1.55), radians(YAW), radians(DIP), 600, (640, 560))
    way = Way(of, PLACE)
    people = cast(of)
    finished = Board(view, INKED)
    mason = Mason(of, finished, people, way)
    mason.build()
    sheet = Sheet(view, of)
    light, depth = sheet.trials()
    for x, y, coats in light:
        finished.lay(Path.rect(x, y, 19, 14), BARE, coats)
    for x, y, floors in depth:                               # on one coat of the light, as a floor has it that the lamps do not reach
        finished.floors = floors
        finished.lay(Path.rect(x, y, 19, 14), BARE, 1)
    finished.floors = 0
    drawings = finished.drawings()
    program = sheet.program((4.6, 0.2, 0.2, 0.1))
    lamps = np.array([(x, y, wide) for place, x, y, wide in mason.lamps if of.reached(view, place)[0]])
    lead = sheet.lead(mason.points(), lamps)
    counted = *mason.counted, seen_of(of, view, people)
    # One volume is let go in each room that he comes to.
    givers = [(room, each) for room, who in people.items() for each in who if each.does == "lets go"]
    moving = Moving(of, view, givers)
    stays = LEAVES + (ROOMS - 1) * way.period + OFF

    def moment(now):
        """What sheet it is, how far its making has come, how long ago he left the first room of it, and where he is."""
        number, since, speed = 0, now, 1.0
        while since > (lasts := stays - LEAVES * (1 - 1 / speed)) + TAKEN:
            number, since, speed = number + 1, since - lasts - TAKEN, FASTER
        made = since * speed if since * speed < LEAVES else LEAVES + since - LEAVES / speed
        gone = made - LEAVES
        if gone < 0:
            done = part(made, COPIES)
            here = way.moment(0, way.period - 0.01)._replace(done=done)
        else:
            n = min(int(gone / way.period) + 1, ROOMS)
            here = way.moment(n, gone - (n - 1) * way.period)
        return number, made, gone, here, max(since - lasts, 0) / TAKEN

    @cache
    def words(number):
        return sheet.numbered(number + 1, counted, START + 2 + number * ROOMS)

    def drawn(pen, number, made, here, let_go):
        """A sheet at a moment of its making."""
        layers = drawings
        if made > MAN[0] and here is not None:
            above = moving.sets(here, part(made, (MAN[0], MAN[0] + 0.5)), part(made, (MAN[0] + 0.4, MAN[1])), let_go)
            layers = [over(below, *on) for below, *on in zip(drawings, *above, strict=True)]
        walked = here.along + 6 * (1 - part(made, MAN)) if here is not None and made > MAN[0] else -1e6
        inked = part(made, INK)
        pen.image(shader(SHOWN, *layers, lead, words(number), **program, coats=(COATS * part(made, LIGHT), part(made, DEPTH)), red=part(made, RED),
                         walked=walked if made > MAN[0] else 1e6, lead=(2300 * part(made, LEAD), 0.8, 0.5), ruled=2.6 * exp(6.2 * inked) if inked < 1 else 1e9, edge=2.6 * inked - 1.6,
                         lettered=(100 * 60 * HEIGHT / 100 * part(made, (1.2, 2.6)), 60 * (400 + 300 * part(made, WORDS)) if made > WORDS[0] else 0.0)), 0, 0, WIDTH, HEIGHT)

    def show(pen):
        number, made, gone, here, taken = moment(time())
        let_go = [gone - 1.2 - index * way.period if gone > 0 else -1.0 for index in range(len(givers))]
        if taken:                                            # the next sheet lies under this one
            drawn(pen, number + 1, 0.0, None, let_go)
            pull = motion.smoothstep(0, 1, taken)
            pen.translate(-1.12 * WIDTH * pull, 60 * pull)
            pen.rotate(-0.10 * pull)
            with pen.layer(shadow=(6, 8, 24, "#2a1c1070")):
                pen.no_stroke()
                pen.fill(PAPER)
                pen.rect(0, 0, WIDTH, HEIGHT)
        drawn(pen, number, made, here, let_go)

    def book(pen):
        number, made, gone, here, _ = moment(time())
        room = START + 2 + number * ROOMS + here.copies
        notebook.shown(pen, search, room, here.done, here.done >= 1 and (made > FOUND if gone < 0 else True), here.turned)

    whole = dict(position="absolute", inset=0)
    return box(canvas(show, **whole), canvas(book, **whole), background=PAPER)
