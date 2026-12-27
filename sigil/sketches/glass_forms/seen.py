"""What an eye sees through a body of glass, told to a material as a drawing of its own light.

The library's glass bends light once, where it goes in, and shows what the finished frame has at the place to which that leads. Two
things are in the way of more. Real glass bends light again at each surface that it comes to. And a frame has at each place only what is
nearest there, which need not be what the light would come to, and nothing past its edge.

So the light that reaches each point of a body is followed to its end, for red, green and blue apart where the glass parts them, and
the end is written down: where on the page, or where on the table, or how bright a thing that lets nothing through. That is a table of
places, an image. A program reads the page itself at those places, in every frame, so whatever is on the page goes on moving. What
it finds is the light that comes out of the glass there, and is told so, as ``emissive_texture``. What the surface mirrors is
the library's own, by the ``ior``.

It holds for the eye that it was followed for.
"""

from math import radians, tan
from typing import NamedTuple

import numpy as np

from sigil import Image
from sigil.compositor import shader
from sigil.signals import computed
from sigil.world import Material, Mesh, material, texture

from .light import Cell, Followed, Standing, follow, glass_of, moved, onward

MOST = 4.0                                      # how bright a lamp can be written down, where white paper is 1
LONGEST = 8.0                                   # and how long a way


class View(NamedTuple):
    """An eye, what it looks at, and how much it takes in: an angle from the bottom to the top, or with no perspective a height."""

    eye: tuple[float, float, float]
    target: tuple[float, float, float] = (0, 0, 0)
    fov: float = 0                              # degrees
    height: float = 0
    aspect: float = 1

    def ways(self) -> np.ndarray:
        """To the right, up and ahead."""
        ahead = np.subtract(self.target, self.eye).astype(float)
        ahead /= np.linalg.norm(ahead)
        right = np.cross(ahead, (0, 1, 0))
        right /= np.linalg.norm(right)
        return np.stack([right, np.cross(right, ahead), ahead])

    def place(self, points) -> np.ndarray:
        """Where in the frame points are seen: across and up it, each from -1 to 1, and how far ahead they are."""
        across, up, ahead = ((np.asarray(points, float) - self.eye) @ self.ways().T).T
        half = tan(radians(self.fov) / 2) * ahead if self.fov else np.full(len(across), self.height / 2)
        return np.stack([across / half / self.aspect, up / half, ahead], 1)

    def rays(self, across, up):
        """The rays that end at places of the frame, each from its start and the way it goes."""
        right, above, ahead = self.ways()
        across, up = np.ravel(across)[:, None] * self.aspect, np.ravel(up)[:, None]
        if self.fov:
            opening = tan(radians(self.fov) / 2)
            way = ahead + opening * (across * right + up * above)
            return np.tile(np.asarray(self.eye, float), (len(way), 1)), way / np.linalg.norm(way, axis=1, keepdims=True)
        start = np.asarray(self.eye, float) + self.height / 2 * (across * right + up * above)
        return start, np.tile(ahead, (len(start), 1))


class Sheet(NamedTuple):
    """Something flat that light can end on, and that can be read: its middle, and how wide and how high it is."""

    middle: tuple[float, float, float]
    wide: float
    high: float


class Around(NamedTuple):
    """What light comes to that has left the glass."""

    room: np.ndarray                            # a panorama, linear light, white at 1
    page: Sheet                                 # stands upright
    table: Sheet | None = None                  # lies flat, its top at the back
    others: tuple[Standing, ...] = ()           # whatever else stands there, glass or not

    def from_afar(self, way) -> np.ndarray:
        """The light of the room that comes from each way."""
        high, wide, _ = self.room.shape
        turn = 0.5 + np.arctan2(way[:, 0], -way[:, 2]) / (2 * np.pi)
        down = np.arccos(np.clip(way[:, 1], -1, 1)) / np.pi
        return self.room[np.minimum((down * high).astype(int), high - 1), (turn * wide).astype(int) % wide]


def encoded(light) -> np.ndarray:
    """Light as a display's numbers, from 0 to 1."""
    light = np.clip(light, 0, 1)
    return np.where(light <= 0.0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - 0.055)


def pixels(colors) -> Image:
    """An array of colours, each part from 0 to 1, as an image."""
    high, wide, _ = colors.shape
    data = np.full((high, wide, 4), 255, np.uint8)
    data[..., :3] = np.round(np.clip(colors, 0, 1) * 255)
    return Image.from_rgba8(wide, high, data.tobytes())


def spread(values, known):
    """What is not known taken from beside it, so that the edge of a body is not that of its drawing."""
    values, known = values.copy(), known.copy()
    for _ in range(4):
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            beside, there = np.roll(values, step, axis), np.roll(known, step, axis) & ~known
            values[there] = beside[there]
            known |= there
    return values


def seen_from(view: View, mesh: Mesh, place) -> tuple[Mesh, np.ndarray]:
    """The side of a mesh that an eye sees, wearing a drawing as the frame shows it, and the part of the frame that it takes up."""
    points, normals, _, corners = mesh.measures
    points, normals, corners = np.array(points), np.array(normals), np.reshape(corners, (-1, 3))
    if view.fov and len(corners) < 2000:
        points, normals, corners = finer(points, normals, corners, 3)
    stands = points + place
    a, b, c = (stands[corners[:, each]] for each in range(3))
    look = np.tile(view.ways()[2], (len(a), 1)) if not view.fov else (a + b + c) / 3 - view.eye
    kept = corners[(np.cross(b - a, c - a) * look).sum(1) < 0]
    used, corners = np.unique(kept, return_inverse=True)
    seen = view.place(stands[used])[:, :2]
    low, high = seen.min(0), seen.max(0)
    low, high = low - 0.01 * (high - low), high + 0.01 * (high - low)
    where = (seen - low) / (high - low)
    drawn = np.stack([where[:, 0], 1 - where[:, 1]], 1)
    return Mesh.triangles(points[used].tolist(), corners.ravel().tolist(), normals[used].tolist(), drawn.tolist()), np.stack([low, high])


def finer(points, normals, corners, times: int):
    """Each triangle cut in four, and each of those again. A drawing is laid straight across a triangle, which is not how an eye sees it."""
    for _ in range(times):
        a, b, c = corners.T
        sides = np.sort(np.concatenate([corners[:, [0, 1]], corners[:, [1, 2]], corners[:, [2, 0]]]), axis=1)
        ends, which = np.unique(sides, axis=0, return_inverse=True)
        ab, bc, ca = (which.reshape(3, -1) + len(points))
        points = np.concatenate([points, points[ends].mean(1)])
        normals = np.concatenate([normals, normals[ends].mean(1)])
        corners = np.concatenate([np.stack(each, 1) for each in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return points, normals / np.linalg.norm(normals, axis=1, keepdims=True), corners


READ = """
fn byte(part: f32) -> f32 { return round(part * 255.0); }

fn told(layer: i32, look: vec2<i32>) -> vec3<f32> {
    let size = vec2<i32>(params.looks);
    let inside = clamp(look, vec2<i32>(0), size - 1);
    return textureLoad(input0, vec2<i32>(inside.x, inside.y + layer * size.y), 0).rgb;
}

struct End { at: vec2<f32>, kind: f32, far: f32 }

fn ending(slot: i32, look: vec2<i32>) -> End {
    let across = told(2 * slot, look);
    let down = told(2 * slot + 1, look);
    return End(vec2<f32>(byte(across.x) * 256.0 + byte(across.y), byte(down.x) * 256.0 + byte(down.y)) / 65535.0, byte(across.z), down.z);
}

fn light(shown: vec3<f32>) -> vec3<f32> {
    return select(pow((shown + 0.055) / 1.055, vec3<f32>(2.4)), shown / 12.92, shown <= vec3<f32>(0.04045));
}

fn shown(light: vec3<f32>) -> vec3<f32> {
    let held = clamp(light, vec3<f32>(0.0), vec3<f32>(1.0));
    return select(1.055 * pow(held, vec3<f32>(1.0 / 2.4)) - 0.055, held * 12.92, held <= vec3<f32>(0.0031308));
}

fn read(kind: f32, at: vec2<f32>) -> vec3<f32> {
    if (kind == 1.0) { return light(sample(input1, at + params.by).rgb); }
    return light(sample(input2, at).rgb);
}

// How far the end moves from one look to the next. Where that is a leap, there is an edge between them and nothing to go along.
fn step_to(here: End, there: End) -> vec2<f32> {
    let by = there.at - here.at;
    return select(vec2<f32>(0.0), by, there.kind == here.kind && dot(by, by) < 0.0036);
}

fn seen(look: vec2<i32>, number: i32, count: i32) -> vec3<f32> {
    let split = params.colors > 1.5;
    let slots = select(vec3<i32>(0), vec3<i32>(1, 0, 2), split);
    let last = select(2, 6, split);
    let kept = pow(params.kept, vec3<f32>(told(last + 2, look).r * params.longest));
    let left = pow(told(last, look), vec3<f32>(2.0)) * kept;
    let room = pow(told(last + 1, look), vec3<f32>(2.0)) * params.most * kept;
    var sum = vec3<f32>(0.0);
    for (var channel = 0; channel < 3; channel++) {
        let slot = slots[channel];
        let end = ending(slot, look);
        if (end.kind == 0.0) { sum[channel] = room[channel]; continue; }
        let right = step_to(end, ending(slot, look + vec2<i32>(1, 0)));
        let below = step_to(end, ending(slot, look + vec2<i32>(0, 1)));
        var part = 0.0;
        for (var tap = 0; tap < 4; tap++) {
            var at = end.at + right * (f32(tap % 2) - 0.5) * 0.5 + below * (f32(tap / 2) - 0.5) * 0.5;
            if (split) {
                // A third of all colours is one of the three: the places between two that were followed are the colours between them.
                let along = (f32(number * 4 + tap) + 0.5) / f32(count * 4) / 3.0;
                let toward = select(along, 1.0 / 6.0 - along, channel == 1) * 2.0;
                let other = ending(select(0, select(1, 2, toward < 0.0), channel == 1), look);
                if (other.kind == end.kind) { at += (other.at - end.at) * abs(toward); }
            }
            part += read(end.kind, at)[channel];
        }
        sum[channel] = part / 4.0 * left[channel] + room[channel];
    }
    return sum;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let each = params.looks / frame.resolution;
    let corner = floor(uv * frame.resolution) * each;
    var sum = vec3<f32>(0.0);
    if (params.rough > 0.0) {
        // Rough glass sends light on every way at once, so what is behind it is the less sharp the farther off it is.
        let turn = 6.2832 * chance(floor(uv * frame.resolution));
        for (var tap = 0; tap < 64; tap++) {
            let out = sqrt((f32(tap) + 0.5) / 64.0);
            let way = out * vec2<f32>(cos(f32(tap) * 2.39996 + turn), sin(f32(tap) * 2.39996 + turn));
            let look = vec2<i32>(corner + way.yx * params.rough * 0.05 * params.looks);
            let end = ending(0, look);
            let last = select(2, 6, params.colors > 1.5);
            let kept = pow(params.kept, vec3<f32>(told(last + 2, look).r * params.longest));
            sum += pow(told(last + 1, look), vec3<f32>(2.0)) * params.most * kept;
            if (end.kind > 0.0) {
                let at = end.at + way * params.rough * end.far * params.longest / params.page;
                sum += read(end.kind, at) * pow(told(last, look), vec3<f32>(2.0)) * kept;
            }
        }
        return vec4<f32>(shown(sum / 64.0), 1.0);
    }
    let wide = max(1, i32(round(each.x)));
    for (var look = 0; look < wide * wide; look++) {
        sum += seen(vec2<i32>(corner + 0.5) + vec2<i32>(look % wide, look / wide), look, wide * wide);
    }
    return vec4<f32>(shown(sum / f32(wide * wide)), 1.0);
}
"""


class Seen(NamedTuple):
    """A body as one eye sees it, whatever its glass is coloured and whatever is on the page."""

    mesh: Mesh
    looks: Image                                # where each look ends, and what is left of it
    size: tuple[int, int]                       # how many looks there are
    fine: int                                   # and how many of them, across and down, go to a pixel
    colors: int
    page: tuple[float, float]
    index: float

    def worn(self, page, table=None, kept=(1, 1, 1), rough: float = 0, by=(0, 0), **said) -> Material:
        """The material that shows it before a page, of a glass that leaves so much of red, green and blue after one unit.

        ``rough`` is how far to a side a rough surface sends light, as a part of how far it goes. ``by`` is how far a body has gone from
        where it was followed, as a part of the page, and may be a computed.
        """
        def through(by):
            return texture(shader(READ, self.looks, page, page if table is None else table, looks=self.size, colors=self.colors, rough=rough,
                                  kept=tuple(np.maximum(kept, 1e-4)), page=self.page, most=MOST, longest=LONGEST, by=by),
                           *(side / self.fine for side in self.size))
        shown = computed(lambda: through(by())) if callable(by) else through(by)
        return material(**{"color": "black", "roughness": min(1, 2 * rough), "ior": self.index, "emissive_texture": shown, **said})


def look(view: View, around: Around, mesh: Mesh, cells: list[Cell], place=(0, 0, 0), dots: float = 760, *, fine: int = 2, colors: int = 1,
         lit=None) -> Seen:
    """A body that stands at a place as an eye sees it, its light followed to the end.

    ``dots`` is how many pixels go to the height of the frame, and ``fine`` how many looks go to each, across and down. With three
    ``colors`` red and blue are followed apart from green. ``lit`` is given what came of the looks and answers with light that
    shows in the glass itself.
    """
    place = np.asarray(place, float)
    shown, ((left, low), (right, high)) = seen_from(view, mesh, place)
    wide, tall = (fine * max(4, round(size)) for size in ((right - left) / 2 * dots * view.aspect, (high - low) / 2 * dots))
    across, up = np.meshgrid(left + (right - left) * (np.arange(wide) + 0.5) / wide, high - (high - low) * (np.arange(tall) + 0.5) / tall)
    start, ways = view.rays(across, up)
    standing = moved(cells, place)
    layers, lamps = [], np.zeros((len(start), 3))
    for number, bluer in enumerate((0, -0.5, 0.5)[:colors]):
        own = follow(start, ways, standing, bluer)
        found = onward(own, around.others, bluer)
        ends, light, known = ended(around, found)
        layers += [spread(each.reshape(tall, wide, 3), known.reshape(tall, wide)) for each in ends]
        channels = slice(None) if number == 0 else 0 if number == 1 else 2
        lamps[:, channels] = light[:, channels]
        if number == 0:
            first, kept, long, met = own, found.kept, own.long, known
    if lit:
        lamps = lamps + lit(first)
    for values in (np.sqrt(kept), np.sqrt(np.clip(lamps / MOST, 0, 1)), np.repeat(long[:, None] / LONGEST, 3, 1)):
        layers.append(spread(np.round(np.clip(values, 0, 1) * 255).reshape(tall, wide, 3), met.reshape(tall, wide)))
    page = around.page.wide, around.page.high
    return Seen(shown, pixels(np.concatenate(layers) / 255), (wide, tall), fine, colors, page, glass_of(cells).stuff.index)


SUNLIT = np.array([-0.35, 0.8, 0.45]) / np.linalg.norm([-0.35, 0.8, 0.45])       # where most of the light on a dull thing comes from


def ended(around: Around, found: Followed):
    """Where each look comes to its end, as two rows of bytes, how bright it is there if that is not on a sheet, and which met the glass."""
    at, way = found.at, found.way
    sheets = [(around.page, 2, (0, 1))] + ([(around.table, 1, (0, 2))] if around.table else [])
    far, kind, where = np.full(len(at), np.inf), np.zeros(len(at), int), np.zeros((len(at), 2))
    for number, (sheet, axis, flat) in enumerate(sheets, 1):
        toward = np.minimum(way[:, axis], -1e-6)
        reach = np.where(way[:, axis] < -1e-6, (sheet.middle[axis] - at[:, axis]) / toward, np.inf)
        reach = np.where(np.isfinite(reach) & (reach > -1e-6), reach, 1e6)
        places = at + reach[:, None] * way
        across = (places[:, flat[0]] - sheet.middle[flat[0]]) / sheet.wide + 0.5
        down = 0.5 + (places[:, flat[1]] - sheet.middle[flat[1]]) / sheet.high * (-1 if axis == 2 else 1)
        on = (reach < far) & (reach < 1e5) & (across >= 0) & (across <= 1) & (down >= 0) & (down <= 1) & ~found.ended
        far, kind = np.where(on, reach, far), np.where(on, number, kind)
        where[on] = np.stack([across, down], 1)[on]
    from_things = found.painted * (0.3 + 0.7 * np.maximum(found.struck @ SUNLIT, 0))[:, None]
    light = np.where(found.ended[:, None], from_things, np.where((kind == 0)[:, None], around.from_afar(way), 0)) * found.kept
    whole = np.round(where * 65535).astype(int)
    low = np.clip(np.where(kind > 0, far, 0) / LONGEST, 0, 1) * 255
    return ((np.stack([whole[:, 0] // 256, whole[:, 0] % 256, kind], 1), np.stack([whole[:, 1] // 256, whole[:, 1] % 256, np.round(low)], 1)),
            light, found.met)
