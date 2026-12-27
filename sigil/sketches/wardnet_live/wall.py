"""What the wall knows, as one value, and what each message makes of it.

    after = wall(before, message, now)

is all there is. Nothing in it is altered, so what stood at any moment can be
kept, stood in again, or be made anew from the messages alone. Time is an input
like another: `wall(before, None, now)` is what has become of it by then, with
nothing said, and that is how a ward falls silent, how a relay does when all
behind it have, and how an alarm that nobody answers goes to the next person.

Messages overtake one another, so nothing here goes by which came last. Whatever
order the raises and the clears of an alarm come in, it stands as it would had
they come in the order they were made.

A kind is a function: it is given what stood before of the one part it writes,
where and when the message was made, and the fields of the message, any of which
may be missing or be anything. It answers what stands now, and raises ValueError
for what it cannot read. A line more in KINDS is a kind more.

EDIT THESE FIRST
  KINDS: what each kind does and which part of the wall it writes. "wind": (wind, "gauges") is one more.
  STALE: how many beats' time may pass with nothing heard at all before a sender counts as silent.
  LADDER: who is told of an alarm nobody answers, and after how long.
  FLOOD: how close on one another alarms come to be counted under the first of them.
  SPAN, ROWS_KEPT, REPEATS: how far back the lines go, how many rows are kept, and what is one row with a count.
"""

import json
from bisect import insort
from collections import Counter
from inspect import signature
from math import exp, inf, isfinite
from typing import Any, NamedTuple

from wardnet_live.network import RELAY, RELAYS, WARDS

STALE = 2.5
LADDER = [("console 3", 0), ("duty officer", 5), ("site lead", 7.5)]
FLOOD = 0.25
SPAN, ROWS_KEPT, REPEATS = 20, 60, 0.5
LATE = 0.5                          # seconds on the way from which a message is said to be late
RESTARTED = 1000                    # a number this far from the last is of a sender that has begun anew
TURNS, CAUSES = 64, 1024            # how many turns of one cause are remembered, and of how many alarms
TIMES = "made", "left", "clock"     # the fields of a message that say when, and nothing of what

SILENT = "SILENT"
NOTHING = "the wall", "HEARS NOTHING"

NORMAL, UNACKNOWLEDGED, ACKNOWLEDGED, RETURNED, SHELVED = STATES = (
    "normal", "unacknowledged", "acknowledged", "returned", "shelved")
HAPPENINGS = "raise", "clear", "ack", "shelve", "time"


class Unread(NamedTuple):
    """What came and is no message: why, and as much of it as can be shown."""

    why: str
    shown: str


class Said(NamedTuple):
    """One message with its three times: when it was made, when it arrived and in which frame it was heard."""

    door: str
    data: Any
    made: float
    arrived: float
    heard: float
    number: int = 0


class At(NamedTuple):
    """Who a message is of, and when it was made, arrived and is heard."""

    sender: str
    made: float
    arrived: float
    now: float
    seq: int | None = None
    is_own: bool = False            # found by the wall itself, and told by nobody


class Heard(NamedTuple):
    """The newest thing made by a sender of all that came from it, whatever kind it was."""

    made: float
    arrived: float


class Row(NamedTuple):
    key: tuple
    made: float
    arrived: float
    sender: str
    tag: str
    body: str
    count: int = 1
    last: float = 0


class Gauge(NamedTuple):
    value: float
    made: float
    highest: float
    highest_at: float
    trace: tuple = ()               # (made, arrived, value) of the last SPAN seconds, in the order they were made


class Beat(NamedTuple):
    """What a sender promised: to be heard of again within `every` seconds."""

    made: float
    every: float
    marks: tuple = ()               # (made, arrived), or (made, None) where one is missing
    is_silent: bool = False


class Card(NamedTuple):
    sender: str
    value: str
    note: str
    made: float


class Alarm(NamedTuple):
    sender: str
    name: str
    priority: int
    state: str
    raised: float
    is_active: bool = True          # whether what raised it still holds
    count: int = 1
    by: str = ""                    # who acknowledged or shelved it
    acted: float = 0
    until: float = 0                # when a shelved one comes back
    told: int = 1                   # how many of LADDER have been told
    after: tuple | None = None      # the alarm it followed on
    followed: tuple = ()            # the names of those that followed on it, each with how many
    noticed: float = 0              # when the wall heard of it


class Cause(NamedTuple):
    """When what raises one alarm began to hold and when it ceased to, in the order that happened."""

    turns: tuple = ()               # (made, holds)
    let_go: float = -inf            # up to here all of it was seen to its end


class Alarms(NamedTuple):
    standing: dict = {}
    causes: dict = {}               # the Cause of each, kept after it stands no longer, and from before it does
    run: tuple | None = None        # the first of those that follow close on one another, and when the last of them was made
    taken: Counter = Counter()      # how often each state met each happening
    newest: tuple | None = None     # and which did last
    first_out: bool = True          # whether the first of many stands over the others, or the newest over all


class Stream(NamedTuple):
    """The numbers of one sender's messages of one kind."""

    first: int
    highest: int
    heard: int = 1
    missing: frozenset = frozenset()
    twice: int = 0
    disordered: int = 0
    late: int = 0
    transit: float = 0
    jitter: float = 0


class Tally(NamedTuple):
    count: int = 0
    newest: float = -10
    rate: float = 0                 # messages a second, over about the last half second


class Wall(NamedTuple):
    now: float = 0
    order: str = "made"             # what things are put in order by: when they were "made", or when they "arrived"
    heard: dict = {}
    rows: tuple = ()
    gauges: dict = {}
    beats: dict = {}
    cards: dict = {}
    alarms: Alarms = Alarms()
    streams: dict = {}
    doors: dict = {}
    unread: tuple = ()              # the last that could not be read, each with its door and when it was heard
    unread_count: int = 0
    unnumbered: int = 0             # of these nobody knows how many were lost


# The words and numbers a stranger sends.

def as_sent(data: dict) -> str:
    """A message as it was written, without its times."""
    return words(json.dumps({name: value for name, value in data.items() if name not in TIMES}, ensure_ascii=False, separators=(",", ":")))


def words(value) -> str:
    """Any value as words that can be set. What would steer the line it stands in is shown as the sign it is."""
    said = ("" if value is None else str(value)).encode("utf-8", "replace").decode()
    return "".join(sign if sign.isprintable() else f"[{ord(sign):04X}]" for sign in said[:400])


def number(value, of: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float) or not isfinite(value):
        raise ValueError(f"{of} is no number: {words(value)[:20]!r}")
    return value


# The kinds.

def row(rows, at: At, /, tag="INFO", body=""):
    """A row of the log, where it was made"""
    tag, body = words(tag).upper(), words(body)
    for place in range(len(rows) - 1, max(-1, len(rows) - 6), -1):
        same = rows[place]
        if (same.sender, same.tag) == (at.sender, tag) and tag == "DEBUG" and abs(at.made - same.last) < REPEATS:
            grown = same._replace(count=same.count + 1, last=max(same.last, at.made), body=body)
            return (*rows[:place], grown, *rows[place + 1:])
    rows = [*rows]
    insort(rows, Row((at.sender, at.seq, at.made), at.made, at.arrived, at.sender, tag, body, last=at.made), key=lambda row: row.made)
    return tuple(rows[-ROWS_KEPT:])


def gauge(gauges, at: At, /, name="", value=None):
    """The newest made stands, and the highest"""
    value, key = number(value, "value"), (at.sender, words(name))
    before = gauges.get(key) or Gauge(value, at.made, value, at.made)
    trace = [each for each in before.trace if each[0] > at.now - SPAN]
    insort(trace, (at.made, at.arrived, value))
    if at.made >= before.made:
        before = before._replace(value=value, made=at.made)
    if value > before.highest:
        before = before._replace(highest=value, highest_at=at.made)
    return {**gauges, key: before._replace(trace=tuple(trace))}


def card(cards, at: At, /, title="UNTITLED", value="", note=""):
    """A card, known by its title, as of then"""
    before = cards.get(words(title))
    if before and before.made > at.made:
        return cards
    return {**cards, words(title): Card(at.sender, words(value), words(note), at.made)}


def beat(beats, at: At, /, every=1):
    """Somebody is there, and when to hear next"""
    before = beats.get(at.sender) or Beat(at.made, 1)
    marks = [mark for mark in before.marks if mark[0] > at.now - SPAN]
    gap = round((at.made - before.made) / before.every)
    if 1 < gap < STALE + 1:
        marks += [(before.made + before.every * step, None) for step in range(1, gap)]
    marks = [mark for mark in marks if mark[1] is not None or abs(mark[0] - at.made) > before.every / 2]
    marks = tuple(sorted([*marks, (at.made, at.arrived)], key=lambda mark: mark[0]))
    return {**beats, at.sender: Beat(max(before.made, at.made), max(0.1, number(every, "every")), marks, before.is_silent)}


def step(state: str, happening: str, is_active: bool) -> str:
    """What becomes of an alarm in a state as something happens to it. `is_active` is whether its cause still holds."""
    match state, happening:
        case ("normal", "raise") | ("returned", "raise"):
            return "unacknowledged"
        case "unacknowledged", "clear":
            return "returned"           # it was there, and nobody saw
        case "unacknowledged", "ack":
            return "acknowledged"
        case ("acknowledged", "clear") | ("returned", "ack"):
            return "normal"
        case ("unacknowledged" | "acknowledged" | "returned"), "shelve":
            return "shelved"
        case "shelved", "time":
            return "unacknowledged" if is_active else "normal"
    return state


def happens(alarms: Alarms, key: tuple, happening: str, **changed) -> Alarms:
    """One thing that happens to one alarm. What is normal again stands no longer."""
    before = alarms.standing[key]
    changed = before._replace(**changed)
    after = changed._replace(state=step(before.state, happening, changed.is_active))
    standing, causes = {**alarms.standing, key: after}, alarms.causes
    if after.state == NORMAL:
        del standing[key]
        causes = {**causes, key: causes[key]._replace(let_go=causes[key].turns[-1][0])}
    return alarms._replace(standing=standing, causes=causes, taken=alarms.taken + Counter([(before.state, happening)]),
                           newest=(before.state, happening))


def turned(alarms: Alarms, key: tuple, made: float, holds: bool) -> tuple[Alarms, dict, bool]:
    """Puts one turn of a cause where it was made. Answers what is known of the alarm by all of them, whatever order they
    came in, and whether this turn is the newest there is."""
    cause = alarms.causes.get(key, Cause())
    turns = [*cause.turns]
    insort(turns, (made, holds))
    causes = {name: each for name, each in alarms.causes.items() if name != key}
    if len(causes) >= CAUSES:
        del causes[next(iter(causes))]
    causes[key] = cause._replace(turns=tuple(turns[-TURNS:]))
    raises = [made for (made, holds), (_, held) in zip(turns, [(0, False), *turns])
              if holds and not held and made > cause.let_go]
    known = {"is_active": turns[-1][1], "count": max(1, len(raises)), "raised": min(raises, default=made)}
    return alarms._replace(causes=causes), known, turns[-1] == (made, holds)


def alarm(alarms, at: At, /, name="ALARM", priority=2):
    """Raises one. It stands until it is let go of"""
    key, priority = (at.sender, words(name)), int(number(priority, "priority"))
    alarms, known, is_newest = turned(alarms, key, at.made, True)
    if at.made <= alarms.causes[key].let_go:
        return alarms                   # it came after somebody had seen the end of it
    if key in alarms.standing:
        if is_newest:
            return happens(alarms, key, "raise", **known)
        return alarms._replace(standing={**alarms.standing, key: alarms.standing[key]._replace(**known)})
    run, after, standing = alarms.run, None, dict(alarms.standing)
    first = standing.get(run[0]) if run else None
    if alarms.first_out and not at.is_own and first and abs(at.made - run[1]) <= FLOOD and priority > first.priority:
        after, run = run[0], (run[0], max(run[1], at.made))
        followed = Counter(dict(first.followed)) + Counter([words(name)])
        standing[after] = first._replace(followed=tuple(followed.most_common()))
    elif not at.is_own:
        run = key, at.made
    standing[key] = Alarm(at.sender, words(name), priority, NORMAL, after=after, noticed=at.now, **{**known, "is_active": True})
    alarms = happens(alarms._replace(standing=standing, run=run), key, "raise")
    return alarms if known["is_active"] else happens(alarms, key, "clear", is_active=False)     # its end came before it did


def clear(alarms, at: At, /, name=""):
    """Its cause has gone, seen or not"""
    key = at.sender, words(name)
    alarms, known, is_newest = turned(alarms, key, at.made, False)
    if key not in alarms.standing:
        return alarms           # it is remembered, for an alarm that it overtook
    if is_newest:
        return happens(alarms, key, "clear", **known)
    return alarms._replace(standing={**alarms.standing, key: alarms.standing[key]._replace(**known)})


def asked(alarms: Alarms, of) -> tuple:
    for key in alarms.standing:
        if " ".join(key) == of:
            return key
    raise ValueError(f"no such alarm stands: {words(of)[:40]!r}")


def ack(alarms, at: At, /, of="", by="somebody"):
    """A hand: seen, with all that followed on it"""
    first, standing = asked(alarms, of), alarms.standing

    def is_of_it(key) -> bool:
        return key == first or key in standing and is_of_it(standing[key].after)

    for key in filter(is_of_it, standing):
        alarms = happens(alarms, key, "ack", by=words(by), acted=at.made)
    return alarms


def shelve(alarms, at: At, /, of="", seconds=30, by="somebody"):
    """A hand: not now, and back by itself"""
    until = at.made + number(seconds, "seconds")
    return happens(alarms, asked(alarms, of), "shelve", by=words(by), acted=at.made, until=until)


#: What each kind does, and the part of the wall it writes.
KINDS = {
    "row": (row, "rows"),
    "gauge": (gauge, "gauges"),
    "beat": (beat, "beats"),
    "card": (card, "cards"),
    "alarm": (alarm, "alarms"),
    "clear": (clear, "alarms"),
    "ack": (ack, "alarms"),
    "shelve": (shelve, "alarms"),
}
FIELDS = {kind: [*signature(take).parameters][2:] for kind, (take, _) in KINDS.items()}


# What the numbers of a sender tell.

def numbered(stream: Stream | None, seq: int, transit: float) -> tuple[Stream, bool]:
    """What is known once a number has come, and whether it is another copy of one that was here."""
    if stream is None or abs(seq - stream.highest) > RESTARTED:
        return Stream(seq, seq, transit=transit, late=int(transit > LATE)), False
    if stream.first <= seq <= stream.highest and seq not in stream.missing:
        return stream._replace(twice=stream.twice + 1), True
    jitter = stream.jitter + (abs(transit - stream.transit) - stream.jitter) / 16
    # What lies between a number and those there were is missing until it comes, on either side of them.
    between = {*range(stream.highest + 1, seq), *range(seq + 1, stream.first)}
    return stream._replace(
        first=min(seq, stream.first), highest=max(seq, stream.highest), heard=stream.heard + 1,
        missing=stream.missing - {seq} | between,
        disordered=stream.disordered + (seq < stream.highest), late=stream.late + (transit > LATE),
        transit=transit, jitter=jitter), False


def tallied(tally: Tally, at: float) -> Tally:
    past = max(0, at - tally.newest)
    return Tally(tally.count + 1, max(at, tally.newest), tally.rate * exp(-2 * past) + 2)


# The wall.

def wall(before: Wall, said: Said | None, now: float) -> Wall:
    """What stands once a message was heard, or once it is `now` and none was."""
    if said is None:
        return by_then(before, now)
    before = before._replace(doors={**before.doors, said.door: tallied(before.doors.get(said.door, Tally()), said.arrived)})
    data = said.data
    if isinstance(data, Unread):
        return refused(before, said, data)
    kind, sender, seq = data.get("kind"), words(data.get("from") or "somebody"), data.get("seq")
    made, last = said.made if before.order == "made" else said.arrived, before.heard.get(sender)
    if last is None or made > last.made:
        before = before._replace(heard={**before.heard, sender: Heard(made, said.arrived)})
    if isinstance(seq, int):
        stream, is_again = numbered(before.streams.get((sender, words(kind))), seq, said.arrived - said.made)
        before = before._replace(streams={**before.streams, (sender, words(kind)): stream})
        if is_again:
            return before
    else:
        seq, before = None, before._replace(unnumbered=before.unnumbered + 1)
    last, beat = before.heard[sender], before.beats.get(sender)
    if beat and beat.is_silent and now < last.made + STALE * beat.every:
        before = before._replace(beats={**before.beats, sender: beat._replace(is_silent=False)},
                                 alarms=speaks(before.alarms, sender, last.made, now))
    if not isinstance(kind, str) or kind not in KINDS:
        return refused(before, said, Unread(f"no kind that is known: {words(kind)[:20]!r}", as_sent(data)))
    take, part = KINDS[kind]
    at = At(sender, made, said.arrived, now, seq)
    try:
        after = before._replace(**{part: take(getattr(before, part), at, **{name: data[name] for name in FIELDS[kind] if name in data})})
    except (TypeError, ValueError, OverflowError) as problem:
        return refused(before, said, Unread(words(problem), as_sent(data)))
    return after


def refused(before: Wall, said: Said, unread: Unread) -> Wall:
    return before._replace(unread=((said.heard, said.door, unread), *before.unread)[:8], unread_count=before.unread_count + 1)


def by_then(before: Wall, now: float) -> Wall:
    """What time alone has done: who has fallen silent, who is told next, and what comes back from the shelf."""
    beats, alarms = before.beats, before.alarms
    for sender, one in beats.items():
        last = before.heard[sender].made
        if not one.is_silent and now >= (due := last + STALE * one.every):
            beats = {**beats, sender: one._replace(is_silent=True)}
            alarms = alarm(alarms, At(sender, last, due, due, is_own=True), SILENT, 2)
            if alarms.first_out and (relay := RELAY.get(sender)) and are_silent(behind := RELAYS[relay], beats):
                alarms = raised_over(alarms, (relay, SILENT), behind, max(before.heard[ward].made for ward in behind), 2, now)
    if alarms.first_out and NOTHING not in alarms.standing and are_silent(WARDS, beats) \
            and now >= (last := max(one.made for one in before.heard.values())) + STALE:
        alarms = raised_over(alarms, NOTHING, RELAYS, last, 1, now)
    for key, one in alarms.standing.items():
        if one.state == SHELVED and now >= one.until:
            alarms = happens(alarms, key, "time", by="", noticed=one.until, told=1)
        while (one := alarms.standing.get(key)) and one.state in (UNACKNOWLEDGED, RETURNED) and not is_under(alarms, one) \
                and one.told < len(LADDER) and now >= one.noticed + LADDER[one.told][1]:
            alarms = happens(alarms, key, "time", told=one.told + 1)
    return before._replace(now=now, beats=beats, alarms=alarms)


def are_silent(wards, beats: dict) -> bool:
    return all(ward in beats and beats[ward].is_silent for ward in wards)


def raised_over(alarms: Alarms, key: tuple, over, made: float, priority: int, now: float) -> Alarms:
    """One cause is one alarm. Where all behind a relay are silent it is the relay that is, and where all wards are and
    nobody else is heard of, it is the wall that hears nothing. Those that stood before are counted under it."""
    alarms = alarm(alarms, At(key[0], made, now, now, is_own=True), key[1], priority)
    under = {(each, SILENT): alarms.standing[each, SILENT]._replace(after=key) for each in over if (each, SILENT) in alarms.standing}
    many = sum(max(1, sum(many for _, many in one.followed)) for one in under.values())
    return alarms._replace(standing={**alarms.standing, **under, key: alarms.standing[key]._replace(followed=((SILENT, many),))})


def speaks(alarms: Alarms, sender: str, made: float, now: float) -> Alarms:
    """Somebody who was silent is heard again, and so is all that it was heard through."""
    for key in ((sender, SILENT), (RELAY.get(sender), SILENT), NOTHING):
        if key in alarms.standing and alarms.standing[key].is_active:
            alarms = clear(alarms, At(key[0], made, now, now, is_own=True), key[1])
    return alarms


def played(messages, at: float, start: Wall = Wall(), order: str = "made", first_out: bool = True) -> Wall:
    """The wall as it stood at a moment, from what was heard by then."""
    now, start = start.now, start._replace(order=order, alarms=start.alarms._replace(first_out=first_out))
    for said in messages:
        if said.heard > at:
            break
        if said.heard != now:
            now, start = said.heard, wall(start, None, said.heard)
        start = wall(start, said, now)
    return wall(start, None, at)


def cut(messages, since: float, relay: str | None = None) -> list[Said]:
    """The same night, had a relay died at some moment, or all of the network where none is named."""
    behind = (relay, *RELAYS[relay]) if relay else ()
    return [said for said in messages if said.made < since or relay and not (isinstance(said.data, dict) and said.data.get("from") in behind)]


# What the console asks of it.

ORDER = {UNACKNOWLEDGED: 0, RETURNED: 0, ACKNOWLEDGED: 1, SHELVED: 2}


def is_under(alarms: Alarms, one: Alarm) -> bool:
    """Whether it is counted under the one it followed on. What wants a hand is never under what wants none, nor what still
    holds under what no longer does."""
    first = alarms.standing.get(one.after)
    return first is not None and ORDER[first.state] <= ORDER[one.state] and (first.is_active or not one.is_active)


def spoken_of(alarms: Alarms) -> list[tuple]:
    """The alarms that stand by themselves, and not under one they followed on: those that want a hand first, the gravest first."""
    standing = alarms.standing
    if not alarms.first_out:
        return sorted(standing, key=lambda key: -standing[key].noticed)
    return sorted((key for key, one in standing.items() if not is_under(alarms, one)),
                  key=lambda key: (ORDER[standing[key].state], standing[key].priority, standing[key].raised))


def is_forsaken(one: Alarm, now: float) -> bool:
    """Whether everybody there is was told of it, and it still wants a hand."""
    return one.state in (UNACKNOWLEDGED, RETURNED) and one.told == len(LADDER) and now > one.noticed + LADDER[-1][1]


def wants_a_hand(alarms: Alarms) -> int:
    return sum(alarms.standing[key].state in (UNACKNOWLEDGED, RETURNED) for key in spoken_of(alarms))


def counted(wall: Wall) -> dict[str, int]:
    """What the numbers come to over all senders."""
    streams = wall.streams.values()
    return {name: sum(tell(each) for each in streams) for name, tell in {
        "heard": lambda each: each.heard, "never came": lambda each: len(each.missing), "twice": lambda each: each.twice,
        "out of order": lambda each: each.disordered, "late": lambda each: each.late}.items()}
