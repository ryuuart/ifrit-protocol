"""What a browser of 1996 does with a document: reads its tags, lays its tables out, and asks for its pictures.

There is no word in the document for where a picture goes. A table is as wide as it says, its columns are as narrow as
what stands in them lets them be, a cell that spans columns pushes them apart, and what room is left is shared out by
how wide each has come to be. A row is as high as its highest cell. The rest is `align`, `valign` and `<br>`, each of
which is an empty line that holds a picture down.
"""

from dataclasses import dataclass, field
from html.parser import HTMLParser
from itertools import accumulate, count
from math import ceil

LINE, SMALL_LINE = 18, 15       # the height of a line of the document's type, and of type a size smaller
MARGIN = 8                      # from the edge of the window to the document
SPACING, PADDING = 2, 1         # between two cells, and inside one, where the table does not say
CONNECTIONS = 4                 # how many pictures are asked for at once


@dataclass
class Picture:
    name: str
    width: int
    height: int
    alt: str
    href: str
    line: int                   # of the document, from 0
    x: int = 0
    y: int = 0


@dataclass
class Cell:
    colspan: int
    rowspan: int
    align: str
    valign: str
    content: list = field(default_factory=list)     # of pictures, and of None for a line that is broken
    column: int = 0
    row: int = 0
    box: tuple = (0, 0, 0, 0)

    @property
    def lines(self):
        """The heights of the lines above its pictures, and of the line they stand on."""
        pictures = [each.height for each in self.content if each]
        return [LINE] * self.content.count(None) + ([max(pictures)] if pictures else [])

    @property
    def narrowest(self):
        return sum(each.width for each in self.content if each)


@dataclass
class Table:
    width: int
    height: int
    rows: list = field(default_factory=list)
    columns: list = field(default_factory=list)     # how wide each has come to be, and how high each row
    heights: list = field(default_factory=list)
    box: tuple = (0, 0, 0, 0)

    @property
    def cells(self):
        return [cell for row in self.rows for cell in row]


class Document(HTMLParser):
    """The tags of a page, and where all of it stands in a window so wide."""

    def __init__(self, source, width):
        super().__init__()
        self.source, self.flow, self.pictures = source.splitlines(), [], []
        self.table = self.cell = self.href = None
        self.is_small = self.in_body = False
        self.feed(source)
        self.lay_out(width)

    # The tags, as they come.

    def handle_starttag(self, tag, attributes):
        said = dict(attributes)
        if tag == "body":
            self.in_body = True
        elif tag == "table":
            self.table = Table(int(said["width"]), int(said.get("height", 0)))
            self.flow.append(self.table)
        elif tag == "tr":
            self.table.rows.append([])
        elif tag == "td":
            self.cell = Cell(int(said.get("colspan", 1)), int(said.get("rowspan", 1)), said.get("align", "left"), said.get("valign", "middle"))
            self.table.rows[-1].append(self.cell)
        elif tag == "a":
            self.href = said["href"]
        elif tag == "font":
            self.is_small = True
        elif tag == "br":
            (self.cell.content if self.cell else self.flow).append(None)
        elif tag == "img":
            name = said["src"].rpartition("/")[2].removesuffix(".gif")
            picture = Picture(name, int(said["width"]), int(said["height"]), said["alt"], self.href, self.getpos()[0] - 1)
            self.pictures.append(picture)
            (self.cell.content if self.cell else self.flow).append(picture)

    def handle_endtag(self, tag):
        if tag == "td":
            self.cell = None
        elif tag == "table":
            self.table = None
        elif tag == "a":
            self.href = None

    def handle_data(self, words):
        if self.in_body and self.table is None and words.strip():
            self.flow.append(words.strip())

    # Where it all stands.

    def lay_out(self, width):
        self.words, y, line = [], MARGIN, []
        for each in [*self.flow, None]:
            if isinstance(each, Table):
                each.box = ((width - each.width) // 2, y, *measure(each))
                place(each)
                y += each.box[3]
            elif each is not None:
                line.append(each)
            elif line:
                self.words.append((y, line))
                y, line = y + (SMALL_LINE if len(line) == 1 else LINE), []
            else:
                y += LINE


def measure(table):
    """How wide the columns of a table come to be, and how high its rows: the size of the table."""
    taken = set()
    for row, cells in enumerate(table.rows):
        for cell in cells:
            cell.row, cell.column = row, next(column for column in count() if (row, column) not in taken)
            taken |= {(row + down, cell.column + across) for down in range(cell.rowspan) for across in range(cell.colspan)}
    columns, rows = 1 + max(column for _, column in taken), len(table.rows)

    def settle(sizes, wanted):
        """Each size as large as what stands in it alone; then those that a cell spans, all by one factor."""
        for first, over, size in sorted(wanted, key=lambda each: each[1]):
            has = sum(sizes[first:first + over]) + (over - 1) * (SPACING + 2 * PADDING)
            if over == 1:
                sizes[first] = max(sizes[first], size)
            elif size > has:
                sizes[first:first + over] = share(sizes[first:first + over], sum(sizes[first:first + over]) + size - has)
        return sizes

    narrow = settle([0] * columns, [(cell.column, cell.colspan, cell.narrowest) for cell in table.cells])
    room = table.width - SPACING * (columns + 1) - 2 * PADDING * columns
    edges = [round(edge) for edge in accumulate(share(narrow, room), initial=0)]
    table.columns = [end - start for start, end in zip(edges, edges[1:])]
    low = settle([0] * rows, [(cell.row, 1, sum(cell.lines)) for cell in table.cells if cell.rowspan == 1])
    for cell in table.cells:            # what spans rows makes room in the last of them
        if cell.rowspan > 1:
            spanned = range(cell.row, cell.row + cell.rowspan)
            short = sum(cell.lines) - sum(low[row] for row in spanned) - (cell.rowspan - 1) * (SPACING + 2 * PADDING)
            low[spanned[-1]] += max(0, short)
    table.heights = low
    return table.width, max(table.height, sum(low) + SPACING * (rows + 1) + 2 * PADDING * rows)


def share(sizes, room):
    """Sizes made to fill a room, each by the same factor, or alike where all are nothing."""
    whole = sum(sizes)
    return [size * room / whole for size in sizes] if whole else [room / len(sizes)] * len(sizes)


def place(table):
    """The box of every cell on the page, and in it every picture."""
    left, top, *_ = table.box
    step = SPACING + 2 * PADDING
    xs = [left + SPACING + PADDING + index * step + sum(table.columns[:index]) for index in range(len(table.columns))]
    ys = [top + SPACING + PADDING + index * step + sum(table.heights[:index]) for index in range(len(table.heights))]
    for cell in table.cells:
        last, foot = cell.column + cell.colspan - 1, cell.row + cell.rowspan - 1
        cell.box = x, y, width, height = (xs[cell.column], ys[cell.row], xs[last] + table.columns[last] - xs[cell.column],
                                          ys[foot] + table.heights[foot] - ys[cell.row])
        spare = {"left": 0, "top": 0, "center": 0.5, "middle": 0.5, "right": 1, "bottom": 1}
        x += int(spare[cell.align] * (width - cell.narrowest))
        y += ceil(spare[cell.valign] * (height - sum(cell.lines)))
        *above, tall = cell.lines or [0]
        for picture in filter(None, cell.content):
            picture.x, picture.y = x, y + sum(above) + ceil((tall - picture.height) / 2)
            x += picture.width


def transfers(sizes, speed, begin):
    """When each file is under way, given their sizes in the order the page asks: the document alone, then so many at
    once, with the line shared evenly between them. For each, the moments at which its pace changes and the bytes in
    by then."""
    left, marks, now = list(sizes), [[] for _ in sizes], begin
    while any(left):
        waiting = [index for index, size in enumerate(left) if size]
        under_way = waiting[:1] if left[0] else waiting[:CONNECTIONS]
        pace = speed / len(under_way)
        step = min(left[index] for index in under_way) / pace
        for index in under_way:
            marks[index] = marks[index] or [(now, 0)]
            left[index] = max(0, left[index] - pace * step) if left[index] > pace * step + 1e-6 else 0
            marks[index].append((now + step, sizes[index] - left[index]))
        now += step
    return marks
