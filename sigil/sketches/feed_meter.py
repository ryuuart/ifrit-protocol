"""A feed on a meter: numbers that arrive over UDP, the newest one large and the last hundred as a trail.

So that it stands alone, the sketch also sends what it listens to: one
number a step, as JSON, to its own port. The same JSON sent there by
another program is drawn just the same.

EDIT THESE FIRST
  ADDRESS — where the feed listens; port 0 is one the system picks. Give it a
    port to send from elsewhere.
  level — the wave that is sent.
  KEPT — how many values the trail holds.
"""

import json
import socket
from collections import deque
from math import sin
from urllib.parse import urlsplit

from sigil import kit, sketch
from sigil.feed import Feed

ADDRESS = "udp://127.0.0.1:0"
KEPT = 100

LEFT, TOP, WIDTH, HEIGHT = 40, 172, 720, 180


def level(time: float) -> float:
    return 0.5 + 0.3 * sin(time * 4) + 0.15 * sin(time * 11)


@sketch(size=(800, 420), capture_at=3)
class FeedMeter:
    def setup(self):
        self.feed = Feed(ADDRESS)
        self.trail = deque(maxlen=KEPT)
        self.sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def update(self):
        message = json.dumps({"level": level(self.context.clock.time)})
        self.sender.sendto(message.encode(), ("127.0.0.1", urlsplit(self.feed.url).port))
        self.trail.extend(message.data["level"] for message in self.feed.read())

    def draw(self):
        canvas = self.context.canvas
        canvas.clear(kit.PALETTE.background)
        canvas.fill(kit.PALETTE.foreground)
        canvas.text_style(kit.SANS, 22)
        canvas.text("Messages from outside", LEFT, 52)
        canvas.fill(kit.PALETTE.ash)
        canvas.text_style(kit.MONO, 12)
        canvas.text(self.feed.error or self.feed.url, LEFT, 78)
        if not self.trail:
            canvas.text("nothing has arrived", LEFT, TOP + HEIGHT / 2)
            return
        canvas.text(f"the last {len(self.trail)}", LEFT, TOP + HEIGHT + 28)
        canvas.text_align("right")
        canvas.text(f"from {self.feed.latest.origin}", LEFT + WIDTH, 78)

        canvas.fill(kit.PALETTE.warm)
        canvas.text_style(kit.SANS, 56)
        canvas.text(f"{self.trail[-1]:.2f}", LEFT + WIDTH, 142)

        canvas.stroke(kit.PALETTE.rule)
        canvas.line(LEFT, TOP, LEFT + WIDTH, TOP)
        canvas.line(LEFT, TOP + HEIGHT, LEFT + WIDTH, TOP + HEIGHT)
        # The newest value stands at the right edge and the ones before it go left.
        first = KEPT - len(self.trail)
        points = [(LEFT + WIDTH * (first + index) / (KEPT - 1), TOP + HEIGHT * (1 - value))
                  for index, value in enumerate(self.trail)]
        canvas.no_fill()
        canvas.stroke(kit.PALETTE.warm)
        canvas.stroke_width(2)
        canvas.polygon(points, closed=False)
        canvas.no_stroke()
        canvas.fill(kit.PALETTE.warm)
        canvas.circle(*points[-1], 4.5)

    def finish(self):
        self.feed.close()
        self.sender.close()
