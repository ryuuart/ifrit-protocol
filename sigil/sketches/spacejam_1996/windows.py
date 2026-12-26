"""The four windows of the desktop, each a still part drawn once and what is laid over it as things change."""

import numpy as np

from .browser import LINE, Table
from .desktop import BLACK, FACE, GREAT, LIGHT, LITTLE, MARKS, NAVY, RED, ROMAN, SHADE, TEAL, TYPED, WHITE, YELLOW, Screen, bold, length, rgb
from .gif import on_screen
from .site import PAGE

WIDTH, HEIGHT = 1280, 1024
# Where each stands on the screen, and how large it is.
BROWSER = 0, 0, 650, 996
SOURCE = 654, 2, 624, 330
REQUESTS = 654, 336, 624, 326
OPENED = 654, 666, 624, 328
TASKBAR = 0, 996, WIDTH, 28

TOOLS = [("back", "Back", 2), ("forward", "Forward", 51), ("home", "Home", 100), ("reload", "Reload", 157),
         ("images", "Images", 206), ("open", "Open", 255), ("print", "Print", 304), ("find", "Find", 353), ("stop", "Stop", 410)]
TOOLBAR, TOOL = (4, 46, 470, 43), (49, 42)      # and how large one of its buttons is
RELOAD = 161 + 24, 46 + 20          # the middle of one
PLACE = 5, 148                      # where the page is, in the browser's window
STATUS = 34, 976, 470, 17
PROGRESS = 508, 976, 96, 17
THROBBER = 592, 94, 50, 50


def caption(window, title, is_active):
    """The caption of a window, by itself."""
    whole = Screen(window[2], 26)
    whole.caption(title, is_active)
    return whole.part(4, 4, window[2] - 8, 18)


def pointer(name):
    """One of the two pointers, on nothing."""
    rows = np.array([list(row) for row in MARKS[name]])
    return np.dstack([np.where((rows == "w")[..., None], rgb(WHITE), rgb(BLACK)), np.where(rows == ".", 0, 255)]).astype(np.uint8)


# The browser.

def browser():
    window = Screen(*BROWSER[2:])
    window.window("Netscape - [Space Jam]", True)
    x = 9
    for name in ("File", "Edit", "View", "Go", "Bookmarks", "Options", "Directory", "Window", "Help"):
        window.write(name, x, 25)
        window.rect(x, 37, length(name[0]) - 1, 1, BLACK)
        x += length(name) + 14
    window.ridge(41), window.ridge(90)
    window.mark("link", 8, 98)
    window.write("Location:", 26, 98)
    window.sunken(76, 95, 508, 20)
    window.write("http://www.spacejam.com/", 81, 98)
    window.raised(566, 97, 16, 16), window.mark("down", 570, 102)
    x = 8
    for name in ("What's New?", "What's Cool?", "Destinations", "Net Search", "People", "Software"):
        wide = length(name) + 22
        window.button(name, x, 119, wide, 21), window.rect(x, 139, wide, 1, BLACK)
        x += wide + 2
    window.sunken(PLACE[0] - 2, PLACE[1] - 2, PAGE[0] + 4, PAGE[1] + 4, BLACK)
    window.mark("key", 7, 981)
    window.mark("mail", 616, 980)
    return window


def toolbar(state):
    """The buttons: Stop can be pressed while there is something to stop, and Reload is held down as it is pressed."""
    bar = Screen(*TOOLBAR[2:])
    for name, words, x in TOOLS:
        is_dim, is_down = name in ("back", "forward", "images") or name == "stop" and state != "loading", name == "reload" and state == "pressed"
        (bar.sunken if is_down else bar.raised)(x, 0, *TOOL, FACE)
        bar.mark(name, x + 17 + is_down, 7 + is_down, is_dim)
        bar.write(words, x + (TOOL[0] - length(words, LITTLE)) // 2 + is_down, 25 + is_down, face=LITTLE, is_dim=is_dim)
    return bar


def throbber(moment):
    """The browser's letter on the rim of a planet. While a page is on its way, meteors fall behind it."""
    side = THROBBER[2]
    down, across = np.mgrid[:side, :side]
    level = np.clip(1.1 * down / side, 0, 1)[..., None]
    sky = np.array([0, 40, 50]) * (1 - level) + np.array([20, 190, 200]) * level
    if moment is not None:
        for index in range(4):
            along = (moment * 1.1 + index * 0.27) % 1
            x, y = 14 + 17 * index - 34 * along + 8, -6 + 56 * along
            behind = (across - x) * 0.52 - (down - y) * 0.85        # how far back along its path, and to the side of it
            aside = abs((across - x) * 0.85 + (down - y) * 0.52)
            sky += 255 * np.where((behind >= 0) & (behind < 15) & (aside < 0.9), 1 - behind / 15, 0)[..., None]
    sky[np.hypot(across - 25, down - 98) < 63] = 0
    shown = Screen(side, side, BLACK)
    shown.pixels[:] = on_screen(np.clip(sky, 0, 255), True)
    for shift, color in ((1, BLACK), (0, WHITE)):
        shown.write("N", 9 + shift, -2 + shift, color, GREAT)
    shown.edge(0, 0, side, side, BLACK, WHITE)
    return shown


def status(words):
    shown = Screen(*STATUS[2:])
    shown.field(0, 0, *shown.size)
    shown.write(words, 5, 2)
    return shown


def progress(share):
    shown = Screen(*PROGRESS[2:])
    shown.field(0, 0, *shown.size)
    shown.rect(2, 2, round(share * (PROGRESS[2] - 4)), PROGRESS[3] - 4, NAVY)
    return shown


def page(site, moment):
    """The page as far as it has come: its tables stand once the document is read, since every picture's size is in it."""
    shown = Screen(*PAGE, BLACK)
    if moment.is_papered:
        shown.pixels[:] = site.sky
    if not moment.is_read:
        return shown
    for y, line in site.document.words:
        across = sum(each.width + 5 if hasattr(each, "width") else length(each, ROMAN) for each in line)
        x = (PAGE[0] - across) // 2
        for each in line:
            if hasattr(each, "width"):
                each.x, each.y = x + 5, y
            else:
                shown.write(each, x, y, RED, ROMAN)
                x += length(each, ROMAN)
    for file, rows in zip(site.pictures, moment.rows):
        at = file.picture
        if file.name == "fastbreak" and rows == at.height:
            shown.show(site.bounce[moment.ball], at.x, at.y)
        elif rows == at.height:
            shown.show(file.lit if file.name == moment.over else file.screen, at.x, at.y)
        elif rows:
            shown.show(file.gif.shown(rows, file.screen), at.x, at.y)
        elif at.width > 60 or at.height > 20:       # its frame, with what it will be in words
            frame = shown.part(at.x, at.y, at.width, at.height)
            frame.field(0, 0, at.width, at.height)
            lines = at.alt.split() if at.width < 120 else [at.alt]
            for index, words in enumerate(lines):
                frame.write(words, 4, 3 + 13 * index, RED, ROMAN)
    if moment.is_ruled:
        for table in site.document.flow:
            if isinstance(table, Table):
                x, y, width, height = table.box
                for inset in range(2):
                    shown.edge(x + inset - 2, y + inset - 2, width + 4 - 2 * inset, height + 4 - 2 * inset, FACE, SHADE)
                for cell in table.cells:
                    x, y, width, height = cell.box
                    shown.edge(x - 1, y - 1, width + 2, height + 2, SHADE, FACE)
    return shown


# The document's source, and the table it makes.

LISTED, ROW = (6, 26, 330, 298), 14
DIAGRAM = 344, 60, 251, 218         # where the table is drawn, at half its size


def table_of(site):
    return [each for each in site.document.flow if isinstance(each, Table)][2]


def source(site):
    window = Screen(*SOURCE[2:])
    window.window("Netscape - [Source of: http://www.spacejam.com/]")
    table, (left, top, *_) = table_of(site), DIAGRAM
    window.write("Its columns and its rows come to, in pixels:", left, 28)
    x = left + 2
    for wide in table.columns:
        words = str(wide)
        window.write(words, round(x + wide / 4 - length(words, LITTLE) / 2), 46, NAVY, LITTLE)
        x += (wide + 4) / 2
    y = top + 2
    for high in table.heights:
        if high:
            window.write(str(high), left + 253, round(y + high / 4 - 6), NAVY, LITTLE)
        y += (high + 4) / 2
    off = site.off()
    window.write(f"Of {len(off)} pictures {sum(1 for each in off if not each)} stand on the pixel where", left, 287)
    window.write(f"the page had them, and the rest at most {max(off)} away.", left, 301)
    return window


def diagram(site, over, is_read, whole):
    """The cells of the table at half their size, each line broken in them, and the pictures they hold down."""
    table = table_of(site)
    left, top, width, height = table.box
    shown = Screen(width // 2 + 1, height // 2 + 1)
    shown.edge(0, 0, *shown.size, WHITE, SHADE)
    for cell in table.cells if is_read else ():
        x, y, wide, high = ((cell.box[0] - left) // 2, (cell.box[1] - top) // 2, cell.box[2] // 2, cell.box[3] // 2)
        pictures = [each for each in cell.content if each]
        is_over = any(each.name == over for each in pictures)
        shown.rect(x, y, wide, high, "#ffffcc" if is_over else WHITE), shown.edge(x - 1, y - 1, wide + 2, high + 2, SHADE, WHITE)
        for each in pictures:
            file = site.files[each.name]
            pixels = file.screen[1::2, 1::2]
            at = (each.x - left) // 2, (each.y - top) // 2
            shown.rect(*at, pixels.shape[1], pixels.shape[0], BLACK if each.name in whole else FACE)
            if each.name in whole:
                shown.show(pixels, *at)
            first = at[1] - cell.content.count(None) * LINE // 2
            for line in range(cell.content.count(None)):
                shown.rect(at[0], first + line * LINE // 2 + 8, pixels.shape[1], 1, "#cccccc")
                shown.mark("return", at[0] + pixels.shape[1] // 2 - 3, first + line * LINE // 2 + 2)
    return shown


def line_of(site, moment):
    """Which line of the source is told of: the picture's under the pointer, the table's as it is ruled, or the last there is."""
    if moment.is_editing:
        return max(index for index, line in enumerate(site.document.source) if line.startswith("<table width=500"))
    if moment.over:
        return site.files[moment.over].picture.line
    return None


def listing(site, moment):
    """As many lines of the source as there is room for, the one that is told of marked."""
    shown, chosen = Screen(*LISTED[2:]), line_of(site, moment)
    shown.sunken(0, 0, *shown.size)
    rows = (shown.size[1] - 4) // ROW
    first = max(0, moment.lines - rows if chosen is None else min(chosen - rows // 2, moment.lines - rows))
    for index in range(first, min(first + rows, moment.lines)):
        y, words = (index - first) * ROW + 2, site.document.source[index]
        if moment.is_ruled:
            words = words.replace("border=0", "border=1")
        is_chosen = chosen is not None and (index == chosen or moment.over and index in (chosen - 1, chosen + 1))
        if is_chosen:
            shown.rect(2, y, shown.size[0] - 4, ROW, NAVY)
        tone = WHITE if is_chosen else BLACK
        shown.part(0, 0, shown.size[0] - 2, shown.size[1]).write(words, 5, y, tone, TYPED)
    return shown


# What was asked for, and when it came.

LINES, STEP = (6, 26, 612, 276), 14
CHART = 270, 47, 346, 253           # the part of the list that changes
TIMES, PACE = 304, 36               # where the time begins in the list, and how many pixels a second is
COLUMNS = [("File", 0, 98), ("Served", 98, 150), ("Here", 150, 198), ("Rows", 198, 262), ("In", 262, 300)]


def requests(site, told):
    window = Screen(*REQUESTS[2:])
    window.window("Requests to www.spacejam.com")
    window.sunken(*LINES)
    left, top = LINES[0] + 2, LINES[1] + 2
    for name, start, end in [*COLUMNS, ("", 300, 608)]:
        window.raised(left + start, top, end - start, 17), window.write(name, left + start + 4, top + 1)
    origin = left + TIMES
    for second in range(int(site.ends) + 1):
        window.write(f"{second} s" if not second else str(second), origin + second * PACE + 2, top + 1)
    for index, file in enumerate(site.files.values()):
        y = top + 19 + index * STEP
        window.write(file.name if "." in file.name else f"{file.name}.gif", left + 4, y)
        for words, end in ((f"{file.size:,}", 146), (f"{file.here:,}" if file.gif else "", 194)):
            window.write(words, left + end - length(words), y)
        window.write("interlaced" if file.is_interlaced else "in order" if file.gif else "", left + 204, y)
    window.write(told, 10, 307)
    return window


def arrivals(site, seconds):
    """A bar for each file from when it was asked for: its frame as long as it takes, filled as far as it has come."""
    shown = Screen(*CHART[2:], WHITE)
    for second in range(int(site.ends) + 1):
        shown.rect(TIMES - 262 + second * PACE, 0, 1, shown.size[1], LIGHT)
    for index, file in enumerate(site.files.values()):
        y = 1 + index * STEP
        start, end = (TIMES - 262 + round(time * PACE) for time in (file.marks[0][0], file.marks[-1][0]))
        share = file.share(seconds)
        if share:
            words = f"{share:.0%}"
            shown.write(words, 34 - length(words), y)
            now = TIMES - 262 + round(min(seconds, file.marks[-1][0]) * PACE)
            shown.rect(start, y + 2, max(2, now - start), 9, NAVY)
            for time, _ in file.marks[1:-1]:            # another was done, or begun, and the line shared out anew
                if time < seconds:
                    shown.rect(TIMES - 262 + round(time * PACE), y + 2, 1, 9, "#6699ff")
        shown.edge(start - 1, y + 1, max(4, end - start + 2), 11, SHADE, SHADE)
    if seconds < site.ends:
        shown.rect(TIMES - 262 + round(seconds * PACE), 0, 1, shown.size[1], RED)
    return shown


# One file opened.

WELL, SMALL = (214, 170), (148, 88)


def opened(site, name):
    """A picture before it was saved, its colours, and what it is after each quarter of its rows."""
    file = site.files[name]
    gif, height, width = file.gif, *file.gif.numbers.shape
    zoom = zoom_of(file)
    window = Screen(*OPENED[2:])
    window.window(f"{name}.gif ({zoom}:1)")
    window.write("As it was drawn", 9, 27), window.write("As the file and the screen have it", 229, 27)
    window.sunken(8, 41, WELL[0] + 4, WELL[1] + 4, BLACK), window.sunken(228, 41, WELL[0] + 4, WELL[1] + 4, BLACK)
    lay(window.part(10, 43, *WELL), matted(file, zoom))
    window.write(f"{len(gif.table) - 1} colors and one that is nothing", 452, 27)
    for index, color in enumerate(gif.table[:-1]):
        x, y = 453 + index % 16 * 10, 43 + index // 16 * 10
        window.rect(x, y, 9, 9, BLACK)
        window.part(x + 1, y + 1, 7, 7).pixels[:] = on_screen(np.broadcast_to(color, (7, 7, 3)), site.dithered)
    whole = width * height
    for index, words in enumerate([
            f"{width} x {height} is {whole:,} pixels,", f"packed in {gif.codes:,} codes:",
            f"{len(gif.data):,} bytes, {8 * len(gif.data) / whole:.1f} bits a pixel.",
            f"The page's own had {file.size:,}." if file.here == len(gif.data) else f"All its frames are {file.here:,}.", "", "The screen has 216 colors, and", "any other is a scatter of those."]):
        window.write(words, 453, 90 + 15 * index)
    for index, rows in enumerate(file.passes):
        x = 8 + 153 * index
        window.write(f"{rows} of {height} rows, {gif.bytes_at(rows):,} bytes", x + 1, 219, face=LITTLE)
        window.sunken(x, 233, SMALL[0] + 1, SMALL[1], BLACK)
        every = 1 if width <= SMALL[0] and height <= SMALL[1] else 2        # a large one by every other of its pixels
        lay(window.part(x + 2, 235, SMALL[0] - 3, SMALL[1] - 4), gif.shown(rows, file.screen)[::every, ::every])
    return window


def zoom_of(file):
    height, width = file.gif.numbers.shape
    return max(1, min(WELL[0] // width, WELL[1] // height))


def enlarged(pixels, zoom):
    return pixels.repeat(zoom, 0).repeat(zoom, 1)


def matted(file, zoom):
    """The drawing with its soft edge, enlarged, on the black that it was made for."""
    share = file.drawing[..., 3:] / 255
    return on_screen(enlarged(file.drawing[..., :3] * share, zoom), True)


def lay(part, pixels):
    """A picture in the middle of a part, or as much of its own middle as there is room for."""
    across, down = part.size[0] - pixels.shape[1], part.size[1] - pixels.shape[0]
    pixels = pixels[max(0, -down // 2):, max(0, -across // 2):]
    part.show(pixels, max(0, across // 2), max(0, down // 2))


def developing(site, name, rows):
    """The opened file with so many rows out, enlarged: the rows that are there are marked at the side."""
    file, shown = site.files[name], Screen(*WELL, BLACK)
    zoom = zoom_of(file)
    lay(shown, enlarged(file.gif.shown(rows, file.screen), zoom))
    height = len(file.gif.rows)
    top = max(0, (WELL[1] - height * zoom) // 2)
    for row, _ in file.gif.rows[:rows]:
        shown.rect(1, top + row * zoom, 4, max(1, zoom - 1), YELLOW)
    return shown


# The desktop and its bar.

def taskbar(titles, active, clock, lights):
    bar = Screen(*TASKBAR[2:])
    bar.rect(0, 1, WIDTH, 1, WHITE)
    bar.raised(2, 4, 54, 22)
    bar.stamp(bold("Start"), 12, 8, BLACK)
    for index, title in enumerate(titles):
        x, is_down = 62 + 172 * index, index == active
        (bar.sunken if is_down else bar.raised)(x, 4, 168, 22, FACE)
        if is_down:
            held = bar.part(x + 2, 6, 164, 18).pixels
            held[::2, ::2] = held[1::2, 1::2] = rgb(WHITE)
        bar.mark("page", x + 6, 9)
        bar.part(x, 4, 160, 22).write(title, 21, 4 + is_down)
    bar.field(1172, 4, 106, 22)
    for index, is_lit in enumerate(lights):
        bar.rect(1182 + 12 * index, 12, 9, 6, BLACK)
        bar.rect(1183 + 12 * index, 13, 7, 4, "#00ff00" if is_lit else "#003300")
    bar.write(clock, 1272 - length(clock), 8)
    return bar


def desktop(site, told):
    """All that does not change, in one picture."""
    screen = Screen(WIDTH, HEIGHT, TEAL)
    for (x, y, *_), window in ((BROWSER, browser()), (SOURCE, source(site)), (REQUESTS, requests(site, told))):
        screen.show(window.pixels, x, y)
    return screen
