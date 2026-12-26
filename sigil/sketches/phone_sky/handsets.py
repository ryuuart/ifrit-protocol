"""Three phones on a table before the wall, each wearing the page that it was handed.

The page is the very file a phone opens. No script runs in it here, so what the
script would write, draw and hide is done for it: laid over the places it would
fill, in the type that the page's own stylesheet gives them.
"""

import json
import re
from collections.abc import Callable
from math import pi
from pathlib import Path as File

import sigil.page as web
from sigil import Gradient, Graphics, Path, solids
from sigil.color import mix, with_alpha
from sigil.filters import blur
from sigil.events import PointerEvent
from sigil.world import camera, environment, group, lumens, material, model, plane, rect_light, scene

from phone_sky.kites import CREAM, SOOT, kite
from phone_sky.room import AGAIN, ALLOWED, HEIGHT, WIDTH, Hand, Room
from phone_sky.wall import shown, wall

ACROSS, DOWN = 375, 780                         # the page, in its own pixels
INKED = "#16141c"                               # what its button is printed in
BODY = solids.extrude(Path.rounded_rect(-39.5, -80, 79, 160, 13), 8, bevel_size=1.8, tolerance=0.01)
GLASS = solids.extrude(Path.rounded_rect(-37.5, -78, 75, 156, 11), 0.4, parts="front", tolerance=0.01)


def buttons(page: File) -> list[dict]:
    """What each button of a page says, in the order they stand in it."""
    return [json.loads(says) for says in re.findall(r"data-says='([^']*)'", page.read_text(encoding="utf-8"))]


class Handset:
    """One page, and whose it is. ``secure`` is whether its browser trusts the address, and so lets the page ask how the phone is held."""

    def __init__(self, file: File, room: Room, whose: Callable[[], Hand | None], time: Callable[[], float], secure: bool) -> None:
        written = file.read_text(encoding="utf-8")
        self.page = web.Page.from_html(written if secure else written.replace('id="tilt"', 'id="tilt" hidden'), ACROSS, DOWN)
        self.room, self.whose, self.time, self.words = room, whose, time, None
        self.places = {name: self.page.bounds(f"#{name}") for name in ("kite", "pad", "lean", "state", "saved")}
        self.keys = [(says, self.page.bounds(f"[data-says='{json.dumps(says)}']")) for says in buttons(file)]

    def write(self) -> None:
        """Lays over the page what its script would have made of the last telling, where the words of it are others."""
        hand = self.whose()
        refused = hand and hand.refused and self.room.time - hand.refused[-1] < 1.5
        words = None if hand is None else (
            hand.mark.number, f"You were {hand.mark.number}. You still are." if hand.back else f"You are {hand.mark.number}.",
            f"refused: no gust left, one more in {max(0, 1 - hand.allowance) * AGAIN:.1f} s" if refused else f"heard {len(hand.ticks)}")
        if words == self.words:
            return
        self.words = words
        number, greeting, state = words or ("", "", "")
        self.page.render([
            *(web.canvas(draw, position="absolute", **dict(zip(("left", "top", "width", "height"), self.places[name])))
              for name, draw in (("kite", self.kite), ("pad", self.pad), ("lean", self.lean), ("saved", self.saved))),
            web.div(number, classes="number"), web.div(greeting, classes="greeting", bottom="auto", top=self.places["kite"][3] - 32),
            web.div(state, classes="line", position="absolute", left=self.places["state"][0], top=self.places["state"][1]),
        ])

    def kite(self, pen: Graphics) -> None:
        self.time()
        hand, colors = self.whose(), shown(self.room.sky())
        pen.no_stroke()
        pen.fill(Gradient.linear(0, 0, 0, pen.height, [(color, place / 2) for place, color in enumerate(colors)]))
        pen.rect(0, 0, pen.width, pen.height)
        if hand:
            with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height)):
                pen.translate(0.62 * pen.width, 0.46 * pen.height)
                pen.stroke([(with_alpha(CREAM, 0.9), 1.4), (with_alpha(SOOT, 0.4), 3)])
                pen.line(0, 40, 0.09 * pen.height, 0.6 * pen.height)
                kite(pen, hand.mark, 0.7 * pen.height, hand.tilt.value, glow=colors[2])

    def pad(self, pen: Graphics) -> None:
        self.time()
        hand = self.whose()
        pen.stroke(with_alpha("white", 0.13))
        pen.stroke_width(1)
        pen.line(pen.width / 2, 0, pen.width / 2, pen.height)
        pen.line(0, pen.height / 2, pen.width, pen.height / 2)
        x, y = hand.pull.newest if hand else (0, 0)
        if hand and hand.down:                  # where the finger has just been
            pen.no_stroke()
            for past, (_, (ax, ay)) in enumerate([*hand.pull.recent][-14:]):
                pen.fill(with_alpha(CREAM, 0.02 * past))
                pen.circle((ax + 1) * pen.width / 2, (ay + 1) * pen.height / 2, 9 + past)
        pen.no_stroke()
        pen.fill(CREAM)
        pen.circle((x + 1) * pen.width / 2, (y + 1) * pen.height / 2, 26 if hand and hand.down else 13)

    def saved(self, pen: Graphics) -> None:
        """The gusts a hand has left, a mark for each: whole, or as full as it has come to be again."""
        self.time()
        hand = self.whose()
        for place in range(ALLOWED):
            x, y, full = pen.width / 2 + 18 * (place - (ALLOWED - 1) / 2), pen.height / 2, min(1, max(0, (hand.allowance if hand else 0) - place))
            pen.no_stroke()
            pen.fill(INKED)
            with pen.layer(clip=Path.rect(x - 5, y + 5 - 10 * full, 10, 10 * full)):
                pen.circle(x, y, 5)
            pen.no_fill()
            pen.stroke(INKED)
            pen.stroke_width(1.2)
            pen.circle(x, y, 5)

    def lean(self, pen: Graphics) -> None:
        self.time()
        hand = self.whose()
        lean, middle = hand.lean if hand else 0, pen.height / 2
        pen.no_stroke()
        pen.fill(CREAM)
        pen.rect(min(pen.width / 2, (lean + 1) * pen.width / 2), middle - 2, abs(lean) * pen.width / 2, 4)
        pen.circle((lean + 1) * (pen.width - 28) / 2 + 14, middle, 12)

    def pressed(self, x: float, y: float, down: bool, first: bool) -> dict | None:
        """What the page would say of a finger here, or None of a place where there is nothing to press."""
        def share(name: str) -> tuple[float, float] | None:
            left, top, across, high = self.places[name]
            inside = left <= x < left + across and top <= y < top + high
            return (2 * (x - left) / across - 1, 2 * (y - top) / high - 1) if inside else None

        if at := share("pad"):
            return {"kind": "Pull", "x": at[0], "y": at[1], "down": down}
        if at := share("lean"):
            return {"kind": "Lean", "lean": at[0]}
        return next((says for says, (left, top, across, high) in self.keys
                     if first and left <= x < left + across and top <= y < top + high), None)


def table(handsets: list[Handset], room: Room, time: Callable[[], float], said: Callable[[dict], None], height: float):
    """The three on their table. The middle one takes a press of the pointer as a phone takes a finger."""
    def behind(pen: Graphics) -> None:
        time()
        wall(pen, room, numbers=False)

    def around(pen: Graphics) -> None:
        """What the glass and the edges mirror: the wall before them, a dark room, and one long lamp overhead behind the viewer."""
        time()
        top, middle, low = shown(room.sky())
        pen.no_stroke()
        pen.fill("#08080c")
        pen.rect(0, 0, 1024, 512)
        pen.fill(Gradient.linear(0, 150, 0, 290, [(top, 0), (middle, 0.5), (low, 1)]))
        pen.rect(330, 150, 364, 140)
        pen.fill("#fff4e2")
        pen.rect(0, 92, 190, 16)
        pen.rect(840, 92, 184, 16)

    def seen(draw: Callable, wide: float, high: float) -> web.Page:
        page = web.Page(wide, high)
        page.render(web.canvas(draw, width=wide, height=high))
        return page

    pane = None

    def met(event: PointerEvent, first: bool) -> None:
        if event.point is None or pane is None:
            return
        x, y, _ = pane.to_local(event.point)
        says = handsets[1].pressed((x + 37.5) / 75 * ACROSS, (78 - y) / 156 * DOWN, event.type != "pointer_up", first)
        if says:
            said(says)

    def held(place: int, handset: Handset):
        nonlocal pane
        glass = model(GLASS, position=(0, 0, 4.1), material=material(
            "#050507", emissive_texture=handset.page, emissive_strength=1.0, roughness=0.06, clearcoat=0.6, clearcoat_roughness=0.02),
            **({"on_pointer_down": lambda event: met(event, True), "on_pointer_up": lambda event: met(event, False),
                "on_pointer_move": lambda event: event.pressed and met(event, False)} if place == 1 else {}))
        if place == 1:
            pane = glass
        side = place - 1
        return group(model(BODY, material=material("#3a3b44", metallic=1, roughness=0.28)), glass,
                     position=(1.5 * side, 0.004, 0.16 * (1 - abs(side))), rotation=(-0.13, -0.3 * side, 0), scale=0.0126)

    glow = shown(room.sky())
    return scene(
        plane(15, 15 * HEIGHT / WIDTH, position=(0, 1.75, -6.5), cast_shadow=False,
              material=material("black", specular=0, emissive_texture=blur(seen(behind, 1020, 480), 3.5), emissive_strength=0.8)),
        plane(40, 40, position=(0, -1.0, 0), rotation=(-pi / 2, 0, 0), material=material("#0b0b10", roughness=0.3, clearcoat=0.7, clearcoat_roughness=0.1)),
        *(held(place, handset) for place, handset in enumerate(handsets)),
        rect_light((0, 1.2, -5.5), (0, 0, 0), width=13, height=4, color=mix(glow[1], glow[2], 0.6), intensity=lumens(900, 5.5, width=13, height=4), shadows=True),
        rect_light((-3.2, 3.4, 3.6), (0, 0, 0), width=3, height=0.5, color="#fff0dc", intensity=lumens(420, 6, width=3, height=0.5)),
        camera((0, 0.42, 6.3), (0, 0.1, 0), fov="22.5deg"),
        environment=environment(seen(around, 1024, 512), intensity=900, diffuse=0.15), exposure=1.0, tonemap="none", background="#08080c", height=height)
