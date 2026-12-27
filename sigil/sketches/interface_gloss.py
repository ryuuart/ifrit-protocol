"""Seven chromes on one desktop: candy gel, brushed metal, glass, moulded plastic, a translucent shell, a skinned player and the web's gloss.

About the year 2000 the controls of a screen were made of stuff. A program
could lay down a little more every year, and an illustrator with a lamp in
mind used it all. One small program about the tide is open here in each of
those years' dresses at once. The controls are the same in all: a button, a
tick, a round choice, a slider, a scroll bar, a progress bar, tabs, a field
and a tooltip. Only what they are made of differs.

Every mark is there because of a lamp and a material. The lamps are few and
named once. Gel has a panel straight above it, and all its shine is the
panel's image, which ends in a hard line because the panel ends; what comes
through gathers at the foot. Steel is scratched one way, so a small round
lamp is drawn out across the scratches into a band. The band belongs to the
screen: drag the barometer and it stays. Glass takes what lies behind it,
blurs it, tints it and lights it up where it is bright, and has the room's
windows in its face; those stay too. Plastic was lit once, over the left
shoulder, and the picture was cut in nine. The shell is after the case of a
computer, and is lit from behind. The player is cut from whole pixels, and
its lamp was painted in.

Under the windows the gel, the metal and the glass are taken apart, each on a
tray of its own stuff: a layer more on each piece, with what each layer is
caused by and what the piece reads as once it is there. The last piece of a
row is whole but for one layer; press a piece to say which. The window at the
foot has the corner of a window as it could be laid down in four of those
years.

A pointer holds a window by its bar, or the metal, the shell and the player
anywhere, and works the buttons, ticks, choices, tabs, sliders and wheels.
What they say they do: Week and Moon draw the tide over as long, Springs goes
to the days it goes furthest and back to those it goes least, Rock changes
the bed of the sea for the whole desktop, Look is glass with nothing on it for
as long as it is held. Press a field and type; in the window in use Tab goes
to the next field or button, the space bar presses it and Return presses the
default. The close and minimise marks light and shut nothing, three of the
scroll bars have nothing to scroll, and the rows of states are held still to
be looked at.

While a window is in use the others sleep: gel loses its colour, plastic goes
pale and glass its tint. The water, the lamp over the metal, the default's
breath, the stripes and the readouts go by the clock. While no pointer is on
the page a drawn one presses Later, which goes on to the next turn of the
tide, and carries the glass a little way.

Menus, sounds and windows that open and close are not here, nor is glass
that bends what is behind it.

EDIT THESE FIRST: the numbers of ``PANEL_ABOVE`` in ``lights`` move the lamp
over the gel; ``BALANCE`` and ``BLUR`` in ``glass`` are how much of a pane is
its own; ``LAMP_AT`` in ``lights`` is where the lamp over the metal hangs;
``ACTS`` below is what the drawn pointer does.
"""

from sigil import sketch, use_time
from sigil.elements import box
from sigil.signals import computed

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
    desk = Desk(("gel", "metal", "shell", "player", "web", "glass", "plastic"))
    opened = {window.name: window for window in (opener(desk, time) for opener in windows.OPENERS)}
    things = {"later": opened["gel"].later, "bar": opened["glass"].held, "shut": opened["glass"].shut}

    def hand(thing):
        """The hand of a thing, which is the one that a pointer's events are given to."""
        return next(window.dress.hands[thing] for window in opened.values() if thing in window.dress.hands)

    acts = [(seconds, things.get(what, what), across, down) for seconds, what, across, down in ACTS]
    return box(*(window.element for window in opened.values()), *windows.notes(opened), *apart.bench(desk, time), stand_in(desk, acts, hand),
               background=computed(lambda: water(WIDTH, HEIGHT, bed=desk.bed())), position="relative",
               on_key_down=lambda event: desk.key(event.key, True), on_key_up=lambda event: desk.key(event.key, False))
