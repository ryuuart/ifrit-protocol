"""What is seen through a flat rectangle: a mirror's, by an eye put behind it, or a window's, by the one spot it is made for.

An eye over a mirror sees in each point of it what a second eye, as far
behind the mirror, would see through that point if the mirror were a hole.
So the room is looked at once from there, and each point of the rectangle is
told the place in that picture where the second eye has it. The two places go
over into one another by nine numbers, since both are flat.
"""

from math import atan2, degrees, hypot, radians, sin, tan
from typing import NamedTuple

import numpy as np

from sigil.compositor import shader


class View(NamedTuple):
    """An eye, what it is turned to, and the angle from the bottom of its picture to the top, in radians."""

    eye: tuple[float, float, float]
    target: tuple[float, float, float]
    fov: float

    def below(self, height: float) -> "View":
        """The eye that a level mirror at a height puts under it."""
        return self._replace(eye=(self.eye[0], 2 * height - self.eye[1], self.eye[2]),
                             target=(self.target[0], 2 * height - self.target[1], self.target[2]))


class Sheet(NamedTuple):
    """A flat rectangle in space: its top left corner as it is worn, and its two sides from there."""

    corner: tuple[float, float, float]
    along: tuple[float, float, float]
    down: tuple[float, float, float]


def homography(view: View, aspect: float, sheet: Sheet) -> np.ndarray:
    """Three rows that take a place on the sheet, from 0 to 1 both ways and a 1, to its place in what the eye sees."""
    eye, corner = np.array(view.eye, float), np.array(sheet.corner, float)
    ahead = np.array(view.target, float) - eye
    ahead /= np.linalg.norm(ahead)
    right = np.cross(ahead, (0, 1, 0))
    right /= np.linalg.norm(right)
    up, half = np.cross(right, ahead), tan(view.fov / 2)
    rows = np.array([0.5 * ahead + 0.5 * right / (half * aspect), 0.5 * ahead - 0.5 * up / half, ahead])
    rows = rows @ np.array([sheet.along, sheet.down, corner - eye], float).T
    return rows / np.abs(rows).max()


THROUGH = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let place = vec3(uv, 1.0);
    let seen = vec3(dot(params.rows[0].xyz, place), dot(params.rows[1].xyz, place), dot(params.rows[2].xyz, place));
    let at = seen.xy / seen.z;
    let ground = params.corner.xyz + uv.x * params.along.xyz + uv.y * params.down.xyz;
    let level = abs(dot(normalize(params.eye.xyz - ground), normalize(cross(params.along.xyz, params.down.xyz))));
    let share = mix(params.share, 0.04 + 0.96 * pow(1.0 - level, 5.0), params.lacquer);
    let looks = select(1, 40, params.rough > 0.0);
    var light = vec3(0.0);
    for (var look = 0; look < looks; look++) {
        let turn = f32(look) * 2.3999632;
        let off = params.rough * sqrt((f32(look) + 0.5) / 40.0) * vec2(cos(turn), 2.0 * sin(turn));
        light += pow(sample(input0, clamp(at + off, vec2(0.001), vec2(0.999))).rgb, vec3(2.2));
    }
    return vec4(pow(light / f32(looks) * share, vec3(1.0 / 2.2)), 1.0);
}
"""


def through(picture, view: View, sheet: Sheet, *, share: float | None = 1.0, rough: float = 0.0):
    """What a sheet shows of the picture that an eye behind it has: a share of its light, or with ``None`` what lacquer gives back.

    Lacquer gives back 4% of what it is looked at steeply, and more and more
    of it toward the edge of what can be seen. The light is counted as light
    and not as the numbers of its colour. ``rough`` spreads it, by a share of
    the picture.
    """
    rows = homography(view, picture.width / picture.height, sheet)
    return shader(THROUGH, picture, rows=[tuple(map(float, row)) for row in rows],
                  corner=(*sheet.corner, 0), along=(*sheet.along, 0), down=(*sheet.down, 0), eye=(*view.eye, 0),
                  share=1.0 if share is None else share, lacquer=1.0 if share is None else 0.0, rough=rough)


def lacquer(degrees_over: float) -> float:
    """The share of the light that lacquer gives back to an eye so many degrees over it."""
    return 0.04 + 0.96 * (1 - sin(radians(degrees_over))) ** 5


def over(eye, point) -> float:
    """How many degrees an eye stands over a point of a level surface."""
    return degrees(atan2(eye[1] - point[1], hypot(eye[0] - point[0], eye[2] - point[2])))
