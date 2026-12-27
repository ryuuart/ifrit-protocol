"""The figures of the sheet, in ink on paper: each a drawing of what was counted, made of a pen and the numbers.

Red is what is lost, what is done twice and what a rule comes to. A dye is
seen on a kite alone.
"""

from collections.abc import Callable, Sequence

from sigil import Graphics, Path, kit
from sigil.color import with_alpha

from phone_sky.kites import BOTH, DYES, FORMS, kite, given
from phone_sky.room import AWAY, EVENINGS, GONE, GUST_FALL, GUST_STRENGTH, Hand, Room
from phone_sky.trials import AFTER, STROKE, Followed, Lean, finger

INK, ASH, HAIR, FIELD, RED = kit.PALETTE.figure, kit.PALETTE.ash, kit.PALETTE.rule, kit.PALETTE.cell, kit.PALETTE.warm
PAPER_GLOW = "#f3dcc4"


def words(pen: Graphics, said: object, x: float, y: float, ink: object = ASH, size: float = 11, align: str = "left", **style) -> None:
    pen.no_stroke()
    pen.fill(ink)
    pen.text_style(kit.SANS, size, font_weight=style.get("font_weight", 400), font_variant_numeric="tabular-nums")
    pen.text_align(align)
    pen.text(str(said), x, y)


def curve(pen: Graphics, points: Sequence[tuple[float, float]], ink: object, width: float) -> None:
    pen.no_fill()
    pen.stroke(ink)
    pen.stroke_width(width)
    pen.stroke_linejoin("round")
    pen.polygon(points, closed=False)


def seconds(pen: Graphics, left: float, right: float, y: float, start: float, span: float) -> None:
    pen.stroke(HAIR)
    pen.stroke_width(1)
    pen.line(left, y, right, y)
    for second in range(int(start) + (start > int(start)), int(start + span) + 1):
        x = left + (right - left) * (second - start) / span
        pen.stroke(HAIR)
        pen.line(x, y, x, y + 4)
        words(pen, f"{second} s" if second == int(start + span) else second, x, y + 16, align="right" if x > right - 12 else "center" if x > left + 6 else "left")


def specimen(number: int, height: float, marks: Callable, taken: bool = True, lean: float = 0, seen: Callable | None = None) -> Callable:
    """One kite by its number, whole if somebody has it and in outline until then. ``seen`` is what an eye makes of a colour."""
    mark = given(number, marks)

    def draw(pen: Graphics) -> None:
        pen.translate(pen.width / 2, pen.height / 2)
        if taken:
            kite(pen, mark, height, lean, glow=seen(PAPER_GLOW) if seen else PAPER_GLOW, dye=seen(DYES[mark.dye]) if seen else None)
        else:
            form = FORMS[mark.form]
            pen.scale(height)
            pen.no_fill()
            pen.stroke(with_alpha(INK, 0.55))
            pen.stroke_width(0.9 / height)
            pen.path(form.paper)
            pen.stroke(with_alpha(INK, 0.22))
            pen.path(form.bamboo)
    return draw


def places(marks: Callable, count: int = BOTH) -> dict[tuple[str, str], int]:
    """Whose each form in each dye is."""
    return {(mark.form, mark.dye): mark.number for mark in (given(number, marks) for number in range(count, 0, -1))}


# What one finger says.

class Lanes:
    """One hand over one line of time: what the finger did, what was sent of it and what the wall made of that."""

    def __init__(self, room: Room, hand: Callable[[], Hand | None], said: list, trace: list, span: float) -> None:
        self.room, self.hand, self.said, self.trace, self.span = room, hand, said, trace, span

    def across(self, pen: Graphics, at: float) -> float:
        start = max(0, self.room.time - self.span)
        return pen.width * (at - start) / self.span

    def ticks(self, pen: Graphics, kinds: str, y: float) -> None:
        pen.stroke(INK)
        pen.stroke_width(1)
        for at, _, what in self.said:
            if what["kind"] == kinds and (x := self.across(pen, at)) >= 0 and at <= self.room.time:
                pen.line(x, y, x, y + 6)

    def tap(self, pen: Graphics) -> None:
        hand, now, base, spent = self.hand(), self.room.time, pen.height - 14, -9.0
        seen: dict[int, int] = {}
        mine = [at for at, number in self.room.gusts if hand and number == hand.mark.number]
        ends = [(self.across(pen, step * now / 500), sum(GUST_STRENGTH * (1 - (step * now / 500 - at) / GUST_FALL) ** 2 for at in mine
                                                       if 0 <= step * now / 500 - at < GUST_FALL)) for step in range(501)]
        most = 3 * GUST_STRENGTH
        curve(pen, [(x, base - 44 * wind / most) for x, wind in ends if x >= 0], INK, 1.5)
        self.ticks(pen, "Gust", base + 4)
        for at, came, what in self.said:
            if what["kind"] != "Gust" or at > now or (x := self.across(pen, at)) < 0:
                continue
            seen[what["n"]] = seen.get(what["n"], 0) + 1
            if seen[what["n"]] == 1:
                refused = hand and any(abs(came - each) < 1e-6 for each in hand.refused)
                pen.stroke(RED if refused else ASH)
                pen.stroke_width(1.2)
                pen.fill("transparent" if refused else ASH)
                pen.circle(x, 8, 4)
                if refused and at - spent > 1:              # it is said once for each time it is spent
                    spent, near_edge = at, x > pen.width - 130
                    words(pen, "refused: none left", x - 8 if near_edge else x - 4, 26, RED, align="right" if near_edge else "left")
            elif seen[what["n"]] == 2:
                near_edge = x > pen.width - 130                 # then it stands before the first of those pressed one upon another
                first = min(self.across(pen, each) for each, _, other in self.said if other["kind"] == "Gust" and at - 0.7 < each <= at)
                words(pen, "said again, done once", first - 6 if near_edge else x + 6, base + 11, RED, align="right" if near_edge else "left")

    def drag(self, pen: Graphics) -> None:
        middle, reach = pen.height / 2 - 4, pen.height / 2 - 14
        runs, before = [[]], None
        for at, _, what in self.said:
            if what["kind"] == "Pull" and at <= self.room.time and (x := self.across(pen, at)) >= 0:
                if before is not None and at - before > 0.3:
                    runs.append([])
                runs[-1].append((x, middle - reach * what["x"]))
                before = at
        for run in runs:
            if len(run) > 1:
                curve(pen, run, HAIR, 5)
        drawn = [(self.across(pen, at), middle - reach * x) for at, x, _ in self.trace]
        if len(drawn) > 1:
            curve(pen, [each for each in drawn if each[0] >= 0], INK, 1.5)
        self.ticks(pen, "Pull", pen.height - 10)

    def lean(self, pen: Graphics) -> None:
        middle, reach = pen.height / 2 - 4, 2 * (pen.height / 2 - 12)         # a gentle lean, drawn as twice what it is
        pen.stroke(HAIR)
        pen.stroke_width(1)
        pen.line(0, middle, pen.width, middle)
        for at, _, what in self.said:
            if what["kind"] == "Lean" and at <= self.room.time and (x := self.across(pen, at)) >= 0:
                pen.no_stroke()
                pen.fill(ASH)
                pen.circle(x, middle - reach * what["lean"], 1.8)
        drawn = [(self.across(pen, at), middle - reach * lean) for at, _, lean in self.trace]
        if len(drawn) > 1:
            curve(pen, [each for each in drawn if each[0] >= 0], INK, 1.5)
        self.ticks(pen, "Lean", pen.height - 10)

    def evening(self, pen: Graphics) -> None:
        turns, hand = self.room.evenings, self.hand()
        names = [self.name(colors) for _, colors in turns]
        for place, (at, colors) in enumerate(turns):
            until = turns[place + 1][0] if place + 1 < len(turns) else self.room.time
            left, right = max(0, self.across(pen, max(at, 0))), self.across(pen, until)
            if right <= 0:
                continue
            pen.no_stroke()
            for row, color in enumerate(colors):
                pen.fill(color)
                pen.rect(left, 14 + 10 * row, right - left, 10)
            words(pen, names[place], left, 9, INK)
        for at, _, what in self.said:
            if what["kind"] == "Palette" and hand and (x := self.across(pen, at)) >= 0 and at <= self.room.time:
                pen.stroke(RED)
                pen.stroke_width(2)
                pen.line(x, 0, x, 46)

    def name(self, colors: list) -> str:
        return next(name for name, each in EVENINGS.items() if each is colors)


# Any wire, any way to take it.

def stroke_over(followed: Followed) -> Callable:
    """The finger in grey, the kite in ink, and every message at the foot, in red where it never came."""
    def draw(pen: Graphics) -> None:
        span, foot = STROKE + AFTER, pen.height - 20
        middle, reach = foot / 2 + 1, foot / 2 - 3

        def at(time: float, place: float) -> tuple[float, float]:
            return pen.width * time / span, middle - reach * place

        went = [step * STROKE / 200 for step in range(201)]
        down, up = followed.asleep                          # with nobody at it there is no finger to be drawn
        for run in ([each for each in went if up <= down or each < down], [each for each in went if up > down and each >= up]):
            if run:
                curve(pen, [at(each, finger(each)) for each in run] + [at(span, finger(STROKE))] * (run[-1] >= STROKE), HAIR, 5)
        if up > down:
            pen.no_stroke()
            pen.fill(with_alpha(INK, 0.06))
            pen.rect(at(down, 0)[0], 0, at(up, 0)[0] - at(down, 0)[0], pen.height)
        curve(pen, [at(*each) for each in followed.drawn], INK, 1.5)
        pen.stroke_width(1)
        for sent, came in followed.sent:
            x = pen.width * sent / span
            pen.stroke(RED if came is None else with_alpha(INK, 0.4))
            pen.line(x, foot + 4, x if came is None else pen.width * came / span, foot + 19)
    return draw


def blown(counts: Sequence[int]) -> Callable:
    """A dot for each gust: whole for one that blew, hollow for one that never did, and red for one that blew more than once."""
    def draw(pen: Graphics) -> None:
        step = min(13.5, pen.width / len(counts))
        for place, count in enumerate(counts):
            x = 6 + step * place
            pen.stroke(RED if count > 1 else ASH if not count else INK)
            pen.stroke_width(1.2)
            pen.fill(RED if count > 1 else "transparent" if not count else INK)
            pen.circle(x, pen.height / 2, 4)
    return draw


# Any crowd, any way to count it.

def counted(crowd: Sequence[Lean], weigh: Callable[[Lean], float], comes_to: float, after: float) -> Callable:
    """A bar for each hand where it leans, as high as it counts, and in red what they come to: hollow, once one hand has changed over."""
    def draw(pen: Graphics) -> None:
        base, wide = pen.height - 16, pen.width - 24
        most = max(weigh(hand) for hand in crowd)

        def at(lean: float) -> float:
            return 12 + wide * (lean + 1) / 2

        pen.no_stroke()
        for hand in crowd:
            high = 44 * weigh(hand) / most
            pen.fill(INK if hand is crowd[0] else with_alpha(INK, 0.38))
            pen.rect(at(hand.lean) - (3 if hand is crowd[0] else 1), base - max(high, 1), 6 if hand is crowd[0] else 2, max(high, 1))
        pen.stroke(HAIR)
        pen.stroke_width(1)
        pen.line(12, base, 12 + wide, base)
        pen.line(at(0), base, at(0), base + 5)
        pen.stroke(RED)
        pen.stroke_width(1.5)
        if abs(at(after) - at(comes_to)) > 9:
            pen.line(at(comes_to), base + 8, at(after), base + 8)
            pen.fill(kit.PALETTE.background)
            pen.circle(at(after), base + 8, 4)
        pen.fill(RED)
        pen.circle(at(comes_to), base + 8, 5)
        pen.stroke_width(2)
        pen.line(at(comes_to), 6, at(comes_to), base + 8)
    return draw


# Here, silent, gone.

def attendance(room: Room, span: float, one_router: tuple[int, int]) -> Callable:
    """A row for each hand that was ever here: what it said, and what the wall took it to be."""
    def draw(pen: Graphics) -> None:
        left, right, high, top = 92, pen.width - 360, 20.0, 34
        start = max(0, room.time - span)
        hands = sorted(room.hands.values(), key=lambda hand: hand.mark.number)[-26:]
        messages = sum(len(hand.ticks) for hand in hands) or 1

        def across(at: float) -> float:
            return left + (right - left) * (max(at, start) - start) / span

        for said, x in (("messages", right + 78), ("its share of them", right + 96), ("gusts", right + 246), ("refused", right + 316)):
            words(pen, said, x, 12, align="left" if said.startswith("its") else "right")
        words(pen, "hand", 0, 12)
        seconds(pen, left, right, top + high * len(hands) + 6, start, span)
        rows = {}
        for row, hand in enumerate(hands):          # a line while it is taken to be here, hatched while it is silent, and nothing once it is gone
            y = top + high * row
            rows[hand.mark.number] = y
            pen.stroke(HAIR)
            pen.stroke_width(0.6)
            pen.line(0, y + high / 2, pen.width, y + high / 2)
            with pen.state():
                pen.translate(34, y)
                kite(pen, hand.mark, 17, 0, glow=PAPER_GLOW)
            words(pen, hand.mark.number, 0, y + 4, INK, 12)
            ticks = [*hand.ticks]
            marks = [*ticks, room.time]
            for one, next_one in zip(marks, marks[1:]):
                if min(next_one, one + AWAY) > start:
                    pen.stroke(with_alpha(INK, 0.5))
                    pen.stroke_width(1)
                    pen.line(across(one), y, across(min(next_one, one + AWAY)), y)
                if 0.6 < next_one - one < AWAY and next_one > start and sum(next_one <= at < next_one + 0.1 for at in ticks) > 9:
                    words(pen, "stalled, then all at once", across(next_one) - 7, y - 3, RED, 10.5, "right")
                if next_one - one > AWAY:           # it is silent from here, and gone from there
                    end = min(next_one, one + GONE)
                    x, until = across(one + AWAY), across(end)
                    with pen.layer(clip=Path.rect(x, y - 6, max(0, until - x), 12)):
                        pen.stroke(RED if hand.state != "here" or next_one != room.time else INK)
                        pen.stroke_width(1)
                        while x < until + 12:
                            pen.line(x, y + 6, x + 8, y - 6)
                            x += 5
                    if one + GONE < room.time:
                        words(pen, "gone", across(one + GONE) + 5, y + 4, RED)
            pen.lines([(across(at), y - 6, across(at), y + 6) for at in hand.ticks if at >= start] or [(0, 0, 0, 0)],
                      stroke=[with_alpha(INK, 0.55 if len(hand.ticks) < 900 else 0.28)] * max(1, sum(at >= start for at in hand.ticks)))
            if hand.back:
                gap = max(zip(ticks[1:], ticks), key=lambda each: each[0] - each[1])[0]
                words(pen, "and back", across(gap) - 6, y + 4, RED, 11, "right")
            count, own = len(hand.ticks), sum(number == hand.mark.number for _, number in room.gusts)
            loud = count > 0.1 * messages
            words(pen, count, right + 78, y + 4, INK, 12, "right")
            pen.no_stroke()
            pen.fill(INK)
            pen.rect(right + 96, y - 4, 360 * count / messages, 8)
            words(pen, (f"{count / messages:.0%}" if count > 0.005 * messages else "under 1%"), right + 102 + 360 * count / messages, y + 4, INK if loud else ASH)
            words(pen, own or "", right + 246, y + 4, INK, 12, "right")
            if hand.refused:
                words(pen, len(hand.refused), right + 316, y + 4, RED, 12, "right")
        pen.stroke(RED)
        pen.stroke_width(2)
        owners = {hand.token: hand.mark.number for hand in hands}
        for at, token in room.unread:
            if at >= start and owners.get(token) in rows:
                x, y = across(at), rows[owners[token]]
                pen.line(x - 5, y - 5, x + 5, y + 5)
                pen.line(x - 5, y + 5, x + 5, y - 5)
        if all(number in rows for number in one_router):
            one, other = (rows[number] for number in one_router)
            pen.stroke(ASH)
            pen.stroke_width(1)
            pen.line(60, one, 60, other)
            pen.no_stroke()
            pen.fill(INK)
            for y in (one, other):
                pen.circle(60, y, 3.2)
            with pen.state():
                pen.translate(75, (one + other) / 2)
                pen.rotate(-1.5708)
                words(pen, "{} and {}, one address".format(*one_router), 0, 0, align="center")
    return draw


# From a finger to the wall.

def latency(parts: Sequence[tuple[str, float]]) -> Callable:
    """The way a finger's place takes, each part as long as it makes the kite late."""
    def draw(pen: Graphics) -> None:
        whole = sum(each for _, each in parts)
        scale, x = pen.width / max(200, whole), 0.0
        words(pen, "The phone's own dot", 0, 12, INK, 12)
        pen.no_stroke()
        pen.fill(RED)
        pen.rect(0, 20, 3, 18)
        words(pen, "0 ms: it moves before the wall has heard", 9, 33)
        words(pen, "The kite on the wall", 0, 66, INK, 12)
        for place, (name, lasts) in enumerate(parts):
            pen.no_stroke()
            pen.fill([INK, ASH, with_alpha(INK, 0.8), with_alpha(ASH, 0.55), HAIR][place % 5])
            pen.rect(x, 74, max(1, lasts * scale - 1), 26)
            down = 122 + 17 * (len(parts) - 1 - place)          # the first is lowest, so no line goes through a word
            pen.stroke(HAIR)
            pen.stroke_width(1)
            pen.line(x + 0.5, 101, x + 0.5, down - 4)
            pen.line(x + 0.5, down - 4, x + 5, down - 4)
            words(pen, f"{name}  {lasts:.0f} ms", x + 9, down)
            x += lasts * scale
        hundred = 100 * scale
        pen.stroke(RED)
        pen.stroke_width(1.5)
        pen.line(hundred, 58, hundred, 106)
        words(pen, "100 ms, as long as a hand feels that it moves it", hundred + 6, 66, RED)
    return draw
