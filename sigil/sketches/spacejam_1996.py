"""The page of a film as a browser of 1996 showed it, on the screen of a computer with a modem.

THE LANGUAGE. A page of that year is a document and its files. The document has no word for where a picture goes, so its
makers set the sky out with a table: eleven things go round a name because of five columns, cells that span two or three
of them, and empty lines that hold a planet down. Its files are GIFs, few colours each, a pixel there or not, packed so
that all of it is 65,043 bytes, which is eighteen seconds of a telephone line. A screen of 1280 by
1024 pixels fills the memory of its card at one byte to a pixel, so all that is on it is 216 colours, and any other is a
scatter of two of them. The browser shows what it has: first the frames, by the sizes that the document tells, then four
pictures at once, rows from the top down or, in an interlaced file, every eighth row pulled down over the seven it has
not got yet.

HOW IT IS MADE. As that was. `browser.py` reads the document and lays its tables out by the rule of the day, and the
planets come to stand where they stood. Each picture is drawn at its own size and saved as a real GIF, and what is seen
of it is what its first bytes unpack to. The desktop is drawn in whole pixels with the hints that its faces carry. The
three windows beside the page show the making: the source with the table that it comes to, what was asked for and when it
came, and one file opened, before it was saved and after.

Reload is pressed, the page comes, a ball bounces, and the pointer goes round the planets. Then BORDER is set to 1 in the
source, which draws the table that was there all along.

EDIT THESE FIRST
  LINE_SPEED, HASTE: what the modem brings in a second, in bytes, and how much faster than that it is shown.
  DITHERED: whether the screen scatters its colours or takes the nearest.
  spacejam_1996/page.html: the page; its tables, and what is in each cell. The planets go where it sends them.
  spacejam_1996/tour.csv: where the pointer rests, and when. art.py: every picture, by the name of its file.
"""

import csv
from math import ceil
from typing import NamedTuple

from sigil import Frame, io, sketch, use_frame, use_time
from sigil.elements import box, image
from sigil.motion import clamp, smoothstep
from sigil.signals import computed
from spacejam_1996 import windows
from spacejam_1996.site import FOLDER, PAGE, Site
from spacejam_1996.windows import BROWSER, OPENED, PLACE, REQUESTS, SOURCE

LINE_SPEED, HASTE = 3600, 2.5
CONNECT = 0.8                       # the seconds it takes to find the host and hear from it
DITHERED = True
RULED = 0.7                         # how long after the pointer comes to the source the table is ruled
UNPACK = 0.9                        # the seconds in which an opened file is shown to unpack
TITLES = ["Netscape - [Space Jam]", "Netscape - [Source of...", "Requests to www.spacej...", "One file, opened"]

with open(FOLDER / "tour.csv", encoding="utf-8", newline="") as file:
    TOUR = [(float(stop["arrive"]), float(stop["leave"]), stop["target"]) for stop in csv.DictReader(file)]
ROUND = TOUR[-1][1]


class Moment(NamedTuple):
    """All that the page and its source show, which are drawn again as any of it changes."""

    lines: int                      # of the document that are in
    is_read: bool
    is_papered: bool
    rows: tuple                     # that are out, of each picture
    ball: int
    over: str
    is_editing: bool
    is_ruled: bool


@sketch(size=(windows.WIDTH, windows.HEIGHT), capture_at=11.6, tags=("Interfaces/Web",))
def spacejam_1996():
    time = use_time()
    site = Site(LINE_SPEED * HASTE, CONNECT, DITHERED)
    document, sky = site.files["index.html"], site.files["bg_stars"]
    told = (f"{len(site.files)} files, {site.total:,} bytes: {site.total / LINE_SPEED:.0f} seconds at {LINE_SPEED:,} a second, "
            f"shown {HASTE} times as fast. Four at once share the line.")

    visit = computed(lambda: int(time() // ROUND))
    seconds = computed(lambda: time() % ROUND)
    is_loading = computed(lambda: seconds() < site.ends)

    def resting():
        """Where the pointer rests and since when, or nothing while it is on its way."""
        return next(((target, arrive) for arrive, leave, target in TOUR if arrive <= seconds() <= leave), ("", 0))

    def moment():
        now, (target, since) = seconds(), resting()
        share = document.share(now)
        return Moment(int(share * len(site.document.source)), share == 1, sky.share(now) == 1,
                      tuple(file.rows(now) for file in site.pictures), int(time() * 10) % 6,
                      target if target in site.files else "", target == "border", target == "border" and now > since + RULED)

    now = computed(moment)

    def opened():
        """Which file is open, and how many of its rows are out: the first under way, or the last that was pointed at."""
        at = seconds()
        if is_loading():
            coming = [file for file in site.pictures if file.marks[0][0] <= at < file.marks[-1][0] and file.picture.height > 20]
            file = coming[0] if coming else site.files["jamlogo"]
            return file.name, file.rows(at) if coming else 0
        seen = [(target, arrive) for arrive, _, target in TOUR if arrive <= at and target in site.files]
        name, since = seen[-1] if seen else ("jamlogo", -UNPACK)
        gif = site.files[name].gif
        return name, gif.rows_at(clamp((at - since) / UNPACK))

    def pointer():
        """Where the pointer is: at rest, or on its way from one rest to the next."""
        at = seconds()
        for (_, leave, here), (arrive, _, there) in zip(TOUR, TOUR[1:]):
            if at <= leave:
                return stand(here)
            if at < arrive:
                share, start, end = smoothstep(leave, arrive, at), stand(here), stand(there)
                return tuple(round(a + share * (b - a)) for a, b in zip(start, end))
        return stand(TOUR[-1][2])

    def stand(target):
        if target == "reload":
            return windows.RELOAD
        if target == "border":
            return SOURCE[0] + 208, SOURCE[1] + 180
        picture = site.files[target].picture
        return PLACE[0] + picture.x + picture.width // 2, PLACE[1] + picture.y + round(picture.height * 0.6)

    def says():
        """The line at the foot of the browser."""
        at, over = seconds(), now().over
        if at < CONNECT:
            return "Connect: Contacting host: www.spacejam.com..." if at < 0.35 else "Connect: Host contacted. Waiting for reply..."
        if is_loading():
            come = received()
            return (f"{come / site.total:.0%} of {site.total / 1024:.0f}K (at {LINE_SPEED / 1024:.1f}K/sec, "
                    f"{ceil((site.total - come) / LINE_SPEED)} secs remaining)")
        return f"http://www.spacejam.com/{site.files[over].picture.href}" if over else "Document: Done"

    def received():
        return sum(file.share(seconds()) * file.size for file in site.files.values())

    def pressed():
        return "loading" if is_loading() else "pressed" if seconds() > ROUND - 0.3 else "idle"

    def whole():
        """The pictures that are all there."""
        return {file.name for file in site.pictures if file.share(seconds()) == 1}

    def lights():
        """The modem's two: it is sending or receiving, and it flickers."""
        return is_loading(), is_loading() and int(time() * 12) % 3 > 0

    def live(at, draw, *asked):
        """A part of the screen, painted again only when what it asks for is answered otherwise."""
        answers = [computed(each) for each in asked]
        left, top, width, height = at
        return image(computed(lambda: io.image(draw(*(each() for each in answers)).pixels)),
                     position="absolute", left=left, top=top, width=width, height=height)

    def within(window, left, top, width, height):
        return window[0] + left, window[1] + top, width, height

    @use_frame
    def greet(frame: Frame):
        """The counter's picture is made anew for whoever comes."""
        if visit() != site.visit:
            site.count(visit())

    hand = computed(lambda: bool(now().over))
    place = computed(pointer)
    pointers = [image(io.image(windows.pointer(name)), position="absolute", left=-left, top=0, width=wide, height=high,
                      translate_x=computed(lambda: place()[0]), translate_y=computed(lambda: place()[1]),
                      opacity=computed(lambda is_hand=name == "hand": float(hand() == is_hand)))
                for name, left, wide, high in (("arrow", 0, 11, 19), ("hand", 5, 17, 21))]

    return box(
        image(io.image(windows.desktop(site, told).pixels), position="absolute", left=0, top=0, width=windows.WIDTH, height=windows.HEIGHT),
        live(within(BROWSER, 4, 4, 642, 18), lambda is_away: windows.caption(BROWSER, "Netscape - [Space Jam]", not is_away),
             lambda: now().is_editing),
        live(within(BROWSER, *windows.TOOLBAR), windows.toolbar, pressed),
        live(within(BROWSER, *windows.THROBBER), windows.throbber, lambda: int(time() * 12) / 12 if is_loading() else None),
        live(within(BROWSER, *PLACE, *PAGE), lambda moment: windows.page(site, moment), now),
        live(within(BROWSER, *windows.STATUS), windows.status, says),
        live(within(BROWSER, *windows.PROGRESS), windows.progress, lambda: received() / site.total if is_loading() else 0),
        live(within(SOURCE, 4, 4, 616, 18), lambda is_here: windows.caption(SOURCE, "Netscape - [Source of: http://www.spacejam.com/]", is_here),
             lambda: now().is_editing),
        live(within(SOURCE, *windows.LISTED), lambda moment: windows.listing(site, moment), now),
        live(within(SOURCE, *windows.DIAGRAM), lambda *asked: windows.diagram(site, *asked), lambda: now().over,
             lambda: now().is_read, whole),
        live(within(REQUESTS, *windows.CHART), lambda at: windows.arrivals(site, at), lambda: min(seconds(), site.ends)),
        live(OPENED, lambda name: windows.opened(site, name), lambda: opened()[0]),
        live(within(OPENED, 230, 43, *windows.WELL), lambda file: windows.developing(site, *file), opened),
        live(windows.TASKBAR, lambda *said: windows.taskbar(TITLES, *said), lambda: int(now().is_editing),
             lambda: f"11:{(42 + visit()) % 60:02} PM", lights),
        *pointers,
        image_rendering="pixelated",
    )
