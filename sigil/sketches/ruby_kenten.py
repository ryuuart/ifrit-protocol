"""Readings and sesame marks beside Japanese columns, set in metal on the left and pulled on paper on the right.

A reading, or ruby, is a line of smaller sorts that stands against its base, so its room is in the column before the
text is broken into columns. The sheet is laid out first: blue pencil squares are the bodies of the base, a red band is
the room of the readings, and each red bracket is what one of them belongs to, a character or a whole compound. Then
the type is set, block by block from the right of the page, with metal or wood wherever the paper is to stay bare. It
is inked, the sesame marks are wiped and dabbed red, and the sheet is folded over on it and rubbed. The page and the
forme are one drawing, seen straight and in the mirror of the fold. What the setting came to is pencilled in last, in
points. Every other round the reading of a single character stands level with its head and not in its middle, which is
the older way.

EDIT THESE FIRST
  SETTINGS: each column's words, what is read how in them, and what its caption says.
  BASE, READING, HEAD: the sizes of the type, in units; two units are a point.
  DEPTH: how many characters the columns of the two broken settings hold.
  ALIGN: how the reading of one character stands beside it, round by round, as CSS's ruby-align has it.
  ACTS: when each part of the work begins and ends, in seconds.
"""

from dataclasses import replace
from math import ceil
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Path, brush, sketch, use_time
from sigil.compositor import shader
from sigil.elements import Element, box
from sigil.signals import computed
from sigil.text import TextLayout, layout

WIDTH, HEIGHT = 1440, 1024
FOLD = WIDTH / 2
#: The printers' sizes, each half the one before: 42 points for the title, 21 for the text, 10.5 for what is beside it.
HEAD, BASE, READING, SMALL = 84, 42, 21, 14
DEPTH = 4
ALIGN = {"space-around": "in the middle", "start": "level with its head"}

MINCHO, LATIN, HAND = "'Hiragino Mincho ProN', 'Yu Mincho', 'Noto Serif JP'", "Marion, 'Times New Roman'", "Bradley Hand"
PAPER, INK, VERMILION, BLUE, RED = "#ece5d3", "#1b1917", "#bb2f24", "#4d6f9c", "#c24a3a"

DICTIONARY = "序文のあとに国語辞典が立つ。"
EACH = [("国", "こく"), ("語", "ご"), ("辞", "じ"), ("典", "てん")]


class Setting(NamedTuple):
    """A column of text, what is read how in it, what is stressed, and how many characters its columns break at."""

    across: float
    down: float
    japanese: str
    english: str
    note: str
    words: str
    read: list = []
    stressed: str | None = None
    deep: int | None = None


#: Every setting's place on the page in modules, its caption and its text.
SETTINGS = {
    "mono": Setting(18, 5.5, "モノルビ", "MONO", "A reading per character; the column makes room.",
                    "日本語の書物。", [("日", "に"), ("本", "ほ"), ("語", "ご")]),
    "group": Setting(12, 5.5, "グループルビ", "GROUP", "One reading for the whole compound.",
                     "日本語の書物。", [("書物", "しょもつ")]),
    "jukugo": Setting(6, 5.5, "熟語ルビ", "JUKUGO", "A reading for each character in a compound.",
                      "国語辞典を引く。", EACH),
    "kenten": Setting(0, 5.5, "圏点", "KENTEN", "A sesame mark for each character that is stressed.",
                      "ここだけは見逃すな。", stressed="見逃す"),
    "split": Setting(12, 31.75, "熟語ルビ", "SPLIT ACROSS A COLUMN", "The base breaks inside the compound, and its reading with it.",
                     DICTIONARY, EACH, deep=DEPTH),
    "whole": Setting(0, 31.75, "グループルビ", "KEPT WHOLE", "One reading for all four does not break, so they go over together.",
                     DICTIONARY, [("国語辞典", "こくごじてん")], deep=DEPTH),
}

#: The page in modules of half a base: where its type begins, and how many it is across and down.
MODULE = BASE / 2
LEFT, TOP, ACROSS, DOWN = FOLD + 45, 50, 30, 44

ROUND = 25.0
ACTS = dict(laying=(0.6, 3.4), setting=(1.8, 7.4), inking=(7.6, 8.8), folding=(9.3, 10.4), rubbing=(10.4, 11.3),
            lifting=(11.3, 12.5), figuring=(12.6, 15.4), clearing=(23.6, 25.0))

# `input0` is what is printed, `input1` the forme as how high, of what and when each piece of it is set, `input2` the
# pencil and `input3` when each of its lines is drawn. All of them lie as the page does; the forme is read mirrored.
WORKSHOP = """
fn at(p: vec2<f32>) -> vec2<f32> { return p / params.size; }
fn during(act: vec2<f32>) -> f32 { return clamp((params.now - act.x) / (act.y - act.x), 0.0, 1.0); }
fn eased(act: vec2<f32>) -> f32 { return smoothstep(0.0, 1.0, during(act)); }
fn mirrored(p: vec2<f32>) -> vec2<f32> { return vec2<f32>(2.0 * params.fold - p.x, p.y); }

struct Metal { height: f32, face: f32, tone: f32, print: vec4<f32> }

fn forme(p: vec2<f32>) -> Metal {
    let place = at(mirrored(p));
    let piece = sample(input1, place);
    let print = sample(input0, place);
    let work = during(params.setting) * 1.02 - during(params.clearing) * 1.1;
    let set_now = smoothstep(0.0, 0.004, work - piece.b);
    let face = print.a * set_now;
    return Metal(mix(piece.r * set_now, 1.0, face), face, piece.g, print);
}

// The floor of the galley, its wooden rim, and the cord that holds the page of type together.
fn galley(p: vec2<f32>) -> vec4<f32> {
    let out = max(params.block.xy - p, p - params.block.zw);
    let away = max(out.x, out.y);
    var color = vec3<f32>(0.255, 0.262, 0.262) * (0.86 + 0.22 * noise(vec2<f32>(p.x * 0.9, p.y * 0.012)) + 0.12 * noise(p * 0.05));
    let rim = min(min(p.x, p.y), params.size.y - p.y);
    if rim < 17.0 {
        let along = select(p.xy, p.yx, p.x < 17.0 && p.y > p.x && params.size.y - p.y > p.x);
        color = vec3<f32>(0.47, 0.31, 0.185) * (0.72 + 0.5 * noise(vec2<f32>(along.x * 0.02, along.y * 0.9)));
        color *= 0.75 + 0.5 * smoothstep(17.0, 13.0, rim);
    } else {
        color *= 0.5 + 0.5 * smoothstep(17.0, 40.0, rim);
    }
    let bound = during(params.setting) - during(params.clearing) * 8.0;
    if away > 1.0 && away < 19.0 && bound > 0.99 {
        let turn = fract((away - 1.0) / 6.0) - 0.5;
        let run = select(p.x, p.y, out.x > out.y) * select(-1.0, 1.0, p.x + p.y > params.size.y * 0.8);
        let twist = 0.5 + 0.5 * sin(run * 1.15 + turn * 5.0);
        color = vec3<f32>(0.80, 0.73, 0.58) * (0.98 - 2.6 * turn * turn) * (0.70 + 0.34 * twist);
    } else if away > 0.0 && bound > 0.99 {
        color *= 0.45 + 0.55 * smoothstep(0.0, 30.0, away - 19.0);
    }
    return vec4<f32>(color, 1.0);
}

fn type_of(p: vec2<f32>) -> vec3<f32> {
    let here = forme(p);
    if here.height < 0.02 { return galley(p).rgb; }
    let sun = normalize(vec2<f32>(-0.62, -0.78));
    let near = 0.55;
    let slope = vec2<f32>(forme(p + vec2<f32>(near, 0.0)).height - forme(p - vec2<f32>(near, 0.0)).height,
                          forme(p + vec2<f32>(0.0, near)).height - forme(p - vec2<f32>(0.0, near)).height);
    var dark = 0.0;
    for (var step = 1.0; step < 7.0; step += 1.0) {
        dark = max(dark, forme(p + sun * step * 1.3).height - here.height - step * 0.075);
    }
    let wood = smoothstep(0.48, 0.52, here.tone);
    let own = chance(vec2<f32>(floor(here.tone * 255.0 + 0.5), 7.0));
    // A sort is cut a hair out of square, so each of them sends back another part of the window.
    let sweep = p.x * 0.0021 + p.y * 0.0013 + own * 1.4 + 0.22 * sin(params.time * 0.35);
    let window = pow(0.5 + 0.5 * cos(sweep * 6.2831), 6.0);
    let scratch = noise(vec2<f32>(p.x * 0.35 + p.y * 1.1, p.y * 0.08 - p.x * 0.02)) - 0.5;
    var metal = vec3<f32>(0.62, 0.635, 0.645) * (0.66 + 0.34 * own + 0.16 * scratch) + window * vec3<f32>(0.20, 0.21, 0.22);
    metal *= mix(0.55, 1.0, smoothstep(0.45, 0.8, here.height));
    let grain = noise(vec2<f32>(p.y * 0.022 + own * 90.0, p.x * 0.75)) * 0.6 + noise(vec2<f32>(p.y * 0.07, p.x * 1.9)) * 0.4;
    let timber = mix(vec3<f32>(0.50, 0.345, 0.215), vec3<f32>(0.70, 0.525, 0.35), grain) * (0.72 + 0.4 * own);
    var color = mix(metal, timber, wood);

    // The faces are bright where they were cast, and black once the roller has been over them.
    let inked = step(p.y, params.roller) * (1.0 - during(params.clearing));
    let bright = vec3<f32>(0.80, 0.82, 0.83) * (0.86 + 0.2 * window);
    let printed = here.print.rgb / max(here.print.a, 0.01);
    let stressed = smoothstep(0.2, 0.4, printed.r - printed.b);
    let film = mix(params.ink.rgb * 0.8, printed, stressed * params.dabbed) + (0.05 + 0.24 * window * 0.4) * params.sky.rgb;
    color = mix(color, mix(bright, film, inked), smoothstep(0.35, 0.9, here.face));
    color *= 1.0 - 0.62 * clamp(dark * 1.7, 0.0, 1.0);
    color += -dot(slope, sun) * -0.30 * mix(1.0, 0.45, wood);
    return color;
}

fn bench(p: vec2<f32>) -> vec3<f32> {
    let grain = noise(vec2<f32>(p.x * 0.006, p.y * 0.35)) * 0.6 + noise(vec2<f32>(p.x * 0.02, p.y * 1.3)) * 0.4;
    return mix(vec3<f32>(0.135, 0.105, 0.085), vec3<f32>(0.245, 0.185, 0.14), grain);
}

fn paper_at(place: vec2<f32>) -> vec3<f32> {
    let pulp = noise(place * 0.012) * 0.5 + noise(place * 0.05) * 0.3 + noise(place * 0.9) * 0.2;
    let fibre = noise(vec2<f32>(place.x * 0.22 + place.y * 0.10, place.y * 1.5 - place.x * 0.3));
    return params.paper.rgb * (0.955 + 0.06 * pulp + 0.025 * fibre);
}

// The side that is printed: the ink, the bite of the type round it, and the pencil.
fn front(place: vec2<f32>) -> vec3<f32> {
    var color = paper_at(place);
    let pencil = sample(input2, at(place));
    let drawn = step(sample(input3, at(place)).r + 0.002, params.pencil);
    color = mix(color, pencil.rgb / max(pencil.a, 0.01), pencil.a * drawn);
    if params.pulled > 0.5 {
        let bite = vec2<f32>(0.75, 0.75);
        let lip = sample(input0, at(place + bite)).a - sample(input0, at(place - bite)).a;
        color *= 1.0 + 0.085 * lip;
        let print = sample(input0, at(place));
        // A sort that stands a hair low prints a little grey.
        let own = chance(vec2<f32>(floor(sample(input1, at(place)).g * 255.0 + 0.5), 7.0));
        let cover = print.a * (0.90 + 0.08 * own - 0.10 * smoothstep(0.55, 0.9, noise(place * 1.7)));
        color = mix(color, print.rgb / max(print.a, 0.01), cover);
    }
    return color;
}

// The other side: bare, but for the type that stands up through it where it has been rubbed.
fn behind(place: vec2<f32>) -> vec3<f32> {
    let bite = vec2<f32>(-0.9, 0.9);
    let lip = sample(input0, at(place + bite)).a - sample(input0, at(place - bite)).a;
    let rubbed = step(place.y, params.rubbed * params.size.y);
    return paper_at(place + 300.0) * (0.95 - 0.05 * sample(input0, at(place)).a * rubbed + 0.16 * lip * rubbed);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    var color: vec3<f32>;
    if p.x < params.fold { color = type_of(p); } else { color = bench(p); }

    // The roller: a cylinder of gelatine on its way down the forme.
    let off = (p.y - params.roller) / 46.0;
    if p.x < params.fold - 8.0 && p.x > 26.0 {
        if abs(off) < 1.0 {
            let round = sqrt(1.0 - off * off);
            color = vec3<f32>(0.10, 0.085, 0.08) * (0.35 + 0.9 * round)
                + vec3<f32>(0.42, 0.40, 0.38) * exp(-pow((off + 0.42) / 0.13, 2.0)) * (0.8 + 0.2 * noise(vec2<f32>(p.x * 0.05, 3.0)));
        } else if off > 0.0 { color *= 1.0 - 0.55 * exp(-(off - 1.0) * 2.6); }
    }

    // The sheet turns about the fold. Where the eye, high over it, sees the sheet, `along` is how far from the fold.
    let x = p.x - params.fold - params.slide;
    let turned = vec2<f32>(cos(params.turn), sin(params.turn));
    let under = x / (turned.x + 0.28 * turned.y + select(-0.0001, 0.0001, turned.x + 0.28 * turned.y > 0.0));
    let soft = 5.0 + 60.0 * turned.y;
    let shadow = smoothstep(-soft, 0.0, under) * (1.0 - smoothstep(params.sheet, params.sheet + soft, under));
    color *= 1.0 - 0.45 * shadow;
    let facing = params.eye * turned.x + x * turned.y;
    let along = x * params.eye / facing;
    let nearer = (params.eye - along * turned.y) / params.eye;
    let place = vec2<f32>(params.fold + along, (p.y - 0.5 * params.size.y) * nearer + 0.5 * params.size.y);
    let edge = min(along, min(params.sheet - along, min(place.y - 13.0, params.size.y - 13.0 - place.y)));
    if edge > 0.0 {
        let light = 0.80 + 0.20 * abs(turned.x) + 0.05 * turned.y * select(1.0, -1.0, facing > 0.0);
        if facing > 0.0 { color = front(place) * light; } else { color = behind(place) * light; }
        // The paper is creased at the fold.
        color *= 1.0 - 0.20 * exp(-along / 7.0);
    }
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


def points(units: float) -> str:
    """A length in printers' points, to the quarter."""
    whole, quarters = divmod(round(units / 2 * 4), 4)
    return (str(whole) if whole or not quarters else "") + ("", "¼", "½", "¾")[quarters]


def readings(words: str, given) -> list:
    """Each reading with where its base begins and ends in the words, as ``ruby=`` takes it."""
    return [(words.index(base), words.index(base) + len(base), reading) for base, reading in given]


class Page:
    """What is printed, and what it takes to print it: each piece of the forme by its block, place, size and material."""

    def __init__(self, align: str):
        self.align, self.pieces, self.blocks = align, [], []
        self.printed = Graphics(WIDTH, HEIGHT)
        self.printed.no_stroke()
        self.printed.fill(INK)

    def column(self, x: float, y: float, words: str, size: float, small: float, given=(),
               stressed: str | None = None, deep: int | None = None) -> TextLayout:
        """Vertical text with its readings, the text's top left corner at (x, y), and the sorts of both."""
        deep = (deep or len(words)) * size
        marks = readings(words, given)
        spans = [(words.index(stressed), words.index(stressed) + len(stressed), dict(text_emphasis=f"sesame {VERMILION}"))] if stressed else ()
        made = layout(words, height=deep, writing_mode="vertical-rl", font_family=MINCHO, lang="ja", font_size=size, line_height=1,
                      ruby=[(start, end, reading, dict(font_size=small, ruby_align=self.align if end - start == 1 else "space-around"))
                            for start, end, reading in marks], spans=spans)
        self.printed.text(made, x, y)
        read = {start: reading for start, _, reading in marks}
        for index, line in enumerate(made.lines):
            left = x + line.left
            self.stack(left, size, y, y + deep, [(y + size * step, size) for step in range(line.end - line.start)])
            beside = []
            for mark in made.annotations:
                if mark.line == index:
                    count = len(read.get(mark.start, words[mark.start:mark.end]))
                    each = (mark.height - mark.width) / max(count - 1, 1)
                    beside += [(y + mark.y + each * step, mark.width) for step in range(count)]
            if beside:
                self.stack(left + size, line.width - size, y, y + deep, beside)
        self.blocks.append((x, y, made.width, deep))
        return made

    def put(self, x: float, y: float, wide: float, tall: float, kind: str, order: float | None = None):
        """One piece of the forme, set with the block that is being set unless another place in the order is given."""
        self.pieces.append((len(self.blocks) if order is None else order, x, y, wide, tall, kind))

    def stack(self, x: float, wide: float, top: float, bottom: float, sorts: list):
        """One line of sorts down the page, and spaces of metal in what they leave of it."""
        place = top
        for start, tall in [*sorts, (bottom, 0)]:
            gap = start - place
            for part in range(ceil(gap / (3 * wide))) if gap > 0.1 else ():
                share = gap / ceil(gap / (3 * wide))
                self.put(x, place + part * share, wide, share, "space")
            if tall:
                self.put(x, start, wide, tall, "sort")
            place = start + tall

    def lines(self, x: float, y: float, wide: float, words: str, size: float = SMALL, leading: float = 17, **style) -> float:
        """Text across the page, letter by letter, with its spaces and quads. Answers where it ends."""
        made = layout(words, width=wide, font_size=size, line_height=f"{leading}px", **{"font_family": LATIN, "lang": "en", **style})
        self.printed.text(made, x, y + made.lines[0].baseline)
        for index, line in enumerate(made.lines):
            place = x
            for glyph in (glyph for glyph in made.glyphs if glyph.line == index):
                kind = "space" if words[glyph.character].isspace() else "sort"
                self.put(x + glyph.x, y + line.top, glyph.advance, leading, kind)
                place = x + glyph.x + glyph.advance
            rest = x + wide - place
            count = ceil(rest / (3 * leading)) if rest > 0.2 else 0
            for part in range(count):
                self.put(place + rest * part / count, y + line.top, rest / count, leading, "space")
        self.blocks.append((x, y, wide, leading * len(made.lines)))
        return y + leading * len(made.lines)

    def lock_up(self):
        """Fills what the settings leave of the page with leads and wooden furniture, always the largest piece that fits."""
        whole = LEFT, TOP, ACROSS * MODULE, DOWN * MODULE
        columns = np.unique([edge for x, _, wide, _ in [whole, *self.blocks] for edge in (x, x + wide)])
        rows = np.unique([edge for _, y, _, tall in [whole, *self.blocks] for edge in (y, y + tall)])
        free = np.ones((len(rows) - 1, len(columns) - 1), bool)
        for x, y, wide, tall in self.blocks:
            free[(rows[:-1] >= y - 0.01) & (rows[:-1] < y + tall - 0.01)] &= ~((columns[:-1] >= x - 0.01) & (columns[:-1] < x + wide - 0.01))
        while free.any():
            best = max(((columns[right] - columns[left]) * (rows[bottom] - rows[top]), top, bottom, left, right)
                       for top, left in np.argwhere(free) for bottom, right in reach(free, top, left))
            _, top, bottom, left, right = best
            free[top:bottom, left:right] = False
            for x, y, wide, tall, kind in cut(columns[left], rows[top], columns[right] - columns[left], rows[bottom] - rows[top]):
                # A piece goes in once everything it leans on stands.
                beside = [order for order, block in enumerate(self.blocks)
                          if block[0] - 1 < x + wide and x < block[0] + block[2] + 1 and block[1] - 1 < y + tall and y < block[1] + block[3] + 1]
                self.put(x, y, wide, tall, kind, max(beside, default=len(self.blocks)) + 0.5)

    def forme(self) -> Graphics:
        """Every piece as a colour that is no colour: how high it stands, what it is made of, and when it is set."""
        pen = Graphics(WIDTH, HEIGHT)
        pen.no_stroke()
        # Between the pieces there is nothing, and it is never set.
        pen.fill((0, 0.2, 1))
        pen.rect(0, 0, WIDTH, HEIGHT)
        chance = np.random.default_rng(4)
        high = dict(sort=0.80, space=0.56, lead=0.60, wood=0.66)
        for index, (_, x, y, wide, tall, kind) in enumerate(sorted(self.pieces, key=lambda piece: piece[0])):
            tone = chance.uniform(0.55, 0.98) if kind == "wood" else chance.uniform(0.02, 0.45)
            pen.fill((high[kind] + chance.uniform(-0.03, 0.03), tone, index / len(self.pieces)))
            pen.rect(x + 0.3, y + 0.3, wide - 0.6, tall - 0.6)
        return pen


def reach(free, top: int, left: int):
    """The largest free rectangles of a grid that have one corner here, each as its far row and column."""
    right = free.shape[1]
    for bottom in range(top, free.shape[0]):
        blocked = np.flatnonzero(~free[bottom, left:right])
        right = left + int(blocked[0]) if len(blocked) else right
        if right == left:
            return
        yield bottom + 1, right


def cut(x: float, y: float, wide: float, tall: float) -> list:
    """A rectangle of furniture, sawn into pieces no longer than a compositor has them."""
    long = max(wide, tall) > 200
    if long or min(wide, tall) > 48:
        if (wide > tall) == long:
            return cut(x, y, wide / 2, tall) + cut(x + wide / 2, y, wide / 2, tall)
        return cut(x, y, wide, tall / 2) + cut(x, y + tall / 2, wide, tall / 2)
    return [(x, y, wide, tall, "wood" if min(wide, tall) > 12 else "lead")]


class Pencil:
    """Lines drawn by hand on the sheet, and beside them when each is drawn, from 0 to 1."""

    def __init__(self):
        self.drawn, self.when = Graphics(WIDTH, HEIGHT), Graphics(WIDTH, HEIGHT)
        self.when.no_stroke()
        self.count = 0

    def line(self, path: Path, color: str, when: float, size: float = 1.7):
        self.count += 1
        brush.paint(self.drawn, path, replace(brush.pencil, size=size), color=color, pressure=0.8, seed=self.count)
        self.at(path.bounds(), when)

    def at(self, bounds, when: float):
        x, y, wide, tall = bounds
        self.when.fill((when, when, when))
        self.when.rect(x - 2, y - 2, wide + 4, tall + 4)

    def words(self, words: str, x: float, y: float, when: float, color: str = RED, size: float = 17, room: float | None = None) -> float:
        """Handwriting that starts at x, or in a room stands in the middle of it. Answers where it ends."""
        made = layout(words, width=room, font_family=HAND, font_size=size, font_weight=700, text_align="center" if room else "start")
        self.drawn.fill(color)
        self.drawn.text(made, x, y + made.lines[0].baseline)
        self.at((x, y, room or made.width, made.height), when)
        return y + made.height

    def bodies(self, x: float, y: float, made: TextLayout, deep: float, when: float):
        """The squares of a setting's base in blue, and in red the band its readings stand in."""
        for line in made.lines:
            left = x + line.left
            for step in range(round(deep / BASE)):
                self.line(Path.rect(left, y + step * BASE, BASE, BASE), BLUE, when, 1.3)
            if line.width > BASE:
                self.line(Path.rect(left + BASE, y, line.width - BASE, deep), RED, when + 0.04, 1.3)

    def units(self, x: float, y: float, made: TextLayout, one_each: bool, when: float):
        """A bracket down the outer edge of the band for each reading, as long as the characters it belongs to."""
        for mark in made.annotations:
            line = made.lines[mark.line]
            side = x + line.left + line.width
            rows = range(mark.start - line.start, mark.end - line.start)
            for first, last in [(row, row) for row in rows] if one_each else [(rows[0], rows[-1])]:
                top, foot = y + first * BASE + 3, y + (last + 1) * BASE - 3
                self.line(Path.polygon([(side - 5, top), (side, top), (side, foot), (side - 5, foot)], closed=False), RED, when, 2.4)

    def widths(self, x: float, y: float, made: TextLayout, when: float):
        """Under every column how wide it is, in points."""
        for line in made.lines:
            left, right = x + line.left, x + line.left + line.width
            self.line(Path.polygon([(left + 1, y + 5), (left + 1, y + 11), (right - 1, y + 11), (right - 1, y + 5)], closed=False),
                      RED if line.width > BASE else BLUE, when)
            self.words(points(line.width) + (" pt" if len(made.lines) == 1 else ""), left, y + 12, when,
                       RED if line.width > BASE else BLUE, room=line.width)


def reckoning(made: TextLayout, setting: Setting) -> str:
    """What the first reading of a setting and the room round it come to, in points: its kana, then what is between them."""
    mark, count = made.annotations[0], len(setting.read[0][1])
    base, kana = (mark.end - mark.start) * BASE, mark.width
    over = mark.y - (mark.start - made.lines[mark.line].start) * BASE
    if count == 1:
        parts = [points(part) for part in (over, kana, base - over - kana) if part]
    else:
        lengths = (count, kana), (count - 1, (mark.height - count * kana) / (count - 1)), (2, over)
        parts = [f"{times} × {points(length)}" for times, length in lengths if length]
    return " + ".join(parts) + ("\n" if setting.deep is None else " ") + f"= {points(base)}"


def page(align: str) -> tuple[Graphics, Graphics, Graphics, Graphics]:
    """The sheet for one way of standing a reading beside its base: print, forme, pencil and when the pencil is drawn."""
    sheet, pencil = Page(align), Pencil()
    right = LEFT + 24 * MODULE
    sheet.column(right, TOP, "ルビと傍点", HEAD, BASE, [("傍点", "ぼうてん")])
    for name, setting in SETTINGS.items():
        x, y, broken = LEFT + setting.across * MODULE, TOP + setting.down * MODULE, setting.deep is not None
        caption, wide = (y - 4 * MODULE, 10.5 * MODULE) if broken else (TOP, 5.75 * MODULE)
        below = sheet.lines(x, caption, wide, setting.japanese, 13, font_family=MINCHO, lang="ja")
        below = sheet.lines(x, below, wide, setting.english, 13, font_weight=700, letter_spacing=1.2)
        sheet.lines(x, below + 3, wide, setting.note)
        deep, left = (setting.deep, x) if broken else (len(setting.words), x + MODULE)
        made = sheet.column(left, y, setting.words, BASE, READING, setting.read, setting.stressed, deep)
        foot = y + deep * BASE
        pencil.bodies(left, y, made, deep * BASE, 0.4 if broken else (18 - setting.across) / 60)
        pencil.units(left, y, made, setting.stressed is not None, 0.5)
        pencil.widths(left, foot, made, 0.65)
        if name == "whole":
            pencil.words(reckoning(made, setting), x, foot + 30, 0.8, size=15)
            # The compound goes over entire, and the column before it is left short.
            for line in made.lines[:-1]:
                for row in range(line.end - line.start, deep):
                    across, down = left + line.left + 5, y + row * BASE + 5
                    pencil.line(Path.line(across, down, across + BASE - 10, down + BASE - 10), RED, 0.7, 2)
        elif setting.read and not broken:
            middle = left + made.width / 2 - 3 * MODULE
            below = pencil.words(reckoning(made, setting), middle, foot + 32, 0.8, size=15, room=6 * MODULE)
            if name == "mono":
                pencil.words(ALIGN[align], middle, below, 0.85, size=15, room=6 * MODULE)
    foot = TOP + 27.75 * MODULE
    foot = sheet.lines(right, foot, 6 * MODULE, "A READING IS PART OF THE TEXT", 14, 19, font_weight=700, letter_spacing=1.4)
    foot = sheet.lines(right, foot + 6, 6 * MODULE, "Readings reserve their own band before the text is broken into columns. "
                                             "The column pitch makes room once.")
    sheet.lines(LEFT, TOP + 42.3 * MODULE, 23 * MODULE, "Mono, group and jukugo choose the unit. "
                                                       "Readings have their own type size, independent of the base.")
    sheet.lock_up()
    kinds = [kind for *_, kind in sheet.pieces]
    for row, words in enumerate((f"{kinds.count('sort')} sorts", f"{kinds.count('space')} spaces",
                                 f"{kinds.count('wood') + kinds.count('lead')} furniture")):
        pencil.words(words, right, foot + 14 + 18 * row, 0.9, BLUE)
    return sheet.printed, sheet.forme(), pencil.drawn, pencil.when


def share(now: float, act: str) -> float:
    begins, ends = ACTS[act]
    return min(max((now - begins) / (ends - begins), 0), 1)


def smooth(amount: float) -> float:
    return amount * amount * (3 - 2 * amount)


@sketch(size=(WIDTH, HEIGHT), capture_at=17, pixel_ratio=2)
def ruby_kenten() -> Element:
    time = use_time()
    # Both rounds are drawn before the first begins, so that none waits for its sheet.
    pages = [page(align) for align in ALIGN]
    block = 2 * FOLD - LEFT - ACROSS * MODULE, TOP, 2 * FOLD - LEFT, TOP + DOWN * MODULE

    def workshop():
        turn, now = divmod(time(), ROUND)
        folded = smooth(share(now, "folding")) - smooth(share(now, "lifting"))
        away = smooth(share(now, "clearing")) if now > 1 else 1 - smooth(min(now / 0.6, 1))
        return shader(
            WORKSHOP, *pages[int(turn) % len(pages)],
            size=(WIDTH, HEIGHT), fold=FOLD, sheet=FOLD - 18, eye=2600, block=block,
            now=now, time=time(), setting=ACTS["setting"], clearing=ACTS["clearing"],
            roller=-60 + share(now, "inking") * (HEIGHT + 120), dabbed=float(now > ACTS["inking"][1] + 0.25),
            turn=folded * np.pi, slide=away * FOLD, rubbed=share(now, "rubbing"), pulled=float(now > ACTS["folding"][1]),
            pencil=0.6 * share(now, "laying") + 0.4 * share(now, "figuring"),
            paper=PAPER, ink=INK, sky="#dfe7ea")

    return box(background=computed(workshop), width=WIDTH, height=HEIGHT)
