"""The one room that everything on the sheet mirrors.

A panel is said as `sigil.kit.studio` has it: how far round to the right of
the viewer and how far up it stands, how far off, how wide and how high, its
colour, and how many lux it brings. Change one and every highlight on the
sheet moves, in chrome, in resin and in glass.
"""

from math import asin, atan2, cos, sin

from sigil.color import rgba
from sigil.kit import LightPanel

WHITE = 2600.0                                  # candela per square metre that white stands for; more is brighter than white


def paned(panel: LightPanel, across: int = 2, down: int = 3, bar: float = 0.08) -> list[LightPanel]:
    """A window as its panes, the lowest at the left first, with a bar between them that is a share of a pane."""
    width, height = panel.width / across, panel.height / down
    toward = (sin(panel.azimuth) * cos(panel.elevation), sin(panel.elevation), cos(panel.azimuth) * cos(panel.elevation))
    level = (cos(panel.azimuth), 0.0, -sin(panel.azimuth))
    up = (-sin(panel.azimuth) * sin(panel.elevation), cos(panel.elevation), -cos(panel.azimuth) * sin(panel.elevation))
    panes = []
    for row in range(down):
        for column in range(across):
            right, over = (column - (across - 1) / 2) * width, (row - (down - 1) / 2) * height
            x, y, z = (panel.distance * a + right * b + over * c for a, b, c in zip(toward, level, up))
            away = (x * x + y * y + z * z) ** 0.5
            panes.append(LightPanel(atan2(x, z), asin(y / away), away, width * (1 - bar), height * (1 - bar), panel.color,
                                    panel.illuminance / across / down, panel.shadows))
    return panes


WINDOW = LightPanel("-34deg", "42deg", 6, 2.7, 4.3, "#fffaf0", 5200, shadows=True)
ROOM = {
    **{f"Window {place}": pane for place, pane in enumerate(paned(WINDOW), 1)},
    "Strip": LightPanel("64deg", "14deg", 6, 0.55, 5.4, "#e9f0ff", 900),
    "Bank": LightPanel("180deg", "72deg", 6, 12, 1.0, "#ffffff", 1600),
    "Lamp": LightPanel("43deg", "6deg", 6, 0.9, 0.42, "#ffb070", 120),
    "Sill": LightPanel("8deg", "-34deg", 6, 9, 0.5, "#fff1dc", 300),
}
# From straight up to the horizon, from there down over the floor, and at the feet of whoever looks, their own shadow.
CEILING, FAR_WALL, UNDER_HORIZON, FLOOR, UNDERFOOT = "#59626e", "#e9ecef", "#0b0b0d", "#b3a48f", "#2a2622"
TOWARD_WINDOW = WINDOW.direction


def tilted_to(direction, turn: float = 0.0) -> tuple[float, float]:
    """How far a surface leans, across the page and down it, where it mirrors what lies in a direction of the room."""
    x, y, z = direction
    x, z = x * cos(turn) + z * sin(turn), z * cos(turn) - x * sin(turn)
    return x / (z + 1), -y / (z + 1)


def bright(panel: LightPanel) -> tuple[float, float, float]:
    """How bright a panel's face is, a share of white, which may be many times it."""
    face = panel.illuminance * panel.distance ** 2 / (panel.width * panel.height) / WHITE
    return tuple(face * channel ** 2.2 for channel in rgba(panel.color)[:3])


def furnished(panels=ROOM) -> dict:
    """The room as a program is told of it."""
    return dict(
        panels=[(panel.azimuth, panel.elevation, panel.width / 2 / panel.distance, panel.height / 2 / panel.distance)
                for panel in panels.values()],
        lights=[bright(panel) for panel in panels.values()],
        ceiling=CEILING, far_wall=FAR_WALL, under_horizon=UNDER_HORIZON, floor_=FLOOR, underfoot=UNDERFOOT, toward_window=TOWARD_WINDOW)


#: What lies in a direction: x to the right, y up and z toward the viewer. ``turn`` carries the whole room about the subject.
SEEN = """
struct Seen { wall: vec3<f32>, light: vec3<f32> }
fn room(sight: vec3<f32>, soft: f32) -> Seen {
    let c = cos(params.turn); let s = sin(params.turn);
    let look = vec3(c * sight.x - s * sight.z, sight.y, s * sight.x + c * sight.z);
    let near_window = 0.74 + 0.26 * dot(normalize(look.xz + vec2(1e-5)), normalize(params.toward_window.xz));
    let above = mix(params.far_wall.rgb, params.ceiling.rgb, smoothstep(0.0, 0.72, look.y)) * near_window;
    let floor_ = mix(params.under_horizon.rgb, params.floor_.rgb, smoothstep(0.02, 0.72, -look.y));
    let below = mix(floor_, params.underfoot.rgb, smoothstep(0.74, 0.97, -look.y));
    var seen: Seen;
    seen.wall = mix(below, above, smoothstep(-soft, soft, look.y));
    seen.light = vec3(0.0);
    for (var index = 0u; index < params.panels_count; index++) {
        let panel = params.panels[index];
        let level = vec3(cos(panel.x), 0.0, -sin(panel.x));
        let toward = vec3(sin(panel.x) * cos(panel.y), sin(panel.y), cos(panel.x) * cos(panel.y));
        let ahead = dot(look, toward);
        if (ahead <= 0.0) { continue; }
        let off = abs(vec2(dot(look, level), dot(look, cross(toward, level)))) / ahead;
        let past = max(off.x - panel.z, off.y - panel.w);
        seen.light = mix(seen.light, params.lights[index].rgb, smoothstep(soft, -soft, past));
    }
    return seen;
}
"""
