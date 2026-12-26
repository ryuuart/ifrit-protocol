"""The sheet of paper: what is set out on it in lead, what is lettered on it, and how paper takes ink.

The board says how many coats lie where, and of which pigment. ``SHOWN`` is the program that makes of those a washed drawing at
a moment of its making: each coat is a film that keeps back a part of the light, so coats multiply; a coat is led along its
floor by a brush with a bead of wet ink before it; it dries from its edge, where it leaves a rim of what it carried; and paper
that no coat reached is the light.
"""

from functools import cache
from math import atan2, degrees, hypot, pi

import numpy as np

from sigil import Graphics, Path, paths

from .board import DEEPEST, HEIGHT, WIDTH
from .building import BOUNDS, COATS, PERSON, TREADS
from .hands import lettered
from .numbering import BOOKS, grouped

INKED, WASHED = 92, 232                                      # how far to the left the ink goes, and the wash
SIGHTS = (WASHED / 2, 640.0, 1060.0)                         # the uprights of the sheet to which the plan has a line of sight

NOISE = """
fn chance(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let u = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), fract(p));
    return mix(mix(chance(i), chance(i + vec2<f32>(1.0, 0.0)), u.x),
               mix(chance(i + vec2<f32>(0.0, 1.0)), chance(i + vec2<f32>(1.0, 1.0)), u.x), u.y);
}
"""

SHOWN = NOISE + """
// How high the paper stands: a felt of fibres pressed between blankets, with no ribs in it.
fn tooth(p: vec2<f32>) -> f32 { return 0.5 * noise(p * 0.62) + 0.3 * noise(p.yx * 1.25 + 40.0) + 0.2 * noise(p * 2.3); }

// Where the look through a place of the sheet meets the plane of the cut: how high, how far along the row, and how far away.
fn on_plane(p: vec2<f32>) -> vec3<f32> {
    let way = params.forward * params.lens.x + params.across * (p.x - params.lens.y) + params.upward * (params.lens.z - p.y);
    if (way.x > -1e-4) { return vec3<f32>(0.0, 0.0, 1e9); }
    let share = (params.cut - params.eye.x) / way.x;
    return vec3<f32>(params.eye.y + share * way.y, params.eye.z + share * way.z, share * length(way));
}

fn wash(uv: vec2<f32>) -> vec3<f32> { return sample(input1, uv).rgb * vec3<f32>(10.0, 64.0, 1.0); }

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let p = uv / unit;
    let height = tooth(p);
    let lit = tooth(p + vec2<f32>(0.7, 0.7)) - height;
    var color = params.paper.rgb * (1.0 - 0.045 * lit + 0.018 * (noise(p * 0.008) - 0.5));

    let met = on_plane(p);
    let inside = met.z < 1e8;
    let storey = ceil(-met.x / params.rooms.x);
    // The brush goes along the floors, so its own two measures are how far it is from the point they run to, and which way.
    let from_point = params.v1 - p;
    let along = length(from_point);
    let turn = atan2(-from_point.y, from_point.x);
    let band = turn * 900.0;

    var laid = wash(uv);
    var beside = vec3<f32>(0.0);
    for (var i = 0; i < 8; i++) {
        beside += wash(uv + vec2<f32>(cos(f32(i) * 0.7854), sin(f32(i) * 0.7854)) * unit * 1.5) / 8.0;
    }
    var pigment = sample(input0, uv).rgb;
    // Far off every floor has as many coats as there are floors over it, whatever is drawn there; and where a room is no more to
    // be told from the next the ground is what one comes to in all.
    let of_it = f32(inside) * step(met.x, params.rooms.x - 0.21) * step(1.0, laid.r + step(params.rooms.y * 0.17, met.z));
    let far = of_it * step(laid.g, 0.4) * step(params.rooms.z, met.z);
    let told = smoothstep(params.rooms.y * 0.17, params.rooms.y * 0.28, met.z) * of_it;
    let spots = sample(input4, uv).b;
    let bare = mix(smoothstep(0.05, 0.9, laid.r), 1.0 - spots, told);
    laid.r = mix(laid.r, params.mean.x * (1.0 - spots), told);
    laid.g = mix(laid.g, clamp(storey, 0.0, 64.0), far);
    beside.g = mix(beside.g, laid.g, far);
    beside.r = mix(beside.r, laid.r, told);
    pigment = mix(pigment, params.mean.yzw * (1.0 - spots), told);

    // Where the brush was set down. Each floor was begun at a place of its own, and there a brush that is nearly dry leaves
    // streaks along its way.
    // Where the floors come close together no brush could begin each anew: there all begin at the well.
    let close = smoothstep(860.0, 1060.0, p.y);
    let edge = params.washed + 0.05 * p.y + 0.54 * max(p.y - 640.0, 0.0) + 26.0 * (1.0 - close) * (chance(vec2<f32>(clamp(storey, 0.0, 40.0), 3.0)) - 0.5)
        + 34.0 * close * clamp((params.v2.y - p.y) / 100.0, 0.0, 1.0);
    let begun = p.x - edge + (1.0 - close) * (11.0 * (noise(vec2<f32>(band * 0.10, along * 0.006)) - 0.5) + 5.0 * (noise(vec2<f32>(band * 0.45, 1.0)) - 0.5));
    // All that is upright runs to the point below, and the drawing is left off along one upright.
    let left_off = select(smoothstep(-0.5, 0.5, params.v2.y - p.y - 0.62 * (params.v2.x - p.x)), 1.0, p.x > params.v2.x);
    let streak = step(0.60, noise(vec2<f32>(band * 0.85, along * 0.012))) * smoothstep(-26.0, -8.0, begun) * step(begun, 0.0) * smoothstep(0.35, 0.6, height + 0.012 * begun + 0.2) * (1.0 - close);
    let brushed = max(smoothstep(-0.6, 0.6, begun), 0.55 * streak) * left_off;

    // The coats of light: so many are dry, and one is on its way.
    let coat = floor(params.coats.x);
    let going = min(fract(params.coats.x) / 0.78, 1.0) * 1.42;
    let reach = select((going - 0.025 * min(storey, 14.0) - (1.0 - along / 1560.0)) * 1560.0, (going - 0.2) * 900.0 - (p.x - 1280.0) * 1.5, !inside);
    let wet = reach + 7.0 * noise(vec2<f32>(band * 0.12, coat)) + 3.0 * noise(vec2<f32>(band * 0.5, coat));
    let dry = coat + step(0.0, wet);
    let room = min(laid.r, dry);
    let gathers = exp(-pow(max(wet, 0.0) / 4.5, 2.0)) * step(0.0, wet) * step(coat + 0.5, laid.r) * step(params.coats.x, 6.999);

    // The coats of depth: one over all that lies under the first floor, one over all that lies under the second, and so on down;
    // each is led from its upper edge to the foot of the sheet, and the next is begun before it is there.
    var floors = laid.g;
    var pool = 0.0;
    if (params.coats.y <= 0.0) { floors = 0.0; } else if (params.coats.y < 1.0) {
        floors = 0.0;
        for (var j = 1; j <= i32(min(laid.g + 0.5, 64.0)); j++) {
            let front = params.floors[j].x + 2.3 * (params.coats.y - params.floors[j].y) + 0.004 * noise(vec2<f32>(along * 0.03, f32(j)));
            let past = (front - turn) * along;
            floors += step(0.0, past) * step(params.floors[j].y, params.coats.y);
            pool = max(pool, exp(-pow(past / 4.0, 2.0)) * step(0.0, past) * step(params.floors[j].y, params.coats.y));
        }
    }
    floors *= bare;

    let rim = clamp(room - min(beside.r, dry), 0.0, 1.0) + 0.6 * clamp(laid.g - beside.g, 0.0, 1.0) * step(0.5, floors) * step(0.5, params.coats.y)
        + 1.5 * exp(-pow((begun - 1.2) / 1.1, 2.0)) * step(0.5, room);
    // Ink that is ground fine settles in the hollows of the paper, and a coat pools a little where the board is not level.
    let settles = 1.0 + 0.50 * (0.5 - height) + 0.30 * (noise(vec2<f32>(band * 0.02, along * 0.009) + 7.0) - 0.5) + 0.22 * (noise(p * 0.045 + 3.0) - 0.5);
    // Each coat lifts a little of those under it, so that they come to a darkest and go no further.
    let light = 0.112 * room + 0.05 * rim + 0.13 * gathers;
    let depth = 2.2 * (1.0 - exp(-floors * 0.050)) + 0.10 * pool * bare;
    let grey = vec3<f32>(0.80, 0.92, 1.10);
    let brown = vec3<f32>(0.90, 0.97, 1.08);
    // A local colour is laid with the coats, so that what the lamps shine on has almost none.
    let local = min(room / 3.0, 1.0) * 0.86 + 0.14 * step(0.5, params.coats.x);
    var takes = (light * grey + depth * brown) * settles;
    takes += local * settles * (pigment.r * vec3<f32>(0.34, 0.60, 0.98) + pigment.g * vec3<f32>(0.10, 0.25, 0.52));
    let blue = laid.b * (0.75 + 0.25 * laid.r) * settles;
    takes = takes * brushed + blue * vec3<f32>(1.08, 0.62, 0.24);
    let red = pigment.b * params.red * left_off * smoothstep(-1.0, 1.0, begun + 6.0) * (1.0 + 0.8 * (noise(p * vec2<f32>(0.05, 0.12)) - 0.5) + 0.5 * (0.5 - height));
    takes += red * vec3<f32>(0.11, 0.44, 0.37);
    color *= exp(-takes);

    // The way that he took, as far as he has come: it is on the floor under the eye, so that how far along the row a place of it lies
    // is where the look meets that floor.
    let look = params.forward * params.lens.x + params.across * (p.x - params.lens.y) + params.upward * (params.lens.z - p.y);
    let gone = params.eye.z - look.z * params.eye.y / look.y;
    let way = sample(input3, uv).r * step(params.walked, gone) * step(look.y, 0.0);
    color *= exp(-way * (1.0 + 0.4 * (0.5 - height)) * vec3<f32>(0.24, 1.75, 1.75));

    // Lead catches on what stands up in the paper; ink goes into it.
    let marks = sample(input4, uv);
    color *= 1.0 - 0.50 * min(marks.r * 1.5, 1.0) * (0.45 + 0.9 * height) * step(p.x * params.lead.y + p.y * params.lead.z, params.lead.x);
    let ruled = step(met.z * (1.0 + 0.10 * noise(vec2<f32>(band * 0.2, 0.0))), params.ruled);
    let words = sample(input5, uv);
    let ink = (1.0 - sample(input2, uv).r) * ruled * left_off + words.r * step(p.x + 60.0 * p.y, params.lettered.x) + words.g * step(p.x + 60.0 * p.y, params.lettered.y);
    color *= exp(-ink * (2.2 + 0.5 * (0.5 - height)) * vec3<f32>(0.92, 0.98, 1.06));
    return vec4<f32>(color, 1.0);
}
"""


class Sheet:
    """What is on the paper but for the building: where the eye was set and what follows from it, the plan, the words."""

    def __init__(self, view, library):
        self.view, self.of = view, library
        self.v1, self.v2 = view.vanishing((0, 0, -1)), view.vanishing((0, -1, 0))
        self.numbered = cache(self.numbered)

    def level(self, y, z=2.2):
        """The line on which all that is so high in the plane of the cut lies: a place of it, and its slope to where it ends."""
        (x, down), _ = self.view.seen((self.of.cut, y, z))
        return float(x), float(down), float((self.v1[1] - down) / (self.v1[0] - x))

    def program(self, mean):
        """What the program is told of the eye and of the building, whatever the moment."""
        view, of = self.view, self.of
        fronts = [(0.0, 0.0)]
        for storey in range(1, DEEPEST + 1):
            slope = self.level(-(storey - 1) * of.storey - of.floor)[2]
            fronts.append((float(np.arctan(-slope)), 0.62 * (1 - np.exp(-(storey - 1) / 11))))
        return dict(paper="#f2ebd9", eye=tuple(view.eye.tolist()), across=tuple(view.across.tolist()), forward=tuple(view.forward.tolist()),
                    upward=tuple(view.upward.tolist()), lens=(view.focal, *view.axis), cut=of.cut, rooms=(of.storey, 700.0, 40.0),
                    v1=self.v1, v2=self.v2, washed=WASHED, floors=fronts, mean=mean)

    def lead(self, spots):
        """The setting out, in lead: level with the eye, down through its foot, to both points, and the line that joins them. The third
        measure of the drawing holds ``spots``, lamps and pools so far off that each is no more than a point of bare paper."""
        view, of, (x1, y1), (x2, y2) = self.view, self.of, self.v1, self.v2
        pen = Graphics(WIDTH, HEIGHT)
        pen.clear("black")
        pen.stroke_linecap("round")

        def line(ends, hard=0.5, width=0.7):
            pen.stroke((hard, 0, 0))
            pen.stroke_width(width)
            pen.line(*ends)

        line((0, y1, WIDTH, y1), 0.6)
        long = hypot(x2 - x1, y2 - y1)
        way = (x2 - x1) / long, (y2 - y1) / long
        line((x1 - way[0] * 90, y1 - way[1] * 90, x2 + way[0] * 60, y2 + way[1] * 60), 0.8, 0.9)
        line((x2, 0, x2, HEIGHT), 0.4)
        for storey in range(0, -14, -1):                     # each floor goes on past the sheet
            for up in (0, -of.floor):
                x, y, slope = self.level(storey * of.storey + up)
                line((0, y - slope * x, x + 160, y + slope * 160), 0.5)
        for z in (of.reach, of.at_cut, -of.at_cut, -of.reach):
            (x, y), _ = view.seen((of.cut, 0, z))
            line((x - (x2 - x) * 0.05, y - (y2 - y) * 0.05, x + (x2 - x) * 1.02, y + (y2 - y) * 1.02), 0.4)
        pen.no_fill()
        for x, y in (self.v1, self.v2):
            pen.stroke((0.8, 0, 0))
            pen.circle(x, y, 7)
        pen.no_stroke()
        if len(spots):
            pen.instances(Path.circle(0, 0, 1), spots[:, :2], scale=spots[:, 2], fill=np.tile((0.0, 0.0, 1.0), (len(spots), 1)), blend_mode="plus-lighter")
        return pen

    def numbered(self, number, counted, room):
        """What is written on a sheet. In the first measure of the drawing is what belongs to the setting out, in the second what is lettered at the end."""
        of, pen = self.of, Graphics(WIDTH, HEIGHT)
        pen.clear("black")
        first, last = (1, 0, 0), (0, 1, 0)
        self.plan(pen, 1166, 654, 23.5)
        lettered(pen, "V1", self.v1[0] + 14, self.v1[1] + 16, 8, ink=first)
        lettered(pen, "V2", self.v2[0] + 16, self.v2[1] + 5, 8, ink=first)
        left = 1262
        lettered(pen, "JORGE LUIS BORGES 1941", left, 420, 7.5, apart=.32, ink=last)
        lettered(pen, "LA BIBLIOTECA", left, 468, 33, 2.1, apart=.16, ink=last)
        lettered(pen, "DE BABEL", left, 515, 33, 2.1, apart=.16, ink=last)
        for index, words in enumerate(("UNA GALERÍA ES UNA MEDIDA.", "LA BÚSQUEDA NO TIENE TÉRMINO.")):
            lettered(pen, words, left, 541 + 14.5 * index, 8, apart=.26, ink=last)
        rooms, shelved, booked, people = counted
        for index, words in enumerate((f"OF THE ROOMS IN THIS CUT {grouped(rooms)} ARE DRAWN, {shelved} WITH SHELVES, {booked} WITH EVERY BOOK",
                                       f"ONCE THERE WAS A PERSON TO THREE ROOMS. {people} CAN BE SEEN, AND ONE WHO WALKS")):
            lettered(pen, words, left - 0, 578 + 12 * index, 5.0, apart=.27, ink=last)
        lettered(pen, f"SHEET {number}", WIDTH - 28, 28, 8, apart=.32, align="right", ink=last)
        # The coats, tried on the edge of the sheet before they are laid: the board has a trial of each, and here is up to how many lux it is for.
        for index, (x, y) in enumerate(self.trials()):
            if index:
                lettered(pen, f"{BOUNDS[COATS - index]:g}", x + 12.5, y + 26, 5.2, align="center", ink=last)
        x, y = self.trials()[0]
        lettered(pen, "LUX UNDER", x + 26, y + 26, 5.2, align="right", ink=last)
        lettered(pen, "ONE COAT MORE", self.trials()[0][0] - 8, y + 7, 5.2, align="right", apart=.27, ink=last)
        lettered(pen, "FOR EACH FLOOR DOWN", self.trials()[0][0] - 8, y + 16, 5.2, align="right", apart=.27, ink=last)
        # How deep each floor lies, in metres, where its line comes to the edge of the sheet.
        for storey in range(0, -9, -1):
            x, y, slope = self.level(storey * of.storey)
            at = y + slope * (22 - x)
            if 60 < at < HEIGHT - 20:
                with pen.state():
                    pen.translate(22, at - 5)
                    pen.rotate(atan2(slope, 1))
                    lettered(pen, f"{storey * of.storey:.2f}" if storey else "0.00", 0, 0, 7.5, ink=first)
        return pen

    @staticmethod
    def trials():
        return [(1330 + 29 * index, 608) for index in range(COATS + 1)]

    def plan(self, pen, x, y, unit):
        """The floor under the eye, from which the perspective was set out: the rooms, the plane, the eye and how far it sees, with a
        scale in metres on one side and in librarians on the other."""
        of, view, ink = self.of, self.view, (1, 0, 0)
        place = lambda across, along: (x + (3.4 - along) * unit, y + (across + 2.0) * unit)
        wide, high = 15.6 * unit, 4.0 * unit
        frame = Path.rect(x, y, wide, high)
        corners = np.array([(np.cos(turn), np.sin(turn)) for turn in np.radians(np.arange(0, 360, 60))])
        centres = [-of.pitch * n for n in range(-1, 4) if of.pitch * n < 14]
        parts = []
        for along in centres:
            parts.append(Path.polygon([place(a, b + along) for a, b in corners * of.side * 0.975]))
            for left, top, long, deep in ((-of.door, along - of.reach + 0.2, of.hall + 0.4, 2 * of.door), (-1.7, along - of.reach - 0.06, of.closet, 1.32),
                                          (of.door - 0.1, along + of.end + of.closet + 0.06, of.closet, 0.8)):
                parts.append(Path.rect(*place(left, top), long * unit, deep * unit))
            parts.append(Path.circle(*place(of.shaft[0], along + of.shaft[1]), of.stair * unit))
        free = paths.intersect(paths.union(*parts), frame)
        pen.no_stroke()
        pen.fill((0.13, 0, 0))
        pen.path(paths.subtract(frame, free))
        pen.no_fill()
        pen.stroke(ink)
        pen.stroke_width(0.75)
        pen.path(free)
        with pen.layer(clip=frame):
            for along in centres:
                pen.stroke_width(0.4)
                pen.path(Path.polygon([place(a, b + along) for a, b in corners * of.rim]))
                for turn in np.radians([120, 60, 300, 240]):
                    facing, way = np.array([np.sin(turn), np.cos(turn)]), np.array([np.cos(turn), -np.sin(turn)])
                    spots = -facing * (of.reach - 0.05) + ((np.arange(BOOKS) + .5) * of.run / BOOKS - of.run / 2)[:, None] * way + (0, along)
                    pen.stroke_width(0.3)
                    pen.lines(np.hstack([[place(*spot) for spot in spots], [place(*(spot + facing * of.page[0])) for spot in spots]]))
                middle = place(of.shaft[0], along + of.shaft[1])
                pen.lines([(*middle, middle[0] + of.stair * unit * np.cos(a), middle[1] + of.stair * unit * np.sin(a)) for a in np.arange(TREADS) * 2 * pi / TREADS])
        level, eye = y + (of.cut + 2.0) * unit, place(view.eye[0], view.eye[2])
        pen.stroke_width(0.8)
        pen.stroke_dasharray((11, 3, 2, 3))
        pen.line(x - 14, level, x + wide + 14, level)
        pen.stroke_dasharray(None)
        pen.stroke_width(0.35)
        for column in SIGHTS:                                # through the level of the eye, to three uprights of the sheet
            way = view.forward * view.focal + view.across * (column - view.axis[0]) + view.upward * (view.axis[1] - self.v1[1])
            run = min((view.eye[0] + 1.6) / -way[0], (view.eye[2] + 12.2) / -way[2])
            pen.line(*eye, *place(view.eye[0] + way[0] * run, view.eye[2] + way[2] * run))
        down = eye[0] - 26
        pen.stroke_width(0.4)
        pen.lines([(down, level, down, eye[1]), (down - 3, level + 3, down + 3, level - 3), (down - 3, eye[1] + 3, down + 3, eye[1] - 3), (down - 5, eye[1], eye[0] - 5, eye[1])])
        # The scale: metres over the line, and under it librarians, of whom each is as long as he is tall.
        left, line = x + 5.0 * unit, y + high + 34
        ends = [(left, line, left + 10.2 * unit, line)] + [(left + metre * unit, line, left + metre * unit, line - (5 if metre % 5 == 0 else 3)) for metre in range(11)]
        pen.lines(ends + [(left + count * PERSON * unit, line, left + count * PERSON * unit, line + 4) for count in range(7)])
        pen.no_stroke()
        pen.fill(ink)
        pen.circle(*eye, 2.2)
        lettered(pen, "EYE", eye[0] + 7, eye[1] + 3, 6, ink=ink)
        lettered(pen, "CUT", x + wide + 18, level + 3, 6, ink=ink)
        for metre in (0, 5, 10):
            lettered(pen, f"{metre}" + " M" * (metre == 10), left + metre * unit, line - 8, 5.2, align="center" if metre < 10 else "left", ink=ink)
        for count in (1, 6):
            lettered(pen, f"{count}" + " LIBRARIANS" * (count == 6), left + count * PERSON * unit, line + 12, 5.2, align="center" if count == 1 else "left", ink=ink)
        with pen.state():
            pen.translate(down - 4, (level + eye[1]) / 2)
            pen.rotate(-pi / 2)
            lettered(pen, f"{view.eye[0] - of.cut:.2f} M", 0, 0, 6, align="center", ink=ink)
        lettered(pen, f"{degrees(view.dip):.0f}° DOWN", eye[0] + 7, eye[1] + 13, 6, ink=ink)
