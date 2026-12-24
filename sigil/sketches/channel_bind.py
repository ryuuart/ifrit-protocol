"""Three faders on a wire, each bound to one property: a blade rises, a wheel of hues turns, a plumb swings.

Every fader sends a number from 0 to 127 over Open Sound Control. What
arrives is written into a signal, and the drawing, described once, follows
the three signals through one mapping each. Between messages the picture
holds still. Until something arrives on the port the sketch plays a desk of
its own by the clock.

EDIT THESE FIRST
  ADDRESS — the port the faders arrive on, as /fader/1, /fader/2 and /fader/3.
  rise, turn, swing — what each reading becomes. They are printed as they are written here.
  DESK — the readings that are played while the port is silent.
"""

from colorsys import hsv_to_rgb
from math import floor, radians

from sigil import kit, sketch
from sigil.elements import box, conic_gradient, rule, text
from sigil.feed import Feed, OscMessage, osc
from sigil.motion import loop, ping_pong, remap, sine, smoothstep
from sigil.signals import computed, signal

ADDRESS = "udp://:27080"

rise = lambda reading: remap(reading, 0, 127, 36 / 270, 1)
turn = lambda reading: 360 * smoothstep(0, 127, reading)
swing = lambda reading: remap(ping_pong(reading, 127), 0, 1, -16, 16)

#: For each fader how many readings a second it sends, how far into the gap between two the first stands, and its
#: travel. Three rates and three periods, so that no two move in step.
DESK = {
    "/fader/1": (10, 0.13, lambda time: sine(time, 0, 127, period=5.5)),
    "/fader/2": (6, 0.41, lambda time: 127 * loop(time, 9)),
    "/fader/3": (15, 0.77, lambda time: sine(time, 0, 127, period=3.1, phase=0.69)),
}

HUES = conic_gradient(*(hsv_to_rgb(step / 12, 0.55, 0.94) for step in range(13)), start="90deg")

FACE = f"system-ui, {kit.SANS}"

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family=FACE),
    rule(".label", font_weight=500),
    rule(".header.ruled", margin=(1, 0, 12), gap=8),
    rule(".title", letter_spacing=-0.75, font_variation_settings="'opsz' 17"),
    rule(".content", gap=24),
    rule(".comparison", gap=19),
    rule(".figure", gap=7),
    rule(".well", height=320, position="relative"),
    rule(".part", position="absolute"),
    rule(".floor", left=26, right=26, top=300, height=1, background=kit.PALETTE.rule),
    rule(".output", font_family=FACE, font_weight=500, font_feature_settings="normal"),
    rule(".divider", height=1, background=kit.PALETTE.rule),
]


def part(left, top, width, height, background, *held, **declared):
    """A piece of a figure, where it stands in its well."""
    return box(*held, left=left, top=top, width=width, height=height, background=background, classes="part", **declared)


def blade(scale):
    """A bar built at its full height and scaled about its foot."""
    return part(150, 30, 54, 270, kit.PALETTE.figure, border_radius=4, transform_origin="bottom", scale_y=scale)


def wheel(angle):
    """A ring of hues that turns under a pointer that does not."""
    return [
        part(77, 100, 200, 200, HUES, border_radius=100, rotate=angle),
        part(143, 166, 68, 68, kit.PALETTE.cell, border_radius=34),
        part(172, 84, 10, 30, kit.PALETTE.foreground, border_radius=2),
    ]


def plumb(angle):
    """A bob on a cord, turned as one about the pivot it hangs from."""
    return [
        part(111, 50, 132, 250, None,
             part(63, 0, 6, 198, kit.PALETTE.rule),
             part(40, 198, 52, 52, kit.PALETTE.figure, border_radius=26),
             transform_origin="top", rotate=angle),
        part(170, 43, 14, 14, kit.PALETTE.foreground, border_radius=7),
    ]


def turned(degrees):
    """What ``rotate`` takes, which is radians, for an angle followed in degrees."""
    return computed(lambda: radians(degrees()))


def rehearsal(time, elapsed):
    """The messages the desk sends in the ``elapsed`` seconds up to ``time``."""
    for address, (rate, offset, travel) in DESK.items():
        newest = floor(time * rate - offset)
        if newest > floor((time - elapsed) * rate - offset):
            yield OscMessage(address, (travel((newest + offset) / rate),))


@sketch(size=(1180, 740), capture_at=2.5)
class ChannelBind:
    def setup(self):
        self.feed = Feed(ADDRESS, decode=self.decode)
        self.faders = {address: signal(None) for address in DESK}
        self.arrivals, self.undecodable, self.state = signal(0), signal(0), signal("")
        self.live = False  # whether anything has arrived on the port, which ends the rehearsal

        def follow(address, mapping):
            return computed(lambda: mapping(self.faders[address]() or 0))

        def readings(address, driven, value, written):
            last = self.faders[address]
            return kit.figure(
                box(
                    kit.output({"LAST INPUT": computed(lambda: "-" if last() is None else f"{last():.2f}")}),
                    box(classes="divider"),
                    kit.output({driven: computed(lambda: written.format(value()))}),
                    gap=5,
                ),
                label=address,
            )

        height, hue, sway = follow("/fader/1", rise), follow("/fader/2", turn), follow("/fader/3", swing)
        ground = box(classes="part floor")
        return kit.stage(
            kit.comparison(
                kit.figure(kit.well(blade(height), ground), label="01 / RISE", code=kit.source(rise),
                           caption="A linear mapping scales the blade about its foot: 36–270 px tall."),
                kit.figure(kit.well(wheel(turned(hue)), ground), label="02 / TURN", code=kit.source(turn),
                           caption="Smoothstep shapes the turn. The fixed pointer reads the rotating hue wheel."),
                kit.figure(kit.well(plumb(turned(sway)), ground), label="03 / SWING", code=kit.source(swing),
                           caption="Ping-pong folds the input into a return trip between −16° and +16°."),
            ),
            kit.comparison(
                readings("/fader/1", "blade · scale_y", height, "x {:.3f}"),
                readings("/fader/2", "wheel · rotate", hue, "{:.1f} deg"),
                readings("/fader/3", "plumb · rotate", sway, "{:.1f} deg"),
            ),
            text(ADDRESS, "   ·   arrivals ", self.arrivals, "   ·   undecodable ", self.undecodable,
                 "   ·   ", self.state, classes="caption"),
            title="A number arrives. A property moves.",
            subtitle="Three OSC faders, three bound properties · input 0–127 becomes height, rotation and sway",
            footer="Bindings are installed once. Between messages the picture holds the last value; a changed channel "
                   "updates its output and the readout.",
            ruled=True,
            stylesheet=STYLESHEET,
        )

    def decode(self, packet):
        try:
            yield from osc(packet)
        except ValueError:
            self.undecodable.set(self.undecodable.peek() + 1)

    def update(self):
        clock = self.context.clock
        messages = [message.data for message in self.feed.read()]
        self.live = self.live or bool(messages)
        for message in messages if self.live else rehearsal(clock.time, clock.delta):
            self.arrivals.set(self.arrivals.peek() + 1)
            match message:
                case OscMessage(address, (reading,)) if address in self.faders:
                    self.faders[address].set(reading)
        self.state.set(self.feed.error or "listening")

    def finish(self):
        self.feed.close()
