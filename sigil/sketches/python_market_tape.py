"""A page of market trades and weather, fed by two ordinary Python libraries with nothing between them and it.

Along the top stand the newest trades of bitcoin against the dollar, each new
one pushing the oldest out. Under them is the price, as large as the page has
room for, over a line of the last trades and how many were struck at each
price, how much each of them was and what was sold and bought, beside a list of
the newest. Then come how fast the trades arrive, the temperature and the wind
in Chicago, and what each source says of itself over the lines that read it.
Red is a price lower than the first of those shown, the place of a reading on
its scale, and a source in trouble.
What was sold is told from what was bought by its form: a filled dot and
plain words for the one, a ring and bold words for the other. Until the first
trade lands the whole page stands there empty, and nothing moves when it does.

`websockets` is pushed every trade by Binance's public stream and `httpx` asks
Open-Meteo for the weather once a minute. Both run as asyncio tasks on an event
loop the sketch turns once a step, so an arrival is a dictionary a task hands
straight to the page, on the sketch's own thread. Neither server wants a key.

As it stands the sketch opens no connection. It replays sixteen seconds of
both, recorded one arrival to a line in the folder beside it, so its still is
the same picture every time; `record.py` in that folder records them again.

EDIT THESE FIRST
  LIVE — True listens to the servers, once `httpx` and `websockets` are
      installed and the sketch is started again.
  STREAM, FORECAST, PLACE, POLL_SECONDS — what is listened to, and how often.
  NEWEST, ROWS, HISTORY — how many trades stand along the top, are listed, and
      are drawn.
"""

import asyncio
import json
from collections import Counter, deque
from datetime import UTC, datetime
from math import ceil, log10
from pathlib import Path
from typing import NamedTuple

from sigil import kit, scales, sketch
from sigil.elements import box, row, rule, span, text
from sigil.plot import area, axis, dots, label, line, plot, rules
from sigil.text import layout

LIVE = False

STREAM = "wss://data-stream.binance.vision/ws/btcusdt@trade"
FORECAST = "https://api.open-meteo.com/v1/forecast"
PLACE = {"latitude": 41.88, "longitude": -87.63, "current_weather": "true"}
POLL_SECONDS = 60
RECORDINGS = Path(__file__).with_suffix("")

NEWEST = 8
ROWS = 26
HISTORY = 240
KEPT = 20 * HISTORY  # trades held on to, for counting them by the second
RATE_WINDOW = 5  # seconds of trades the rate is counted over
SECONDS = 12  # seconds of trades counted one by one

INK, RED, GREY, PAPER = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "background"))
WEIGHTS = {"sell": 400, "buy": 700}
STEPS = (0.01, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 25, 50, 100, 250)  # how far apart the prices counted together may be
WELL = ("open", "ok", "replaying")  # the states of a source that brings what it should

STYLESHEET = [
    kit.STYLESHEET,
    rule(".title", font_size=72),
    rule(".plot", font_size=10.5, font_variant_numeric="tabular-nums"),
    rule(".tape", display="grid", grid_template_columns=f"repeat({NEWEST}, minmax(0px, 1fr))", gap=2, height=54,
         font_variant_numeric="tabular-nums"),
    rule(".trade", background=kit.PALETTE.cell, padding=(9, 12), gap=3, font_size=12),
    rule(".trade.newest", background=INK, color=PAPER),
    rule(".struck", font_size=16, font_weight=700, line_height=1.1),
    rule(".chart", display="grid", grid_template_columns="minmax(0px, 1fr) 208px", gap=(18, 20)),
    rule(".compass", position="relative", width=108, height=108, flex_shrink=0),
    rule(".point", position="absolute", font_size=10.5, width=16, text_align="center", line_height=1.2),
]

SKIES = {0: "clear", 1: "mainly clear", 2: "partly cloudy", 3: "overcast"}
WEATHERS = [(45, 48, "fog"), (51, 67, "rain"), (71, 77, "snow"), (80, 86, "showers"), (95, 99, "thunderstorm")]
COMPASS = "N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW".split()


class Trade(NamedTuple):
    seconds: float  # by the exchange's clock
    price: float
    size: float
    side: str

    @classmethod
    def read(cls, message):
        """A trade as the stream words it: a buyer who made the market was hit by a seller."""
        return cls(message["T"] / 1000, float(message["p"]), float(message["q"]), "sell" if message["m"] else "buy")


class Source:
    """What a source says of itself."""

    def __init__(self, address):
        self.address = address
        self.state = "waiting" if LIVE else "replaying"
        self.count = 0


def recorded(name):
    """A recording's arrivals, each a message and the second it landed at."""
    return deque(json.loads(arrival) for arrival in (RECORDINGS / name).read_text().splitlines())


def rate(trades):
    """Trades a second over the newest few seconds, by the trades' own clocks."""
    return sum(trades[-1].seconds - trade.seconds <= RATE_WINDOW for trade in trades) / RATE_WINDOW


def sky(code):
    """What a code of the World Meteorological Organization says of the sky."""
    ranged = (name for first, last, name in WEATHERS if first <= code <= last)
    return SKIES.get(code) or next(ranged, f"code {code}")


def tape(trades):
    """The newest trades side by side, the last of them at the right."""
    newest = trades[-NEWEST:]
    empty = [box(classes="trade") for _ in range(NEWEST - len(newest))]
    return box(empty, [
        box(text(f"{trade.price:,.2f}", classes="struck"),
            text(f"{trade.side} {trade.size:.5f}",
                 font_weight=WEIGHTS[trade.side]),
            classes=["trade", {"newest": not place}])
        for place, trade in zip(reversed(range(len(newest))), newest)], classes="tape")


def price(trades):
    """The newest price, how it stands to the trades before it, and those trades drawn four ways."""
    prices = [trade.price for trade in trades]
    fallen = RED if prices and prices[-1] < prices[0] else INK
    said = f"{prices[-1]:,.2f}" if prices else "––,–––.––"
    # The figure is as large as the eight columns are wide, whatever the price has come to.
    apart = -0.02 if prices else 0.08
    broad = layout(said, font_family=kit.SANS, font_size=1000, font_weight=700, letter_spacing=1000 * apart,
                   font_variant_numeric="tabular-nums").width / 1000

    def least(amount, caption, unit=None, **declared):
        return kit.numeral(amount if prices else "–", unit if prices else None, caption=caption, minor=True, **declared)

    return [
        kit.numeral(said, font_size=min(213, 903 / broad), letter_spacing=f"{apart}em", height=180, justify_content="center",
                    margin_bottom=20, color=fallen if prices else kit.PALETTE.rule),
        kit.comparison(
            least(f"{prices[-1] - prices[0]:+,.2f}" if prices else "", f"against the first of {f'these {len(trades)}' if trades else 'them'}, red below it", color=fallen),
            least(f"{max(prices, default=0):,.2f}", "the highest of them"),
            least(f"{min(prices, default=0):,.2f}", "the lowest of them"),
            least(f"{trades[-1].seconds - trades[0].seconds:.2f}" if prices else "", "from the first to the newest", "s"),
        ),
        box(*lines(trades, prices, fallen), classes="chart"),
    ]


def lines(trades, prices, fallen):
    """The trades in the order they came, by price and by size, each beside what it adds up to."""
    count, low, high = len(trades), min(prices, default=0), max(prices, default=0)
    margin = max(0.12 * (high - low), 0.5)
    up = (low - margin, high + margin)
    along = (0, max(count - 1, 1))
    ticks = tuple(range(count - 1, -1, -60)) if trades else ()

    def ago(place):
        return f"{place - count + 1:+.0f}".replace("-", "−") if place < count - 1 else "newest"

    decimals = 0 if up[1] - up[0] > 4 else 2
    tagged = [(prices[0], INK), (prices[-1], fallen)] if trades else []
    if trades and abs(prices[-1] - prices[0]) < 0.1 * (up[1] - up[0]):
        tagged = tagged[1:]

    def named(price):
        """A price of the scale in words, but where one that is tagged stands."""
        near = any(abs(price - other) < 0.09 * (up[1] - up[0]) for other, _ in tagged)
        return "" if near or not trades else f"{price:,.{decimals}f}"

    def tag(price, fill):
        return label(f"{price:,.2f}", along[1], price, text_align="left", offset=(6, 0), color=PAPER, background=fill,
                     padding=(2, 5), font_weight=700)

    yield kit.figure(plot(
        axis("y", anchor="right", ticks=6, tick_format=named, grid=True, line=False, tick_size=0, tick_padding=11, margin=66),
        axis("x", ticks=ticks, tick_format=ago, margin=24),
        [area(prices, base=prices[0], fill=kit.PALETTE.rose if fallen == RED else kit.PALETTE.cell, curve="step-after"),
         rules(y=prices[0], stroke=INK),
         line(prices, stroke=fallen, stroke_width=2, curve="step-after"),
         dots([(count - 1, prices[-1])], radius=4.5, fill=fallen)] if trades else None,
        [tag(*each) for each in tagged],
        x=along, y=up, height=226), label="Trade by trade, from the first in black to the newest")
    step = next((step for step in STEPS if up[1] - up[0] <= 26 * step), STEPS[-1])
    yield kit.figure(plot(axis("x", ticks=(), line=False, margin=24), tally(Counter(round(price / step) for price in prices), step),
                          x=(0, 1), y=up, height=226),
                     label=f"How many in each {step:g} USDT" if trades else "How many at each price")
    # Each line is ten times the one under it, up to the first that no trade shown is over.
    most = max(0, ceil(log10(max((trade.size for trade in trades), default=1))))
    yield kit.figure(plot(
        axis("y", anchor="right", ticks=[10 ** power for power in range(-4, most + 1)], tick_format="g", grid=True, line=False,
             tick_size=0, tick_padding=11, margin=66),
        axis("x", ticks=ticks, tick_format=ago, margin=24),
        *(dots([(place, trade.size) for place, trade in enumerate(trades) if trade.side == side], **look)
          for side, look in (("sell", dict(radius=2.2, fill=INK)), ("buy", dict(radius=3, fill=PAPER, stroke=INK)))),
        x=along, y=scales.log((0.00001, 1.5 * 10 ** most)), height=144),
        label="How much each was, in bitcoin, a ring for each that was bought. Each line is ten times the one under it")
    yield kit.figure(split(trades), label="Sold and bought")


def tally(struck, step):
    """A bar at each price as long as the number of trades struck near it, over a line from none to the most."""
    most = max(struck.values(), default=0)

    def draw(graphics, field):
        foot, wide = field.bottom, field.right - field.left
        graphics.no_stroke()
        graphics.fill(INK)
        for place, times in struck.items():
            graphics.rect(field.left, round(field.y(place * step)) - 3, max(2, wide * times / most), 6)
        graphics.rect(field.left, foot, wide, 1)
        graphics.rect(field.left, foot, 1, 6)
        graphics.rect(field.right - 1, foot, 1, 6)
        graphics.fill(GREY)
        for words, x, align in (("0", field.left, "left"), (f"{most}" if most else "", field.right, "right")):
            graphics.text_align(align)
            graphics.text(words, x, foot + 20)

    return draw


def split(trades):
    """What was sold and what was bought, as one bar of two parts over the numbers."""
    amounts = {side: [trade.size for trade in trades if trade.side == side] for side in WEIGHTS}
    whole = sum(trade.size for trade in trades) or 1
    return box(
        row(box(width=f"{100 * sum(amounts['sell']) / whole}%", background=INK), box(flex_grow=1),
            height=14, border=(1.5, "solid", INK)),
        kit.table([(text(name, font_weight=WEIGHTS[side]), len(amounts[side]), f"{sum(amounts[side]):.5f}")
                   for name, side in (("sold", "sell"), ("bought", "buy"))], heads=("", "trades", "bitcoin")),
        gap=12)


def listed(trades):
    """The newest trades, the last first, over the rows that are still to come."""
    return kit.table([
        (datetime.fromtimestamp(trade.seconds, tz=UTC).isoformat(timespec="milliseconds")[11:23],
         text(trade.side, font_weight=WEIGHTS[trade.side]), f"{trade.price:,.2f}", f"{trade.size:.5f}", f"{trade.price * trade.size:,.2f}")
        for trade in reversed(trades)
    ], heads=("Time, UTC", "side", "price", "bitcoin", "worth"), min_rows=ROWS, grid_template_columns="86px 0.7fr 1.2fr 1fr 1fr")


def arriving(trades):
    """How many trades landed in each of the last seconds, by their own clocks."""
    counted = Counter(int(trade.seconds) for trade in trades)
    now = max(counted, default=0)
    seconds = range(now - SECONDS + 1, now + 1)
    most = max((counted[second] for second in seconds), default=0) or 1
    return [
        kit.numeral(f"{rate(trades):.1f}" if trades else "–", "a second", minor=True, font_size=64,
                    caption=f"over the last {RATE_WINDOW} seconds; under it, the trades of each second"),
        row([box(text(counted[second] or "", font_size=10.5), box(height=max(1, 60 * counted[second] / most), background=INK),
                 text(f"{second % 60:02}" if trades else "–", font_size=10.5, color=GREY), gap=4, flex_grow=1, flex_basis=0,
                 align_items="stretch", text_align="center") for second in seconds], gap=4, align_items="flex-end", height=94),
    ]


def temperature(weather):
    degrees, said = weather and weather["temperature"], {"sky": "–", "observed": "–"}
    if weather:
        observed = datetime.fromisoformat(weather["time"])
        said = {"sky": f"{sky(weather['weathercode'])}, by {'day' if weather['is_day'] else 'night'}",
                "observed": f"{observed:%H:%M} UTC, {observed.day} {observed:%B %Y}"}
    return [
        kit.numeral(f"{degrees:.1f}" if weather else "–", "°C", minor=True, font_size=64,
                    caption="the temperature, from −20 to 40"),
        kit.timeline([((mark + 20) / 60, f"{mark}".replace("-", "−")) for mark in range(-20, 41, 10)],
                     at=(degrees + 20) / 60 if weather else None),
        kit.output(said),
    ]


def wind(weather):
    speed, heading = (weather["windspeed"], weather["winddirection"]) if weather else (None, 0)
    return [
        row(kit.numeral(f"{speed:.0f}" if weather else "–", "km/h", minor=True, font_size=64, caption="the wind, from 0 to 60"),
            box(kit.dial(f"{heading - 90}deg", ticks=36, hand=None if weather else "transparent", width=80, height=80, margin=14),
                [text(name, classes="point", left=left, top=top) for name, left, top in
                 (("N", 46, -2), ("E", 95, 47), ("S", 46, 96), ("W", -3, 47))], classes="compass"),
            justify_content="space-between", height=82),
        kit.timeline([(mark / 60, f"{mark}") for mark in range(0, 61, 10)], at=speed / 60 if weather else None, width="70%"),
        kit.output({"from, where the hand points": COMPASS[round(heading / 22.5) % 16] if weather else "–",
                    "clockwise from north": f"{heading}°" if weather else "–"}),
    ]


def account(source, name, how, code, *lines, marked):
    """What state a source is in and how much it has brought, over the lines that read it."""
    state = source.state if source.state in WELL else span(source.state, color=RED)
    return kit.section(name, row(
        kit.listing(*lines, marked=marked, font_size=12, flex_grow=1),
        kit.output({"state": state, "arrivals": source.count}, width=208), gap=20),
        text(source.address, classes="code"), note=how, code=code)


@sketch(size=(1440, 1480), capture_at=12)
class PythonMarketTape:
    def setup(self):
        self.trades = deque(maxlen=KEPT)
        self.weather = None
        self.stream = Source(STREAM)
        self.forecast = Source(FORECAST)
        self.recordings, self.tasks = [], []
        if LIVE:
            # Nothing turns an event loop for a sketch, so it has one of its own: made here, turned in update and
            # closed in finish.
            self.loop = asyncio.new_event_loop()
            self.tasks = [self.loop.create_task(task) for task in (self.listen(), self.poll())]
        else:
            self.recordings = [(recorded("tape.jsonl"), self.trade), (recorded("weather.jsonl"), self.reading)]

    async def listen(self):
        """Hands over every trade the stream pushes, connecting again whenever it drops."""
        import websockets

        self.stream.state = "connecting"
        async for connection in websockets.connect(STREAM):
            self.stream.state = "open"
            try:
                async for message in connection:
                    self.trade(json.loads(message))
            except websockets.ConnectionClosed:
                pass
            self.stream.state = "reconnecting"

    async def poll(self):
        """Asks for the weather, over and over."""
        import httpx

        async with httpx.AsyncClient(timeout=10) as client:
            while True:
                self.forecast.state = "asking"
                try:
                    response = await client.get(FORECAST, params=PLACE)
                    self.reading(response.raise_for_status().json())
                except httpx.HTTPError as error:
                    self.forecast.state = f"failed: {type(error).__name__}"
                await asyncio.sleep(POLL_SECONDS)

    def trade(self, message):
        self.trades.append(Trade.read(message))
        self.stream.count += 1

    def reading(self, message):
        self.weather = message["current_weather"]
        self.forecast.count += 1
        self.forecast.state = "ok"

    def update(self):
        for arrivals, arrived in self.recordings:
            while arrivals and arrivals[0]["at"] <= self.context.clock.time:
                arrived(arrivals.popleft()["message"])
        if self.tasks:
            self.loop.call_soon(self.loop.stop)  # so the loop runs what is ready, and waits for nothing
            self.loop.run_forever()
        for task in self.tasks:
            if task.done():
                task.result()  # raises what ended it, a library that is not installed among them

    def draw(self):
        trades = list(self.trades)
        shown, newest = trades[-HISTORY:], trades[-ROWS:]
        return kit.stage(
            kit.section("The tape", tape(shown), note="A price over how much bitcoin went at it, the newest at the right. Each new trade pushes the oldest out.",
                        code="trades[-NEWEST:]"),
            kit.columns(
                kit.section("The price of one bitcoin", price(shown), note="In USDT, a token held at a dollar.",
                            code="shown[-1].price", gap=18),
                kit.section(f"The last {len(newest)}" if newest else "No trade yet", listed(newest), note="Newest first, worth in USDT.",
                            code="reversed(trades[-ROWS:])"),
                spans=(8, 4)),
            kit.columns(
                kit.section("How fast they come", arriving(trades), code="rate(trades)", gap=18),
                kit.section("How warm Chicago is", temperature(self.weather), code='weather["temperature"]', gap=18),
                kit.section("How it blows there", wind(self.weather), code='weather["windspeed"]', gap=18),
            ),
            kit.columns(
                account(self.stream, "websockets", "Pushed: a trade lands when it is struck.", "self.listen()",
                       "async for message in connection:", "    self.trade(json.loads(message))", marked="async for"),
                account(self.forecast, "httpx", f"Polled: asked again every {POLL_SECONDS} seconds.", "self.poll()",
                       "response = await client.get(FORECAST, params=PLACE)",
                       "self.reading(response.raise_for_status().json())", marked="await"),
            ),
            title="Market tape",
            subtitle="Bitcoin's trades and Chicago's weather, handed to the page by two ordinary Python libraries with "
                     "nothing between.",
            footer="Two asyncio tasks on one event loop, turned once a step on the sketch's own thread" if LIVE else
                   "Replayed from tape.jsonl and weather.jsonl, sixteen recorded seconds. LIVE = True listens to the servers",
            stylesheet=STYLESHEET,
        )

    def finish(self):
        if self.tasks:
            for task in self.tasks:
                task.cancel()
            self.loop.run_until_complete(asyncio.gather(*self.tasks, return_exceptions=True))
            self.loop.close()
