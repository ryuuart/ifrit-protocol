"""A wall that a roomful of strangers flies at once, each from their own phone: every hand has a kite of its own and a share of the wind.

A phone that scans the code is handed a page, and the page a kite: a form, a dye
and a crest that nobody else in the room has, on a string that comes down to
that phone. A finger on the page flies it. How far the phones lean, taken
together, is the wind, and a gust is one handful of paper let go up a string.

What makes that hard is everything that begins with the second person, and it
is what the sheet shows, each time by the functions the wall itself uses:
messages come late, twice, out of order or never, one hand sends a hundred a
second and the rest a few, and nobody says goodbye.

For the first twelve seconds an audience that is not there plays by the sketch's
clock, saying what twenty-five pages and one rude program would, so a still within
them opens no port. Then the address opens. The middle phone of the sheet can be
pressed and dragged on from the start. ``python sketches/phone_sky/audience.py``
is the same audience as so many real connections.

EDIT THESE FIRST
  ROOM: how the wall takes what it hears, a word each. ``voice`` is each_hand, every_message, middle_hand or square_root, ``taken`` is glided,
    newest, as_it_comes or behind, and ``marks`` is form_and_dye or dyes_alone. Any function of your own is one too.
  BIND: "127.0.0.1" is this machine alone. "" is every phone in the room, and the code on the wall then says where.
  PORT, PATH, PAGES: where the page is, and the folder it is handed out of. A page saved there is what the next reload has.
  RECORDED: seconds that the audience plays. 0 opens the address at once.
  DRAWN: what the last wall of the sheet makes of a telling: kites, mist, rain or lamps.
  phone_sky/room.py has GLIDE, which is most of how late a kite is, AWAY and GONE, what a gust is and how many a hand has, the evenings and the bands of mist. phone_sky/kites.py has FORMS and
    DYES: one more is a row or a column more, and that many hands more who have a kite to themselves.
"""

import json
from collections import deque
from collections.abc import Callable
from functools import cache
from pathlib import Path as File
from time import monotonic

from sigil import Frame, Graphics, kit, on_cleanup, sketch, use_frame, use_time
from sigil.elements import Element, box, canvas, rule, text
from sigil.signals import computed, signal

from phone_sky import audience, handsets, room
from phone_sky.door import Door
from phone_sky.figures import Lanes, attendance, blown, counted, latency, places, seconds, specimen, stroke_over
from phone_sky.kites import BOTH, DYES, FORMS, dyes_alone, form_and_dye, with_no_green
from phone_sky.room import AWAY, GLIDE, GONE, Hand, Room, as_it_comes, behind, each_hand, every_message, glided, middle_hand, newest, square_root, written
from phone_sky.trials import CROWDS, WIRES, follow, gusts, lateness, once, one_changes, shares, until_answered, ways, with_a_number
from phone_sky.wall import blew, farthest, followed, kites, lamps, mist, rain, slip, told, wall

HERE = File(__file__).with_suffix("")
ROOM = {"voice": each_hand, "taken": glided, "marks": form_and_dye}
PORT, PATH, BIND = 8848, "/sky", "127.0.0.1"
PAGES = HERE / "pages"
RECORDED = audience.SECONDS
DRAWN = lamps
TELL_EVERY = 1 / 20

WIDE, SPAN = 1360, 11                           # the sheet inside its margins, and how many seconds its lines of time go back
SMALL = 325 * room.HEIGHT / room.WIDTH          # how high a wall a quarter of the sheet wide is
QUICKER = "120ms"                               # a spring that keeps a kite near enough to its finger to be felt
MINE = "this-sheet"                             # the token of the hand that presses the phone of the sheet

SHEET = [
    kit.STYLESHEET,
    rule(".title", font_size=72),
    rule(".code", font_size=10), rule(".caption", font_size=11), rule(".table", font_size=11.5),
    rule(".crossing", display="grid", gap=(12, 20), align_items="start"),
    rule(".lanes", display="grid", column_gap=20, row_gap=8, align_items="start", font_size=11.5, line_height=1.35),
    rule(".alert", color=kit.PALETTE.warm),
    rule(".tally", font_size=17, font_weight=700, letter_spacing="-0.01em", font_variant_numeric="tabular-nums"),
    rule(".address", font_size=17, font_weight=700, letter_spacing=-0.3),
    rule(".best", color=kit.PALETTE.warm, font_weight=700),
]


def play(sky: Room, came: deque, until: float) -> None:
    """Everything that has come by a time, heard in the order it did."""
    while came and came[0].at <= until:
        said = came.popleft()
        sky.hear(said.token, said.raw, said.at, said.address)


def emptied(after: float) -> Room:
    """A small evening of six hands that all stop at once, some seconds later. After 28 s a seventh comes."""
    ends, step = 4.0, 1 / 30
    came = deque(each for each in audience.evening([phone for place, phone in enumerate(audience.hands(ends)[:7], 1) if place != audience.BACK]) if each.at < ends)
    late = audience.Phone(40, audience.Wire(0.04, 0.02), "")
    late.stays(ends + 28.4, ends + 40)
    late.flies(ends + 28.7, ends + 40)
    came.extend(audience.evening([late]))
    sky = Room(**ROOM)
    for frame in range(round((ends + after) / step)):
        play(sky, came, frame * step)
        sky.step(frame * step, step)
    return sky


def filled(count: int) -> Room:
    """A room with so many hands in it, all flying."""
    sky = Room(**ROOM)
    for place in range(count):
        sky.hear(f"{place}", json.dumps({"kind": "Pull", "n": 1, "at": 0, "x": 0.3, "y": -0.2, "down": True}).encode(), 0)
    for frame in range(60):
        sky.step(frame / 60, 1 / 60)
    return sky


@cache
def tried() -> dict:
    """Every wire taken every way, for a state and for an event."""
    return {name: ([follow(wire(), taken) for taken in (as_it_comes, newest, glided, behind)],
                   [gusts(wire(), way) for way in (once, until_answered, with_a_number)]) for name, wire in WIRES.items()}


def room_wire(seed: int) -> audience.Wire:
    """The wire that most of the audience is on, by one chance or another."""
    return audience.Wire(0.045, 0.03, lost=0.02, seed=seed)


@cache
def told_in_all(count: int) -> tuple[int, int, int]:
    """Bytes of one telling to so many hands: the sky, what one hand is told besides, and how its kite is made."""
    sky = filled(count)
    token = f"{count - 1}"
    return len(written(sky.sky())), len(written(sky.own(token))), sum(len(written(sky.kite(each))) for each in sky.hands) // count


def spoken(call: Callable) -> str:
    """The first sentence of what a function says it is."""
    return (call.__doc__ or "").split(". ")[0].rstrip(".") + "."


def minus(value: float) -> str:
    return f"{value:.0f}".replace("-", "\N{MINUS SIGN}")


def heads(*calls: Callable) -> list:
    return [box(text(call.__name__, classes="label", font_family=kit.MONO, font_size=11.5), text(spoken(call), classes="caption"), gap=3) for call in calls]


@sketch(size=(1440, 6950), capture_at=11, pixel_ratio=2)
def phone_sky() -> Element:
    time = use_time()
    main = Room(**ROOM)
    others = {"voice": Room(**{**ROOM, "voice": every_message}), "taken": Room(**{**ROOM, "taken": as_it_comes}),
              "marks": Room(**{**ROOM, "marks": dyes_alone})}
    rooms = [main, *others.values()]
    phones = audience.hands()
    came = deque(audience.evening(phones))
    seventh = phones[audience.SEVENTH - 1]
    said_by_seventh = [(each.sent, each.at, json.loads(each.raw)) for each in seventh.said]
    said_by_seventh.sort(key=lambda each: each[0])
    trace: list[tuple[float, float, float]] = []            # when, where hand 7 is taken to be, and how far it leans
    winds: list[tuple[float, float, float]] = []            # when, the wind, and what it would be in another voice

    door, shut = Door(PORT, PATH, PAGES, BIND), []
    on_cleanup(lambda: [close() for close in shut])
    address = door.url()
    tally = signal(dict.fromkeys(("here", "silent", "gone", "ever", "wind", "shouted", "heard", "unread", "second", "open", "error", "listening", "refused", "step", "leap"), 0))
    sheet = {"count": 0, "last": -100.0, "down": False}     # what the hand of this sheet has said, when it last did, and whether it is pressed

    ever = computed(lambda: tally()["ever"])

    def now(name: str, form: str = "{}"):
        return computed(lambda: form.format(tally()[name]))

    def hear(token: str, raw: bytes, arrived: float, where: str) -> dict | None:
        """Said to all four rooms, and answered by the one that is on the wall."""
        return [each.hear(token, raw, arrived, where) for each in rooms][0]

    def say(what: dict) -> None:
        """What the phone of this sheet says, as the page would."""
        sheet["count"] += 1
        sheet["last"] = time()
        sheet["down"] = what.get("down", sheet["down"])
        hear(MINE, json.dumps({"n": sheet["count"], "at": round(1000 * time()), **what}).encode(), time(), "this sheet")

    def number(place: int) -> Hand | None:
        return main.hands.get(phones[place - 1].token)

    def pressed_by() -> Hand | None:
        mine = main.hands.get(MINE)
        return mine if mine and mine.state == "here" else number(26)

    index = PAGES / "index.html"
    three = [handsets.Handset(index, main, whose, time, secure) for whose, secure in (
        (lambda: number(audience.SEVENTH), False), (pressed_by, True), (lambda: number(audience.BACK), False))]

    @use_frame
    def go(frame: Frame) -> None:
        at = min(frame.time, RECORDED)
        while came and came[0].at <= at:
            each = came.popleft()
            hear(each.token, each.raw, each.at, each.address)
        if frame.time >= RECORDED and not shut:
            shut.append(door.open())
        for each in door.heard():
            each.answer(hear(each.token, each.raw, frame.time - max(0, monotonic() - each.at), each.address))
        if frame.time - sheet["last"] < 10 and round(frame.time * 60) % 30 == 0:    # it stays while somebody is at it
            last = sheet["last"]
            say({"kind": "Here", "down": sheet["down"]})
            sheet["last"] = last
        for each in rooms:
            each.step(frame.time, frame.delta)
        winds.append((frame.time, main.wind, others["voice"].wind))
        del winds[:-60 * SPAN]
        if hand := number(audience.SEVENTH):
            trace.append((frame.time, hand.place[0], hand.lean))
            del trace[:-60 * SPAN]
        for each in three:
            each.write()
        hands = main.hands.values()
        tally.set({
            "here": main.count("here"), "silent": main.count("silent"), "gone": main.count("gone"), "ever": len(hands), "wind": round(main.wind),
            "shouted": round(others["voice"].wind),
            "heard": sum(len(each.ticks) for each in hands), "unread": len(main.unread), "second": sum(len(each.recent) for each in hands),
            "open": door.address or "Not open yet", "error": door.error or "none", "listening": sum(door.listening.values()),
            "refused": sum(len(each.refused) for each in hands),
            "step": round(farthest(number(audience.FAR))), "leap": round(farthest(others["taken"].hands.get(phones[audience.FAR - 1].token))),
        })

    @use_frame(time_step=TELL_EVERY)
    def tell(frame: Frame) -> None:
        door.tell(written(main.sky()))
        for token in list(door.listening):
            if token in main.hands:
                if token not in door.known:             # how a kite is made never changes, so it is not said twenty times a second
                    door.know(written(main.kite(token)), to=token)
                door.tell(written(main.own(token)), to=token)

    # The pieces of the sheet.

    slowly = computed(lambda: int(12 * time()))             # the small pictures are made again twelve times a second

    def live(draw: Callable[[Graphics], None], follows: Callable = time, **declared) -> Element:
        """A drawing of what stands in the room now, made again whenever what it follows is another: in every frame, unless it is told."""
        def drawn(pen: Graphics) -> None:
            follows()
            draw(pen)
        return canvas(drawn, **declared)

    def small(label: str, said: str, caption: str, draw: Callable[[Graphics], None], follows: Callable = slowly) -> Element:
        return kit.figure(live(draw, follows, width="100%", height=SMALL), label=label, code=said, caption=caption)

    def crossing(first: float | str, columns: int, *cells, **declared) -> Element:
        # The kit sets figures in one row and has no word for a crossing, rows against columns.
        return box(*cells, classes="crossing", grid_template_columns=f"{first}px repeat({columns}, minmax(0px, 1fr))", **declared)

    def kites_crossed() -> Element:
        whose = places(ROOM["marks"])

        def cell(form: str, dye: str) -> Element:
            count = whose.get((form, dye))
            if count is None:
                return text("")
            return box(live(lambda pen: specimen(count, 88, ROOM["marks"], count <= ever(), lean=0.12)(pen), ever, width="100%", height=104),
                       text(count, position="absolute", left=0, top=2, font_size=11, font_weight=700,
                            color=computed(lambda: kit.PALETTE.foreground if count <= ever() else kit.PALETTE.ash)), position="relative")

        return crossing(70, len(DYES), text(""), *(text(dye, classes="label") for dye in DYES),
                        *(part for form in FORMS for part in (text(form, classes="label", margin_top=44), *(cell(form, dye) for dye in DYES))), row_gap=0)

    def with_no_reds(pen: Graphics) -> None:
        """The first kites in the order they are given, as an eye sees them that has no green cones."""
        columns, rows = 9, 4
        across, down = pen.width / columns, pen.height / rows
        for place in range(columns * rows):
            with pen.state():
                pen.translate(across * (place % columns), down * (place // columns))
                specimen(place + 1, 25, ROOM["marks"], seen=with_no_green)(_Cell(pen, across, down - 12))
            pen.no_stroke()
            pen.fill(kit.PALETTE.ash)
            pen.text_style(kit.SANS, 9.5)
            pen.text_align("center")
            pen.text(str(place + 1), across * (place % columns + 0.5), down * (place // columns + 1) - 4)

    def twice(pen: Graphics) -> None:
        """Madder and verdigris, by both eyes."""
        for place, (count, eye) in enumerate(((13, None), (19, None), (13, with_no_green), (19, with_no_green))):
            with pen.state():
                pen.translate(pen.width / 4 * place, 0)
                specimen(count, 50, ROOM["marks"], seen=eye)(_Cell(pen, pen.width / 4, 58))
        pen.no_stroke()
        pen.fill(kit.PALETTE.ash)
        pen.text_style(kit.SANS, 11)
        pen.text_align("center")
        pen.text("13 and 19", pen.width / 4, 74)
        pen.text("with no green cones", 3 * pen.width / 4, 74)

    def lap(pen: Graphics) -> None:
        for place, count in enumerate((1, 1 + BOTH, 1 + 2 * BOTH, 1 + 3 * BOTH)):
            with pen.state():
                pen.translate(pen.width / 4 * place, 0)
                specimen(count, 50, ROOM["marks"])(_Cell(pen, pen.width / 4, 58))
            pen.no_stroke()
            pen.fill(kit.PALETTE.ash)
            pen.text_style(kit.SANS, 11)
            pen.text_align("center")
            pen.text(str(count), pen.width / 4 * (place + 0.5), 74)

    def wires_crossed() -> Element:
        rows = []
        for name, (ways, _) in tried().items():
            costs = [1000 * each.late + 1000 * each.jump for each in ways]
            best = max(place for place, cost in enumerate(costs) if cost == min(costs))
            wire = WIRES[name]()
            lost = sum(came is None for _, came in ways[0].sent)
            rows += [box(text(name, classes="label"), text(f"{1000 * wire.late:.0f} ± {1000 * wire.spread:.0f} ms"
                                                           + (", then all at once" if wire.stall[1] else ", then a finger elsewhere" if wire.asleep[1] else ""),
                                                           classes="caption"),
                         text(f"{lost} of {len(ways[0].sent)} lost, in one gap" if lost else "nothing said, so none lost" if wire.asleep[1] else "none lost", classes="caption"), gap=3)]
            rows += [box(canvas(stroke_over(each), width="100%", height=100),
                         text(f"{1000 * each.late:.0f} ms late   {each.jump:.0%} jump" + (f"   {each.back}\N{MULTIPLICATION SIGN} backward" if each.back else ""),
                              classes=["caption", "best"] if place == best else "caption", white_space="pre"), gap=4) for place, each in enumerate(ways)]
        return box(crossing(140, 4, text(""), *heads(as_it_comes, newest, glided, behind), *rows, row_gap=16),
                   text("Red is the best of its row: the least of both together, where a jump of 1% weighs as much as 10 ms.", classes="caption"), gap=16)

    def events_crossed() -> Element:
        rows = []
        for name, (_, ways) in tried().items():
            if WIRES[name]().asleep[1]:                                     # a page that is put away has nobody to press it
                continue
            rows += [text(name, classes="label"), *(box(
                canvas(blown(counts), width=276, height=12),
                text(", ".join(said for said in (f"{sum(not each for each in counts)} never blew" if 0 in counts else "",
                                                 f"{sum(each > 1 for each in counts)} blew twice" if max(counts) > 1 else "") if said) or "each blew once",
                     classes=["caption", "alert"] if 0 in counts or max(counts) > 1 else "caption"), gap=3) for counts in ways)]
        return crossing(140, 3, text(""), *heads(once, until_answered, with_a_number), *rows, row_gap=10)

    def crowds_crossed() -> Element:
        voices = {every_message: lambda hand: hand.messages, each_hand: lambda hand: 1, middle_hand: lambda hand: 1,
                  square_root: lambda hand: hand.messages ** 0.5}
        rows = []
        for name, crowd in CROWDS.items():
            rows.append(box(text(name, classes="label"), text(f"One hand says {crowd[0].messages} a second, {len(crowd) - 1} say {crowd[1].messages}.",
                                                              classes="caption"), gap=3))
            for voice, weigh in voices.items():
                comes_to, after = voice(crowd), one_changes(crowd, voice)
                turned = abs(after - comes_to) > 0.1
                rows.append(box(canvas(counted(crowd, weigh, comes_to, after), width="100%", height=78), text(
                    f"Wind {minus(room.BASE_WIND + room.LEANING * comes_to)}. The loud hand has {shares(crowd, voice):.0%} of it."
                    + (f" One quiet hand turns, and it is {minus(room.BASE_WIND + room.LEANING * after)}." if turned else ""),
                    classes=["caption", "alert"] if turned or shares(crowd, voice) > 0.5 else "caption"), gap=5))
        return crossing(140, 4, text(""), *heads(*voices), *rows, row_gap=16)

    lanes = Lanes(main, lambda: number(audience.SEVENTH), said_by_seventh, trace, SPAN)

    def lane(name: str, sort: str, draw: Callable, high: float, lost: str, taken: str, asks, **declared) -> list:
        return [box(text(name, classes="label"), text(sort, classes="caption"), gap=2), live(draw, width="100%", height=high),
                text(lost), text(taken), asks if isinstance(asks, Element) else text(asks, **declared)]

    path = ways(room_wire)
    late = [(taken.__name__ + (f", GLIDE {glide}" if taken is glided else ""), f"{lateness(room_wire, taken, glide):.0f} ms", said) for taken, glide, said in (
        (newest, GLIDE, "and every unevenness of the air is seen"), (glided, QUICKER, "and it is a little uneven"),
        (glided, GLIDE, "and it never jumps"), (behind, GLIDE, "and it is even, while no message is later than that"))]
    sizes = [(count, *told_in_all(count)) for count in (1, 6, 24, 100)]
    each_time, once_only = ((24 * (sizes[2][1] + sizes[2][2] + more)) / TELL_EVERY / 1000 for more in (sizes[2][3], 0))

    def in_all(count: int, sky: int, own: int, _: int) -> tuple:
        return f"{count} hand{'s' * (count > 1)}", f"{sky:,}", f"{own:,}", f"{count * (sky + own) / TELL_EVERY / 1000:,.0f} kB"

    abandoned = [(after, emptied(after)) for after in (0, 3, 8, 28.95)]
    shortest = (PAGES / "storm.html").read_text(encoding="utf-8")

    def last_said(kind: str) -> str:
        """What hand 7 said last of one kind, without the kind itself."""
        said = [what for sent, _, what in said_by_seventh if sent <= time() and what["kind"] == kind]
        return json.dumps({key: value for key, value in said[-1].items() if key != "kind"}) if said else "nothing yet"

    def shortened(said: str, most: int) -> str:
        return said if len(said) <= most else said[:most - 1] + "\N{HORIZONTAL ELLIPSIS}"

    return kit.stage(
        kit.section(
            "The wall", live(lambda pen: wall(pen, main, address), width="100%", height=WIDE * room.HEIGHT / room.WIDTH),
            text(computed(lambda: "{here} here  ·  {silent} silent  ·  {gone} gone  ·  wind {wind}".format(**tally())), classes="tally"),
            index=1, note="A string comes down to every phone. A small ring climbs the string of whoever has just come, a red one shows number 7 which is its "
                          "own, a silent hand's string is slack, one that is gone is let go, and a gust is paper sent up a string."),
        kit.section(
            "Three phones at the same moment", handsets.table(three, main, time, say, height=640),
            kit.comparison(
                kit.figure(label="Flying", caption="The dot under a finger moves at once, before the wall has heard of it. Three marks are its gusts: this hand has spent them, and the "
                                                    "wall's answer to one more is at the foot."),
                kit.figure(label="Just come", caption="It has no name and gives none. The page keeps a token, and the wall gives that a kite. "
                                                      "This one is at the machine's own address, so it may ask to be tilted. Press it and drag: it is then a hand more."),
                kit.figure(label="Come back", caption="Taken outside for so long that it was given up for gone. The token was in the page, so the same kite was waiting. Over http across "
                                                       "a room there is no tilt, and only the slider."),
            ), index=2, note="One page, worn by three hands. All three are told the one sky, and each its own kite."),
        kit.columns(
            kit.section("Any form in any dye", kites_crossed(), index=3,
                        note="The number is whose it is. Kites are given along the diagonals, so two who come together differ in both. An outline is free."),
            kit.section("Hands on the wall now", kit.numeral(now("here")),
                        text("Form is read first, dye second and a number last. One man in twelve confuses reds with greens, and one in a hundred has no green "
                             "cones at all. He has verdigris for a grey, and madder for an olive nearly gamboge:", classes="caption"),
                        canvas(twice, width="100%", height=80),
                        text("All 36 as he sees them, in the order they are given. No two who come one after another share a form:", classes="caption"),
                        canvas(with_no_reds, width="100%", height=196),
                        text(f"Hand {BOTH + 1} is given the first form and dye again under another crest, so {BOTH * 4} are told apart:", classes="caption"),
                        canvas(lap, width="100%", height=80), index=4),
            spans=(9, 3)),
        kit.section(
            "What a finger says",
            box(text(""), text("Hand 7. Grey is the finger, ink what the wall made of it. A tick is a message that came, where it was said.", classes="caption"),
                text("If one is lost", classes="caption"), text("How the wall takes it", classes="caption"), text("What the browser asks", classes="caption"),
                *lane("Tap", "an event", lanes.tap, 92, f"It is said again until it is answered, {audience.TRIES} times at most.", "Once for each number, while the hand has any of its "
                      f"{room.ALLOWED} saved. It is given one more a second.", "Nothing."),
                *lane("Drag", "a state, while it is down", lanes.drag, 92, "The next one makes up for it. That the finger is up is said again with every sign "
                      "of life.", "The newest number, and then a spring toward it.", "touch-action: none, or the page scrolls instead."),
                *lane("Lean", "a state with no end", lanes.lean, 78, "The next one makes up for it.", "The newest number. All hands together are the wind.",
                      "https, or this machine itself. On an iPhone a press first. From http across a room: the slider.", classes="alert"),
                *lane("Evening", "the state of the room", lanes.evening, 48, "There may be no next one, so it is said again as an event is.",
                      "The last one stands, whoever said it. Hand 7 said the one marked red.", "Nothing."),
                text(""), canvas(lambda pen: _ruler(pen, time, main), width="100%", height=22),
                classes="lanes", grid_template_columns="100px minmax(0px, 1fr) 150px 170px 160px"),
            index=5, note="Four shapes, and each is lost and taken in its own way."),
        kit.section("Any wire, any way to take it", wires_crossed(), index=6,
                    note="Always the same three seconds of a finger, in grey. Ink is the kite. A stroke at the foot goes from when a message was said to when it "
                         "came, and is red where it never did."),
        kit.section("The same wires, for an event", events_crossed(), index=7,
                    note="Twenty gusts. A state may be lost and may not go back, an event may not be lost and may not be done twice."),
        kit.section("One loud hand and many quiet ones", crowds_crossed(), index=8,
                    note="A bar is a hand, where it leans and as high as it counts. The heavy one is the loud one. Red is what they come to, and hollow what it "
                         "would be if one quiet hand changed its mind."),
        kit.section("Here, silent, gone", live(attendance(main, SPAN, audience.ONE_ROUTER), width="100%", height=590), index=9,
                    note=f"Nobody says goodbye. A line is a hand taken to be here, hatching one that has been silent for {AWAY} s, and nothing one given up after "
                         f"{GONE}. A cross could not be read. Number {audience.LOUD} is not on our page: a page says no more than 30 states a second."),
        kit.section("Nobody there", kit.comparison(
            *(small(label, f"{after:.0f} s after the last hand", caption, lambda pen, sky=sky: wall(pen, sky, address, numbers=False), lambda: None)
              for (after, sky), label, caption in zip(abandoned, ("The last word", "Silent", "Given up", "Somebody comes"), (
                  "Six hands stop at once. Nothing shows yet.", "The strings are slack, and the kites come down with them.",
                  "Let go, they fade. A pale kite that is nobody's holds the code up, and flies it as the last visitor flew.",
                  "Half a second after the first word: the code goes back to its corner, and a new kite is on its way up.")))),
            index=10, note="A wall that waits in silence looks broken. Played out beforehand, with the same rules."),
        kit.columns(
            kit.section("From a finger to the wall", canvas(latency(path), width="100%", height=168),
                        kit.table(late, left=[2]),
                        text(f"This wall glides by {GLIDE}, past what a hand feels as its own doing, because a crowd is looked at more than it is felt. "
                             f"GLIDE = \"{QUICKER}\" in phone_sky/room.py brings it under.", classes="caption"),
                        index=11, note="Counted by drags over the audience's own wire. Glass and projector add their own."),
            kit.section(
                "What is told", kit.table([
                    in_all(*sizes[0]), in_all(*sizes[1]),
                    ("24 hands, each told every time how its kite is made", f"{sizes[2][1]:,}", f"{sizes[2][2] + sizes[2][3]:,}", f"{each_time:,.0f} kB"),
                    ("24 hands, told that once, as they come", f"{sizes[2][1]:,}", f"{sizes[2][2]:,}", f"{once_only:,.0f} kB"), in_all(*sizes[3])],
                    heads=("", "the sky, bytes", "and one's own", "to all, a second"), marked=3),
                kit.table([
                    ("Heard in the last second", computed(lambda: f"{tally()['second']:,} messages")),
                    (computed(lambda: "Told in a second" if shut else "Would be told in a second, were the door open and every page listening"),
                     computed(lambda: f"{2 * (tally()['listening'] if shut else tally()['here']) / TELL_EVERY:,.0f} messages"))]),
                box(text("To everybody", classes="label"), live_text(time, lambda: shortened(written(main.sky()), 330)), gap=3),
                box(text("To number 7 and to nobody else", classes="label"),
                    live_text(time, lambda: written(main.own(seventh.token)) if number(audience.SEVENTH) else ""), gap=3),
                box(text("To number 7, once", classes="label"),
                    live_text(time, lambda: shortened(written(main.kite(seventh.token)), 200) if number(audience.SEVENTH) else ""), gap=3),
                index=12, note="Twenty times a second. A page draws its kite from what it was told once."),
            spans=(5, 7)),
        kit.section(
            "One word changed",
            kit.comparison(
                small("As it is", f"Room(voice={ROOM['voice'].__name__})", computed(lambda: f"The wall above. The wind is {tally()['wind']}."),
                      lambda pen: wall(pen, main, numbers=False)),
                small("Another voice", "Room(voice=every_message)", computed(lambda: f"The wind is {tally()['shouted']}. Number {audience.LOUD} "
                      f"leans left and says so {len(loud.leans) if (loud := number(audience.LOUD)) else 0} times a second. Cream is the wind of the wall above, red the wind here."),
                      lambda pen: blew(pen, main.sky(), winds, SPAN)),
                small("Taken another way", "Room(taken=as_it_comes)", computed(lambda: f"Number {audience.FAR}, far from the access point, across the wall in the last two "
                      f"seconds, a dot for each frame. Its longest step on the wall above is {tally()['step']}, in cream, and here {tally()['leap']}, in red."),
                      lambda pen: followed(pen, main, others["taken"], phones[audience.FAR - 1].token)),
                small("Other marks", "Room(marks=dyes_alone)", f"{len(DYES)} dyes for {len(phones)} hands. To find your own there is only the string.",
                      lambda pen: wall(pen, others["marks"], numbers=False))),
            kit.comparison(small(label, f"told(pen, sky, {drawn.__name__})", spoken(drawn), lambda pen, drawn=drawn: told(pen, main.sky(), drawn))
                           for label, drawn in (("One telling", kites), ("Of it only the wind", mist), ("As weather", rain), ("As light", DRAWN))),
            index=13, note="The same bytes at the same second. Below, one message drawn four ways: whoever hears it may draw it, a second wall or a phone."),
        kit.columns(
            kit.section("The address", canvas(lambda pen: slip(pen, address, 0, 0, pen.width), width=222, height=222),
                        text(address, classes="address"),
                        text("It is this machine alone. BIND = \"\" opens it to the room, and the code then says where." if BIND == "127.0.0.1" else
                             "Whoever can reach this address can speak to the wall.", classes="caption"),
                        kit.output({"open": now("open"), "trouble": now("error"), "pages listening": now("listening"), "heard": now("heard", "{:,}"),
                                    "could not be read": now("unread"), "gusts refused": now("refused")}),
                        index=14),
            kit.section("The shortest page", kit.listing(shortest.strip(), font_size=11, line_height=1.45, white_space="pre-wrap", marked=("fetch",)),
                        text(f"{PATH}/storm.html, whole. A file saved in the folder is there to be opened. It has one token for everybody, so all who press it are one "
                             "hand, and share its gusts.", classes="caption"),
                        kit.table([("A page is told by", text('new EventSource("?hand=" + token)', classes="code")),
                                   ("and says by", text('fetch("?hand=" + token, {method: "POST", body})', classes="code"))]),
                        text(f"What a page can say. These are the last of each from number {audience.SEVENTH}:", classes="caption"),
                        kit.table([(kind, live_text(time, lambda kind=kind: last_said(kind))) for kind in main.does], left=[1]),
                        index=15),
            kit.section("Each swap is a function", kit.listing("\n\n".join(kit.source(each) for each in (each_hand, middle_hand, newest, glided, Room._is_newer, Room._once)), font_size=10.5,
                                                               line_height=1.4, white_space="pre-wrap", marked=("each_hand", "middle_hand", "newest", "glided", "_is_newer", "_once")),
                        index=16, code="Room(voice=, taken=, marks=)"),
            spans=(3, 4, 5)),
        title="Your phone is the control",
        subtitle=f"{len(phones)} hands on one wall. Each has a kite of its own and a share of the wind.",
        footer="The audience is played: no real phone was in the room. How late a room's air is, what a phone loses as it changes access point and what "
               f"a browser answers to a wish to be tilted are supposed here, and want trying there. The address opens after {RECORDED} seconds.",
        stylesheet=SHEET,
    )


class _Cell:
    """A pen that takes a part of its canvas for the whole."""

    def __init__(self, pen: Graphics, width: float, height: float) -> None:
        self._pen, self.width, self.height = pen, width, height

    def __getattr__(self, name: str):
        return getattr(self._pen, name)


def _ruler(pen: Graphics, time: Callable[[], float], main: Room) -> None:
    seconds(pen, 0, pen.width, 2, max(0, time() - SPAN), SPAN)


def live_text(time: Callable[[], float], says: Callable[[], str]) -> Element:
    """Words that are brought up twice a second."""
    return text(computed(lambda: (int(2 * time()), says())[1]), classes="code", overflow_wrap="anywhere", color=kit.PALETTE.foreground)
