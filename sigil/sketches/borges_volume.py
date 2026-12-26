"""One volume of the Library of Babel, open on a desk at a true page.

Borges' tale of 1941 is of a library that holds every book that can be written with twenty-five signs in 410 pages of forty lines of
eighty: a rail round a well, five shelves to a wall, thirty-two books to a shelf, two lamps, and beyond the door the same room
again. This is what one reader there has before him. Behind the page are the rooms of his row, one within another, until the dust that
hangs in them has taken the light; on the desk is one book, and in the book, at the page it lies open at, one word that he knows.

Everything about the book follows from how thick a leaf is. 410 pages are 205 leaves; where it lies open some are on the left and the
rest on the right, and that settles how thick either side is, at what angle its leaves come out of the back, how far each falls short
of the one under it, and how the topmost, with nothing on it, stands off by its own stiffness. The section of it is chalked on the
slate at the size of the thing itself, and is drawn to as many leaves as have been laid. The page is divided by ninths, and eighty
bodies of one width fill its line, for a space is a sign here and may not be widened.

How many books there are is a number too, and it can be written out. On the strip of an adding machine it is some hundreds of metres
long; wound up it is the reel at the right, and the loose end has the last figures of it. In the signs of the books themselves it is
one letter and a book full of spaces, which is one sign more than a book holds, so that there is none in which it stands.

The making is shown. Quire by quire the leaves are laid on their boards over the five cords they are sewn to, while the section grows
beside them, and throw up its back; then the reading stone is carried to the word, and only when it is found there is it typed on the
card. After that the book is read on: the leaf is taken by the corner at its
tail and goes over, and the next page is the next of that book.

Press the page on the right to turn it, and the one on the left to turn back. Take the stone and carry it where you like: it shows
what a piece of glass of that shape shows there. Press one of the two volumes that lie behind, and that one is laid open instead.

EDIT THESE FIRST. ``ROOM`` and ``PLACE`` (wall, shelf, volume) say which book it is, ``WORDS`` are those that the reader knows, the one
he looks for first, and the book is opened where that stands, or ``OPEN`` says at which page. ``LEAF`` and ``PAGE`` are the paper, in
metres: the book, its section and all measures follow. ``STONE`` is how wide the stone is and how tall, in centimetres. ``SLOPE`` is
the slant of the desk, ``EYE`` and ``AIM`` where the reader's eye is and what it is turned to, in centimetres from the middle of the
book, and ``PUPIL``, in metres, how wide the eye is open: the wider, the more the rooms are drawn out.
"""

from functools import cache
from math import cos, radians, sin, tan

import numpy as np
from borges_library.building import Library
from borges_library.numbering import PAGES
from borges_volume import binding, card, glass, pages, rooms, slate
from borges_volume.leaves import leaf, pile
from borges_volume.lying import LEAVES, Lying
from borges_volume.reader import REST, STEEP, Reader, eased, quires
from borges_volume.strip import Strip
from borges_volume.surface import lengths, sheet
from borges_volume.thrown import MOST, Thrown

from sigil import Gradient, Graphics, sketch, use_frame
from sigil.compositor import shader
from sigil.elements import Tree, box
from sigil.signals import computed, signal
from sigil.world import camera, environment, material, model, scene, spot_light

ROOM, PLACE, OPEN = 1941, (3, 3, 7), None
WORDS = ("babel", "laberinto", "biblioteca", "espejo", "arena", "tigre", "noche", "sombra", "piedra", "libro", "letra", "orden", "fuego", "verde", "agua", "luna",
         "mano", "casa", "puerta", "rama", "trigo", "barco", "nube", "cielo", "tarde", "nombre", "oro", "mar", "sol", "luz", "pan", "voz", "paz", "ley", "rey", "sal", "red", "fin")
LEAF, PAGE = 0.0002, (0.235, 0.315)
STONE = 9.4, 3.1
SLOPE, EYE, AIM, SEES = 15, (1.5, 51, 48), (3.5, 6, -7), 58
PUPIL = 0.012

LUMENS, FLAME = 220, "#ffd9a6"
LAMPS = [(-0.42, 1.365, 1.09), (0.42, 1.365, -1.09)]         # in the room, from the middle of its well: crosswise, on cords that a hand can reach
SHINES = (((-20, 0, 5), 48), ((-5, 0, 10), 28))               # of what each sends, the cone that meets the desk: toward where, and how many degrees to its side
STANDS = np.array([0, 0.80, 0.65])                           # where in the room the middle of the book is
WHITE = 24.0                                                 # how many lux on white paper are shown as white
TABLE = 40.0                                                 # and how many are white in the picture of the desk, which keeps what is brighter
ROOMS = 1.9                                                  # and how much more an eye makes of what is dark beyond the lamp


WIDTH, HEIGHT = 1800, 1350


class Sight:
    """The eye: where it is, the three ways it goes by, and how wide it sees, on the desk and in the room the desk stands in."""

    def __init__(self):
        self.eye, self.aim = np.array(EYE, float), np.array(AIM, float)
        self.ahead = (self.aim - self.eye) / np.linalg.norm(self.aim - self.eye)
        self.across = np.cross(self.ahead, (0, 1, 0))
        self.across /= np.linalg.norm(self.across)
        self.up = np.cross(self.across, self.ahead)
        self.opens, self.away = radians(SEES), float(-self.eye @ self.ahead) / 100
        self.opening = np.array([WIDTH / HEIGHT, 1]) * tan(self.opens / 2)
        slant = self.slant = radians(SLOPE)
        self.turned = np.array([(1, 0, 0), (0, cos(slant), sin(slant)), (0, -sin(slant), cos(slant))])
        self.place = STANDS + self.in_room(self.eye / 100)
        self.focal, self.far_off = HEIGHT / 2 / self.opening[1], float(np.linalg.norm(self.eye))

    def in_room(self, way):
        """A direction on the desk, as the room counts."""
        return np.asarray(way) @ self.turned

    def on_desk(self, place):
        """A place in the room, as the desk counts, in centimetres."""
        return (np.asarray(place) - STANDS) @ self.turned.T * 100

    def ray(self, x, y):
        """The way of the look at a place of the sheet."""
        way = self.ahead + self.across * (2 * x / WIDTH - 1) * self.opening[0] + self.up * (1 - 2 * y / HEIGHT) * self.opening[1]
        return way / np.linalg.norm(way)


def panorama():
    """What gilding and leather mirror: the dark, a wall of backs in lamplight, and the two lamps."""
    pen = Graphics(512, 256)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 256, [("#2a2822", 0), ("#3a3226", 0.3), ("#7a5227", 0.44), ("#2a1c10", 0.56), ("#0c100f", 1)]))
    pen.rect(0, 0, 512, 256)
    return pen


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=10.8, tags=("Studies/Literature",))
def borges_volume():
    of, lying, sight = Library(LEAF, PAGE, LUMENS), Lying(LEAF, PAGE, binding.BOARD), Sight()
    stone, strip = glass.Stone(*STONE), Strip()
    lamps = [sight.on_desk(lamp) for lamp in LAMPS]
    thrown = Thrown(lying, lamps, LUMENS)
    address = signal((ROOM, *PLACE))
    book_of = cache(lambda room, *place: pages.Book(room, place, PAGE, WORDS, lambda page, along: lying.slant(page, along) < STEEP))
    book = computed(lambda: book_of(*address()))

    def opens_at():
        """The page on the right that the book is first opened at."""
        if OPEN:
            return OPEN | 1
        text = book.peek()
        for word in WORDS:
            for page in range(1, PAGES + 1, 2):
                if LEAVES - page // 2 > 12 and page // 2 > 12:
                    found, _, column = text.known(page, (word,))
                    if found == word and text.lies_well(page, text.from_back(page, column + len(word) / 2)):
                        return page
        return PAGES // 2 | 1

    begun = {"page": opens_at()}
    now = signal((0, begun["page"], 0.0, 1))                 # leaves laid on a side, the page on the right, how far its leaf has gone over, and which way
    at_stone = signal((REST[0], 0.0, REST[1], 0.0, 0.0))     # where the stone is, how the page slopes there, and how high it is carried
    struck = signal(0)                                       # and how many letters are typed of what he has found
    left_of = lambda laid: (min(laid, begun["page"] // 2), min(laid, LEAVES - begun["page"] // 2))

    # The bodies of the book. What of it moves with a leaf is made anew when one has come to lie, and not on its way.
    boards, spine = binding.boards(lying), binding.back(lying, begun["page"] // 2)
    sewn = binding.thread(lying)
    looks = [material(roughness=0.95, specular=0.2, double_sided=True, color_texture=drawing) for drawing in binding.fore_edges(lying)]
    paper = lambda page: material(roughness=0.94, specular=0.22, double_sided=True, color_texture=book.peek().page(page), emissive="white", emissive_strength=MOST / (998 * np.pi))
    flat = lying.lies(1, 1)
    piles = {side: [model(sheet(np.dstack([flat, flat[..., :1]])), material=looks[index // 2]) for index in range(3)] for side in (-1, 1)}
    tops = {side: model(leaf(lying, flat[-1], side > 0), material=paper(begun["page"] - (side < 0))) for side in (-1, 1)}
    faces = [model(leaf(lying, flat[-1], recto), material=paper(begun["page"] + (not recto)), visible=False) for recto in (True, False)]
    for face in faces:
        face.material.double_sided, face.material.diffuse_transmission = False, 0.25
    coming = [model(leaf(lying, flat[-1], side > 0), material=paper(1), visible=False) for side in (-1, 1)]
    shut = binding.Shut(lying)
    others = [volume for volume in range(PLACE[2] - 1, PLACE[2] + 2) if volume != PLACE[2]]
    fore = looks[1].color_texture
    lettered = lambda volume: (book_of(ROOM, *PLACE[:2], volume).lettering(), volume)
    coats, neighbours = zip(*[shut.volume(*lettered(volume), fore) for volume in others], strict=True)
    for body, place, turned in zip(neighbours, ((-41, 0, -23.4), (-39.4, shut.tall, -24.4)), (0.03, -0.045), strict=True):
        body.position, body.rotation = place, (0, turned, 0)

    def put_away(index, volume):
        """Has another volume lie behind, in the place of the one that was taken from there."""
        coats[index].material = shut.skin(*lettered(volume))

    shown = {}

    def lay(left, right, verso, recto):
        """Puts so many leaves on either board, with a page on top of each."""
        for side, count, page, board in ((-1, left, verso, boards[0]), (1, right, recto, boards[1])):
            curves = lying.lies(count, side)
            for body, mesh in zip(piles[side], pile(lying, curves, side), strict=True):
                body.mesh, body.visible = mesh, count > 0
            tops[side].mesh, tops[side].visible = leaf(lying, curves[-1] + (0, 0.012), side > 0), count > 0
            tops[side].material.color_texture = book.peek().page(max(page, 1))
            shown[side] = curves[-1], max(page, 1)
            board.position.x = side * lying.part(count if left + right >= LEAVES - 1 else (begun["page"] // 2, LEAVES - begun["page"] // 2)[side > 0])[1] - side * 0.1
        goes_left = left if left + right >= LEAVES - 1 else begun["page"] // 2
        back = goes_left, None if left + right >= LEAVES - 1 else min(lying.part(left)[2], lying.part(right)[2])
        if shown.get("back") != back:
            for body, mesh in zip(spine, binding.back_meshes(lying, *back), strict=True):
                body.mesh = mesh
            shown["back"] = back
        sewn.visible = left + right == LEAVES and left % pages.QUIRE == pages.QUIRE // 2

    def throw(*given):
        """Has bodies be lit by the paper across from them: each with the page it wears, whether it is one on the right, and the light."""
        for body, page, recto, light in given:
            thrown.lay(body.material, book.peek().drawn(page), light, recto)

    def make(frame):
        """The leaves as they lie in this frame."""
        laid, page, share, way = now()
        left, right = left_of(laid)
        verso, recto = max(2 * left, 2), 2 * (LEAVES - right) + 1
        turns = 0 < share < 1
        if laid >= LEAVES:
            left, right, verso, recto = page // 2, LEAVES - page // 2, page - 1, page
        # A leaf that is on its way lies on neither side, and what it lay on shows its own page.
        if turns and way > 0:
            right, recto = right - 1, page + 2
        elif turns:
            left, verso = left - 1, page - 3
        lies = left, right, verso, recto, begun["page"], address()
        if shown.get("lies") != lies:
            lay(left, right, verso, recto)
            shown["lies"], shown["lit"] = lies, False
        (one, verso), (other, recto) = shown[-1], shown[1]
        if laid >= LEAVES and not turns and not shown["lit"]:
            on_left, on_right = thrown.between(one, other)
            throw((tops[-1], verso, False, on_left), (tops[1], recto, True, on_right))
            shown["lit"] = True
        for face in faces:
            face.visible = turns
        if turns:
            goes = page if way > 0 else page - 2             # the page on the front of the leaf that goes
            rows = lying.going_over(goes // 2, eased(share), back=way < 0)
            for face, front in zip(faces, (True, False), strict=True):
                face.material.color_texture = book.peek().page(goes if front else goes + 1)
                face.mesh = leaf(lying, rows[0], front, [row + (0, 0.02) for row in rows])
            on_left, on_right, on_front, on_back = thrown.between(one, other, rows[[0, len(rows) // 2, -1]])
            throw((tops[-1], verso, False, on_left), (tops[1], recto, True, on_right), (faces[0], goes, True, on_front), (faces[1], goes + 1, False, on_back))
        lower(frame.time)
        ready(page + 1, page + 2, None if turns or laid < LEAVES else frame.time)

    def ready(verso, recto, time):
        """Has the pages that come next set in type before they are wanted, one after the other: they are worn inside the slab, where
        nobody sees them, for what no body wears is not kept."""
        if time is None:
            shown["still"] = None
            return
        shown["still"] = shown.get("still") or time
        for body, page, wait in zip(coming, (verso, recto), (1.6, 2.0), strict=True):
            if time - shown["still"] > wait and shown.get(page) != id(book.peek()) and page <= PAGES:
                body.mesh, body.visible, body.position.y = leaf(lying, flat[-1], True), True, -2.0
                body.material.color_texture = book.peek().page(page)
                shown[page] = id(book.peek())

    def lower(time):
        """The next quire on its way down to either side."""
        laid = now.peek()[0]
        fall = quires(time - begun.get("at", 0.0), begun["page"])[1]
        for body, side, most in zip(coming, (-1, 1), (begun["page"] // 2, LEAVES - begun["page"] // 2), strict=True):
            if laid >= LEAVES:
                continue
            body.visible, body.position.y = 0 < fall < 1 and laid < most, 0.0
            if body.visible:
                comes = min(laid + pages.QUIRE, most)
                page = 2 * comes if side < 0 else 2 * (LEAVES - comes) + 1
                body.material.color_texture = book.peek().page(page)
                curve = lying.lies(comes, side)[-1]
                high = (1 - fall)**2
                rows = [curve * (1, 1 + 0.5 * high) + (0, 9 * high * (1 + 0.4 * end)) for end in np.linspace(-1, 1, 5)]
                body.mesh = leaf(lying, curve, side > 0, rows)
                across = lying.lies(comes, -side)[-1]        # what comes down on the other side is as high
                light = thrown.between(*((curve, across) if side < 0 else (across, curve)))
                throw((body, page, side > 0, light[side > 0]), (tops[side], shown[side][1], side > 0, thrown.under(shown[-1][0], shown[1][0], rows[2], side > 0)))

    reader = Reader(lying, stone, sight, book, now, at_stone, struck, begun, address, opens_at, others, put_away, shut.tall)
    use_frame(reader.step)                                   # first what is done, and then how the book lies for it
    use_frame(make)

    # The sheet: the desk as the lamps light it, before the rooms, looked at through the stone where it lies.
    stage = Tree(WIDTH, HEIGHT)
    stage.render(box(scene(
        slate.slab(), slate.title(-2.4, -44.5, (("LA BIBLIOTECA", 30, 22), ("DE BABEL", 30, 49), ("JORGE LUIS BORGES, 1941", 10.5, 63)), sight.eye),
        slate.chalked(slate.section(lying, left_of_now(now, begun, left_of)), slate.SECTION, follows=computed(lambda: (now()[0], now()[1]))),
        slate.chalked(slate.ninths(lying, book.peek()), (-1, 16.6, 30, 2), follows=computed(lambda: (now()[0], now()[1]))),
        slate.chalked(slate.too_long, (-47, -9, 19, 16)), slate.chalked(slate.wound_up(strip), (26, 7, 11, 5.5)),
        *boards, *spine, sewn, *piles[-1], *piles[1], *tops.values(), *faces, *coming, *neighbours,
        card.slip(computed(lambda: card.typed(book(), address(), now()[1], book().known(now()[1], WORDS), struck())), -39.9, 5.9, 0.04),
        strip.body((41, -29), (37.0, -12), slate.NEAR),
        *[spot_light(tuple(lamp), at, color=FLAME, intensity=LUMENS * 1e4, radius=of.globe * 100, shadows=True, inner_cone_angle=radians(wide - 1), outer_cone_angle=radians(wide)) for lamp, (at, wide) in zip(lamps, SHINES, strict=True)],
        camera(tuple(sight.eye), tuple(sight.aim), fov=radians(SEES)),
        environment=environment(panorama(), intensity=1.3, diffuse=0.9, specular=4), exposure=998 * np.pi / TABLE, tonemap="none", samples=4,
        position="absolute", inset=0), width=WIDTH, height=HEIGHT, position="relative"))
    behind = rooms.seen(of, sight, LAMPS, WIDTH, HEIGHT, PUPIL, ROOM)
    veils = [(*way, glare / WHITE) for way, glare in rooms.glares(of, sight, LAMPS)]
    strength = [LUMENS / np.linalg.norm(lamp)**2 * lamp[1] / np.linalg.norm(lamp) for lamp in lamps]
    share = np.array(strength) / sum(strength) * 0.94
    room = dict(turned=[(*way, 0) for way in sight.turned], stands_in=tuple(STANDS + (0, 0.05, 0)), spread=2 / sight.focal * sight.far_off / stone.ball,
                room=(of.reach - of.deep, of.high, of.door, of.rise), lamps_in=[(*lamp, 0) for lamp in LAMPS], dusk=(1.6, 1.25, 0.8))
    times = min(WIDTH / PAGE[0], HEIGHT / PAGE[1]) / 1000      # as large as the sheet is, for what a shader is given is laid over all of it
    close = cache(lambda number, page: book().close(page, times))
    blank = Graphics(8, 8)

    def looked():
        x, y, z, slope, lifted = at_stone()
        laid, page, turns, _ = now()
        lies = laid >= LEAVES and turns == 0 and x > 0.5 and abs(z) < lying.long / 2 and x < lying.lies(LEAVES - page // 2, 1)[-1][-1, 0]
        curve = lying.lies(LEAVES - page // 2, 1)[-1] if lies else None
        along = float(np.interp(x, curve[:, 0], lengths(curve))) * 10 if lies else 0.0
        return shader(glass.LOOK, stage, behind, stone.light, close(book().number, page) if lies else blank,
                      eye=tuple(sight.eye), across=tuple(sight.across), up=tuple(sight.up), ahead=tuple(sight.ahead), opening=tuple(sight.opening),
                      rooms=ROOMS * rooms.MOST * rooms.DIM / WHITE, table=TABLE / WHITE, **room, flame=(1.0, 0.78, 0.48), glows=9.0, veils=veils, globe=of.globe * 100,
                      foot=(x, y, z), lies=(cos(slope), sin(slope), 0), stands=(-sin(slope), cos(slope), 0), lifted=lifted,
                      lamps=[(*(lamp - (x, y, z)), part) for lamp, part in zip(lamps, share, strict=True)], lamps_share=float(share.sum()),
                      close=(along, (z + lying.long / 2) * 10, float(lies)), sheet=(WIDTH / times, HEIGHT / times), **stone.said)

    return box(box(background=computed(looked), position="absolute", inset=0), background="#050505")


def left_of_now(now, begun, left_of):
    """How many leaves lie at either side, for the section: as many as are laid, and then as the pages are turned."""
    def parts(said):
        laid, page = said
        return left_of(laid) if laid < LEAVES else (page // 2, LEAVES - page // 2)
    return parts
