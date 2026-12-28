"""Seven chromes on one desktop: candy gel, brushed metal, glass, moulded plastic, a translucent shell, the web's gloss, and a player in six skins.

About the year 2000 the controls of a screen were made of stuff. A program
could lay down a little more every year, and an illustrator with a lamp in
mind used it all. One small program about the tide is open here in six of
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
computer, and is lit from behind.

The seventh is a chrome that anybody could make. The program of a player
brought no look with it, only a table: how big each picture has to be, which
rectangles are cut out of it and where in the window each is laid. A skin
was those pictures. So one player is open here six times, in six skins of
this sketch's own, on that one skeleton of 275 by 116 pixels, and what is
alike in them is the skeleton. Steel, plastic, glass, walnut, resin and
phosphor each answer to a lamp, and it was painted in: a window that is
dragged takes its shine along. A thing cannot be faint there or cast a
shadow, since a pixel is in the window or cut away. All six are one program.
Press a key in any and it goes down in all, each on the half of the picture
that its own skin drew for it.

Under the windows a skin is laid open as its twelve pictures, two skins side
by side, with every rectangle that is cut from them and where it lands on the
bare ground. A window is put together from each, a piece at a time: what is
laid just now is lit in its picture and in the window, in both at once. Then
the gel, the metal and the glass are taken apart, each on a tray of its own
stuff: a layer more on each piece, with what each layer is caused by and
what the piece reads as once it is there. The last piece of a row is whole
but for one layer; press a piece to say which. The window at the foot has
the corner of a window as it could be laid down in four of those years.

A pointer holds a window by its bar, or the metal and the shell anywhere,
and works the buttons, ticks, choices, tabs, sliders and wheels. What they
say they do: Week and Moon draw the tide over as long, Springs goes to the
days it goes furthest and back to those it goes least, Rock changes the bed
of the sea for the whole desktop, Look is glass with nothing on it for as
long as it is held. On a player the keys, the three sliders, shuffle and
repeat work, a press on the bars has them as a line, D doubles the large one
or brings it back and PL puts the list away. Press a name in the list and
the large one wears it, and whichever wore it takes the other. A press in a
hole of the pane of every second pixel goes to what is behind it, so that
one is best taken by its name. Nothing sounds; EQ and the other letters
light and do nothing. D stays lit on the large one while it is doubled. Z, X, C, V and B are the five keys while a player is
in use. Press a field and type; in the window in use Tab goes to the next
field or button, the space bar presses it and Return presses the default.
The close and minimise marks light and shut nothing. The scroll bars of the
metal, the shell, the page and the list of the players have nothing to
scroll, and the rows of states are held still to be looked at.

While a window is in use the others sleep: gel loses its colour, plastic
goes pale and glass its tint. The water, the lamp over the metal, the
default's breath, the stripes and the readouts go by the clock. While no
pointer is on the page a drawn one takes a skin from the list, holds Next,
presses Later, which goes on to the next turn of the tide, and carries the
glass a little way.

Menus, sounds and windows that open and close are not here, nor is glass
that bends what is behind it.

EDIT THESE FIRST: the numbers of ``PANEL_ABOVE`` in ``lights`` move the lamp
over the gel; ``BALANCE`` and ``BLUR`` in ``glass`` are how much of a pane
is its own; ``LAMP_AT`` in ``lights`` is where the lamp over the metal
hangs; ``DRESSES`` below is who wears what, and ``ACTS`` what the drawn
pointer does. To paint a skin, begin from one of the modules of ``skins``:
it has to give the pictures of ``skeleton``, and nothing else has to be told
of it.
"""

from sigil import sketch, use_time
from sigil.elements import box
from sigil.signals import computed

from interface_gloss import apart, deck, windows
from interface_gloss.desk import HEIGHT, WIDTH, Desk, stand_in
from interface_gloss.skins import chequer_pane, harbour_office, lampshell, night_watch, rolled_plate, sweetwater
from interface_gloss.water import water

# What the drawn pointer does, over and over: in so many seconds it goes to a place across and down a thing, or is held and moved by so
# much. "later" is a button of the gel, and "bar" and "shut" are the glass window's.
ACTS = [
    (2.4, "list", 0.25, 0.436), (0.7, "hold", 0, 0), (2.0, "player", 0.44, 0.85), (1.8, "hold", 0, 0),
    (1.6, "later", 0.6, 0.6), (0.6, "hold", 0, 0),
    (1.6, "bar", 0.45, 0.5), (3.2, "hold", -90, 26), (3.0, "hold", 90, -26),
    (1.4, "shut", 0.5, 0.6), (1.2, "hold", 0, 0), (2.0, "list", 0.25, 0.138), (0.7, "hold", 0, 0), (1.4, "list", 0.6, 0.93),
]

# The dresses, in the order they are listed: what the large player wears, then the three under it and the two on the desktop.
DRESSES = rolled_plate, lampshell, chequer_pane, harbour_office, sweetwater, night_watch
BLOCK, LOOSE = (99, 1292), [(556, 922), (556, 1096)]
PLAYERS = "player 0", "list", *(f"player {place}" for place in range(1, len(DRESSES)))


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=6, tags=("Interfaces/Desktop", "Paint/Finishes"))
def interface_gloss():
    time = use_time()
    desk = Desk(("gel", "metal", "shell", *PLAYERS, "web", "glass", "plastic"))
    opened = {window.name: window for window in (opener(desk, time) for opener in windows.OPENERS)}
    player, players = deck.docked(desk, time, [dress.skin() for dress in DRESSES], *BLOCK, LOOSE)
    things = {"later": opened["gel"].later, "bar": opened["glass"].held, "shut": opened["glass"].shut,
              "player": players[0].element, "list": players[1].element}

    def hand(thing):
        """The hand of a thing, which is the one that a pointer's events are given to."""
        return next(dress.hands[thing] for dress in desk.dresses.values() if thing in dress.hands)

    acts = [(seconds, things.get(what, what), across, down) for seconds, what, across, down in ACTS]
    return box(*(window.element for window in opened.values()), *windows.notes(opened), *(window.element for window in players),
               windows.skinned(BLOCK), *apart.bench(desk, time, player), stand_in(desk, acts, hand),
               background=computed(lambda: water(WIDTH, HEIGHT, bed=desk.bed())), position="relative",
               on_key_down=lambda event: desk.key(event.key, True), on_key_up=lambda event: desk.key(event.key, False))
