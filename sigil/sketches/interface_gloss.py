"""Seven chromes on one desktop: candy gel, brushed metal, glass, moulded plastic, a translucent shell, a skinned player and the web's gloss.

Between 1998 and 2006 the controls of a screen were made of stuff. A program
could lay down a little more every year, and an illustrator with a lamp in
mind used it all. One small program about the tide is open here in each of
those years' dresses at once. The controls are the same in all: a button, a
tick, a round choice, a slider, a scroll bar, a progress bar, tabs, a field
and a tooltip. Only what they are made of differs.

Every mark is there because of a lamp and a material. The lamps are few and
named once. Gel has a panel straight above it, and all its shine is the
panel's image, which ends in a hard line because the panel ends; what comes
through gathers at the foot. Steel is scratched one way, so a round lamp is
drawn out across the scratches into a band. The band belongs to the screen:
drag the barometer and it stays. Glass takes what lies behind it, blurs it,
tints it and lights it up where it is bright, and has the room's windows in
its face; those stay too. Plastic was lit once, over the left shoulder, and
the picture was cut in nine. The shell is lit from behind. The player is cut
from whole pixels.

Under the windows the gel, the metal and the glass are taken apart, a layer
more on each piece, with what each layer is caused by and what the piece
reads as once it is there. The last piece of a row is whole but for one
layer; press a layer's name to say which. The strip at the foot has the
corner of a window as it could be laid down in four of those years.

A pointer works every control, and holds a window by its bar, or the metal
one anywhere and the shell and the player by their bodies. While a window is
in use the others sleep: gel loses its colour, plastic goes pale and glass
its tint. The water, the lamp over the metal, the default's breath, the
stripes and the readouts go by the clock. While no pointer is on the page a
drawn one holds a button and carries the glass a little way.

Menus, sounds and windows that open and close are not here, nor is glass
that bends what is behind it.

EDIT THESE FIRST: the numbers of ``PANEL_ABOVE`` in ``lights`` move the lamp
over the gel; ``BALANCE`` and ``BLUR`` in ``glass`` are how much of a pane is
its own; ``LAMP_AT`` in ``lights`` is where the tube stands over the metal;
``ACTS`` below is what the drawn pointer does.
"""

from sigil import sketch, use_time
from sigil.elements import box

from interface_gloss import apart, windows
from interface_gloss.desk import HEIGHT, WIDTH, Desk, stand_in
from interface_gloss.water import water

# What the drawn pointer does, over and over: in so many seconds it goes to a place across and down a thing, or is held and moved by so
# much. "later" is a button of the gel, and "bar" and "shut" are the glass window's.
ACTS = [
    (2.2, "later", 0.6, 0.6), (4.6, "hold", 0, 0),
    (1.6, "bar", 0.45, 0.5), (3.2, "hold", -90, 26), (3.0, "hold", 90, -26),
    (1.4, "shut", 0.5, 0.6), (1.2, "hold", 0, 0),
]


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=6, tags=("Interfaces/Desktop", "Paint/Finishes"))
def interface_gloss():
    time = use_time()
    desk = Desk(("plastic", "gel", "metal", "shell", "player", "web", "glass"))
    opened = {window.name: window for window in (opener(desk, time) for opener in windows.OPENERS)}
    things = {"later": opened["gel"].later, "bar": opened["glass"].held, "shut": opened["glass"].shut}

    def hand(thing):
        """The hand of a thing, which is the one that a pointer's events are given to."""
        return next(window.dress.hands[thing] for window in opened.values() if thing in window.dress.hands)

    acts = [(seconds, things.get(what, what), across, down) for seconds, what, across, down in ACTS]
    return box(*(window.element for window in opened.values()), *windows.notes(opened), *apart.bench(time), stand_in(desk, acts, hand),
               background=water(WIDTH, HEIGHT), position="relative")
