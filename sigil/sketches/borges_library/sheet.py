"""The sheet of paper: what is set out on it in lead, what is lettered on it, and how paper takes ink.

The board says how many coats lie where, and of which pigment. ``SHOWN`` is the program that makes of those a washed drawing at
a moment of its making: each coat is a film that keeps back a part of the light, so coats multiply; a coat is led along its
floor by a brush with a bead of wet ink before it; it dries from its edge, where it leaves a rim of what it carried; and paper
that no coat reached is the light.
"""

from functools import cache
from math import atan2, cos, degrees, hypot, pi, radians, sin

import numpy as np

from sigil import Graphics, Path, paths

from .board import DEEPEST, HEIGHT, WIDTH
from .building import BOUNDS, COATS, PERSON, TREADS
from .hands import lettered
from .numbering import BOOKS, grouped

INKED, WASHED = 92, 232                                      # how far to the left the ink goes, and the wash
LEFT = 1276                                                  # where the lettering is aligned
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

    // The line that all comes to and nothing passes, from the one point to the other, and how far within it a place is.
    let edge_run = params.v2 - params.v1;
    let long = length(edge_run);
    let inward = vec2<f32>(-edge_run.y, edge_run.x) / long;
    let within = dot(p - params.v1, inward);
    let down_edge = dot(p - params.v1, edge_run) / (long * long);
    let at_edge = step(params.v1.y - 0.5, p.y) * step(0.0, down_edge) * step(down_edge, 1.0);
    let met = on_plane(p + inward * max(0.8 - within, 0.0) * step(-0.6, within));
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
    let told = pow(smoothstep(params.rooms.y * 0.14, params.rooms.y * 0.52, met.z), 1.6) * of_it;
    let spots = sample(input4, uv).b;
    let bare = mix(smoothstep(0.05, 0.9, laid.r), 1.0 - spots, told);
    laid.r = mix(laid.r, params.mean.x * (1.0 - spots), told);
    laid.g = mix(laid.g, clamp(storey, 0.0, 64.0), far);
    beside.g = mix(beside.g, laid.g, far);
    beside.r = mix(beside.r, laid.r, told);
    pigment = mix(pigment, params.mean.yzw * (1.0 - spots), told);

    // Where the brush was set down. Each floor was begun at a place of its own, and there a brush that is nearly dry leaves
    // streaks along its way.
    // Where they come close together no brush could begin each anew: there all begin at the well.
    let close = smoothstep(860.0, 1060.0, p.y);
    let first = params.washed + 0.05 * p.y + 0.54 * max(p.y - 640.0, 0.0) + 26.0 * (1.0 - close) * (chance(vec2<f32>(clamp(storey, 0.0, 40.0), 3.0)) - 0.5)
        + 34.0 * close;
    // At last it is led along an upright, down to the point that all of them run to.
    let last = params.v2.x - 0.406 * (params.v2.y - p.y);
    let begun = p.x - select(first, last, p.y > params.v2.y - 175.0) + (1.0 - close) * (11.0 * (noise(vec2<f32>(band * 0.10, along * 0.006)) - 0.5) + 5.0 * (noise(vec2<f32>(band * 0.45, 1.0)) - 0.5));
    // All that is upright runs to the point below, and each floor is left off along an upright of its own.
    let own = mix(chance(vec2<f32>(storey, 9.0)), 0.6 + 0.4 * noise(vec2<f32>(turn * 60.0, 1.0)), smoothstep(200.0, 330.0, met.z));
    let left_off = select(smoothstep(-2.5, 2.5, params.v2.y - p.y - (0.46 + 0.62 * own * own) * (params.v2.x - p.x)), 1.0, p.x > params.v2.x);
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
    let scant = 0.14 + 0.24 * (1.0 - smoothstep(8.0, 60.0, met.z)) * f32(inside);
    let local = min(room / 3.0, 1.0) * (1.0 - scant) + scant * step(0.5, params.coats.x);
    var takes = (light * grey + depth * brown) * settles;
    takes += local * settles * (pigment.r * vec3<f32>(0.34, 0.60, 0.98) + pigment.g * vec3<f32>(0.10, 0.25, 0.52));
    let blue = laid.b * (0.75 + 0.25 * laid.r) * settles;
    // Round a lamp there is one coat of its own, of thin yellow, that is led up to the globe.
    takes += sample(input4, uv).g * (1.0 - min(pigment.b, 1.0)) * step(0.5, params.coats.x) * settles * vec3<f32>(0.012, 0.090, 0.270);
    takes = takes * brushed + blue * vec3<f32>(1.08, 0.62, 0.24);
    let red = pigment.b * params.red * left_off * smoothstep(-1.0, 1.0, begun + 6.0) * (1.0 + 0.8 * (noise(p * vec2<f32>(0.05, 0.12)) - 0.5) + 0.5 * (0.5 - height));
    takes += red * vec3<f32>(0.11, 0.44, 0.37);
    // Against the line that is ruled at the edge the ground dries dark.
    takes += at_edge * min(params.coats.y * 2.0, 1.0) * (0.9 * exp(-pow((within - 0.8) / 1.4, 2.0)) + 0.35 * exp(-pow(within / 7.0, 2.0))) * step(-0.6, within);
    takes *= mix(1.0, smoothstep(-0.35, 0.35, within), at_edge * step(abs(within), 0.8));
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
    let edge_line = at_edge * smoothstep(0.80, 0.30, abs(within)) * step(down_edge, params.edge);
    color *= exp(-(ink + edge_line) * (2.2 + 0.5 * (0.5 - height)) * vec3<f32>(0.92, 0.98, 1.06));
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

    def lead(self, spots, lamps):
        """The setting out, in lead: level with the eye, down through its foot, to both points, and the line that joins them. The second
        measure of the drawing holds what of the ``lamps`` colours the paper round them, and the third ``spots``, pools of light so
        far off that each is no more than a point of bare paper."""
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
            pen.instances(Path.circle(0, 0, 1), spots[:, :2], scale=spots[:, 2], fill=np.column_stack([0 * spots[:, 3], 0 * spots[:, 3], spots[:, 3]]), blend_mode="plus-lighter")
        for far in np.linspace(1.6, 6.0, 12):                # a coat that is drawn out with water as it goes from the lamp
            pen.instances(Path.circle(0, 0, 1), lamps[:, :2], scale=lamps[:, 2] * far, fill=np.tile((0.0, 1 / 12, 0.0), (len(lamps), 1)), blend_mode="plus-lighter")
        pen.instances(Path.circle(0, 0, 1), lamps[:, :2], scale=lamps[:, 2], fill=np.zeros((len(lamps), 3)))  # the globe itself stays paper
        return pen

    def numbered(self, number, counted, room):
        """What is written on a sheet. In the first measure of the drawing is what belongs to the setting out, in the second what is lettered at the end."""
        of, pen = self.of, Graphics(WIDTH, HEIGHT)
        pen.clear("black")
        first, last = (1, 0, 0), (0, 1, 0)
        left = LEFT
        self.plan(pen, 1166, 665, 23.5)
        self.joins(pen, left + 62, 364)
        lettered(pen, "V1", self.v1[0] + 14, self.v1[1] + 16, 8, ink=first)
        lettered(pen, "V2", self.v2[0] + 16, self.v2[1] + 5, 8, ink=first)
        lettered(pen, "JORGE LUIS BORGES 1941", left, 411, 7.5, apart=.32, ink=last)
        lettered(pen, "LA BIBLIOTECA", left, 458, 33, 2.1, apart=.16, ink=last)
        lettered(pen, "DE BABEL", left, 505, 33, 2.1, apart=.16, ink=last)
        for index, words in enumerate(("UNA GALERÍA ES UNA MEDIDA.", "LA BÚSQUEDA NO TIENE TÉRMINO.")):
            lettered(pen, words, left, 529 + 14 * index, 8, apart=.26, ink=last)
        rooms, shelved, booked, people = counted
        for index, words in enumerate((f"{grouped(rooms)} ROOMS ARE DRAWN IN THIS CUT,", f"{shelved} OF THEM WITH SHELVES, {booked} WITH EVERY BOOK.",
                                       f"A FULL STAFF WOULD BE {grouped(rooms // 3)} PEOPLE.", f"{people} ARE IN SIGHT, AND ONE WHO WALKS.")):
            lettered(pen, words, left, 567 + 12.5 * index, 6.7, apart=.26, ink=last)
        lettered(pen, f"SHEET {number}", WIDTH - 94, 28, 8, apart=.32, align="right", ink=last)
        # The coats, tried on the edge of the sheet before they are laid. Of those for the light each has under it up to how many lux it
        # is for; of those for depth, how many floors down.
        light, depth = self.trials()
        for words, places, said in (("UNDER SO MANY LUX", light, [f"{bound:g}" for bound in reversed(BOUNDS)]), ("SO MANY FLOORS DOWN", depth, [str(floors) for _, _, floors in depth])):
            lettered(pen, words, places[0][0], places[0][1] - 5, 5.4, apart=.26, ink=last)
            for (x, y, _), each in zip(places, said, strict=True):
                lettered(pen, each, x + 9.5, y + 23, 5.4, align="center", ink=last)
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
        """Where the coats are tried: those of the light, of which each patch has one more, and those of the depth, by the floors over them."""
        return [(LEFT + 22 * index, 632, index + 1) for index in range(COATS)], [(LEFT + 188 + 22 * index, 632, floors) for index, floors in enumerate((1, 4, 12))]

    def joins(self, pen, x, y):
        """How rooms can be joined by two free sides, and what comes of it for whoever crosses each from one to the other: found by
        walking it, room after room, until he stands in the first again."""
        at, size = float(x), 7.6
        for turned in (120, 60, 0):                          # by so much does a room turn him whose free sides have none, one or two walls between
            place, heading, rooms = np.zeros(2), radians(-90.0), [np.zeros(2)]
            for _ in range(12):
                place = place + size * 3**0.5 * np.array([cos(heading), sin(heading)])
                heading += radians(turned)
                if np.linalg.norm(place) < 1e-6:
                    break
                rooms.append(place)
            closes = len(rooms) < 12
            rooms = np.array(rooms if closes else rooms[:4])
            if not closes:                                   # a row lies along the sheet
                rooms = rooms[:, ::-1] * (-1, 1)
            low = rooms.min(0)
            rooms = rooms - (low[0], (rooms.min(0)[1] + rooms.max(0)[1]) / 2) + (at + size, y - 24)
            corners = np.array([(cos(turn), sin(turn)) for turn in np.radians(np.arange(0, 360, 60) + (0 if closes else 30))]) * size * 0.93
            pen.no_fill()
            pen.stroke((1, 0, 0))
            pen.stroke_width(0.5)
            for room in rooms:
                pen.path(Path.polygon(room + corners))
            pen.stroke_width(0.9)
            pen.path(Path.polygon(rooms, closed=closes))
            pen.no_stroke()
            pen.fill((1, 0, 0))
            pen.circle(*rooms[0].tolist(), 1.7)
            words = f"BACK AFTER {len(rooms)}" if closes else "NEVER BACK"
            lettered(pen, words, at, y + 8, 5.4, apart=.26, ink=(1, 0, 0))
            at += 82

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
        lettered(pen, "CUT", x + wide + 18, level + 3, 6, ink=ink)
        for metre in (0, 5, 10):
            lettered(pen, f"{metre}" + " M" * (metre == 10), left + metre * unit, line - 8, 5.2, align="center" if metre < 10 else "left", ink=ink)
        for count in (1, 6):
            lettered(pen, f"{count}" + " LIBRARIANS" * (count == 6), left + count * PERSON * unit, line + 12, 5.2, align="center" if count == 1 else "left", ink=ink)
        with pen.state():
            pen.translate(down - 4, (level + eye[1]) / 2 + 8)
            pen.rotate(-pi / 2)
            lettered(pen, f"{view.eye[0] - of.cut:.2f} M", 0, 0, 6, align="center", ink=ink)
        lettered(pen, f"EYE, {degrees(view.dip):.0f}° DOWN", down - 12, eye[1] + 2, 6, align="right", ink=ink)
