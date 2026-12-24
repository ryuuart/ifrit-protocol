"""A page of market trades and weather, fed by two ordinary Python libraries with nothing between them and it.

The newest trades of bitcoin against the dollar stand along the top, each new
one pushing the oldest out. Under them stand the price with a line of the last trades, a tape of the newest, the
weather in Chicago, and what each source says of itself.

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
  ROWS, HISTORY — how many trades the tape lists and the line spans.
"""

import asyncio
import json
from collections import deque
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple

from sigil import kit, sketch
from sigil.elements import box, row, rule, text
from sigil.plot import axis, line, plot, rules

LIVE = False

STREAM = "wss://data-stream.binance.vision/ws/btcusdt@trade"
FORECAST = "https://api.open-meteo.com/v1/forecast"
PLACE = {"latitude": 41.88, "longitude": -87.63, "current_weather": "true"}
POLL_SECONDS = 60
RECORDINGS = Path(__file__).with_suffix("")

ROWS = 16
HISTORY = 240
NEWEST = 12  # trades in the strip along the top
RATE_WINDOW = 5  # seconds of trades the rate is counted over

INK, QUIET, GROUND = "#e9edf2", "#8c97a6", "#2a313b"
BUY, SELL, ACCENT = "#5fbf8f", "#e0705a", "#e8b45a"
SIDES = {"BUY": BUY, "SELL": SELL}

STYLESHEET = [
    kit.stylesheet(spacious=False, plain=True),
    rule(":root", font_family="system-ui", font_size=11, line_height="normal"),
    rule(".mono, .eyebrow", font_family="Menlo, monospace"),
    rule(".eyebrow", color=kit.PALETTE.foreground),
    rule(".panel", gap=7),
    rule(".titles", gap=4),
    rule(".output", font_family="system-ui", letter_spacing=0.5),
    # The kit has no chip, so the state of a source is an eyebrow on a ground of its own.
    rule(".chip", padding=(2, 6), border_radius=2, background=GROUND),
    rule(".track", background="transparent"),
    rule(".tape", display="grid", grid_template_columns="148px 76px 94px 164px", row_gap=4),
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
        return cls(message["T"] / 1000, float(message["p"]), float(message["q"]), "SELL" if message["m"] else "BUY")


class Source:
    """What a source says of itself."""

    def __init__(self, library, address):
        self.library = library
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


def mono(words, font_size=13, color=QUIET, **declared):
    return text(words, classes="mono", font_size=font_size, color=color, **declared)


def strip(trades):
    """The newest trades side by side, the oldest of them first, and as many as there is room for."""
    newest = [mono(f"{trade.side} {trade.price:,.2f} × {trade.size:.5f}", color=SIDES[trade.side], flex_shrink=0)
              for trade in trades[-NEWEST:]]
    return row(newest or mono("waiting for the first trade"), gap=28, width=1184, height=22, overflow="hidden")


def chart(trades):
    """The newest price over the line it came by, ruled across at the first."""
    if len(trades) < 2:
        return box(mono("the sparkline draws from the second trade"), height=220)
    prices = [trade.price for trade in trades]
    low, high, change = min(prices), max(prices), prices[-1] - prices[0]
    margin = max(0.15 * (high - low), 0.5)
    return box(
        row(mono(f"{prices[-1]:,.2f}", 34, INK),
            mono(f"{change:+,.2f} over {len(prices)} trades", 14, BUY if change >= 0 else SELL),
            gap=16, align_items="flex-end"),
        plot(rules(y=prices[0], stroke=kit.PALETTE.rule),
             line(prices, stroke=kit.PALETTE.figure, stroke_width=2),
             # The ticks reach out of the field and their numbers stand inside it, which takes an axis for each.
             axis("y", at=0, ticks=4, tick_format=lambda price: "", line=False, stroke=kit.PALETTE.ash),
             axis("y", at=0, anchor="right", ticks=4, tick_format="g", tick_size=0, tick_padding=8, line=False,
                  color=kit.PALETTE.ash),
             x=(0, len(prices) - 1), y=(low - margin, high + margin), height=170, padding=10, letter_spacing=0.5),
        gap=8,
    )


def tape(trades):
    """The newest trades listed, the last first."""
    yield from (mono(name, 11, text_align=align) for name, align in
                [("TIME (UTC)", "left"), ("SIDE", "left"), ("PRICE", "right"), ("SIZE", "right")])
    for trade in reversed(trades[-ROWS:]):
        moment = datetime.fromtimestamp(trade.seconds, tz=UTC)
        yield mono(moment.isoformat(timespec="milliseconds")[11:23])
        yield mono(trade.side, color=SIDES[trade.side])
        yield mono(f"{trade.price:,.2f}", color=INK, text_align="right")
        yield mono(f"{trade.size:.5f} BTC", text_align="right")


def weather_panel(weather):
    """The newest reading of the weather."""
    if weather is None:
        return kit.panel(mono("waiting for the first reading"), eyebrow="CHICAGO", title="Weather")
    temperature, wind = weather["temperature"], weather["windspeed"]
    heading = COMPASS[round(weather["winddirection"] / 22.5) % 16]
    return kit.panel(
        box(
            row(mono(f"{temperature:.1f}°C", 40, INK), mono(sky(weather["weathercode"]), 16, ACCENT),
                gap=14, align_items="flex-end"),
            kit.meter((temperature + 20) / 60, "−20 to 40 °C", f"{temperature:.1f}", width=360),
            kit.meter(wind / 60, f"wind from {heading}", f"{wind:.0f} km/h", bar=ACCENT, width=360),
            mono(f"observed {weather['time']} UTC · {'day' if weather['is_day'] else 'night'}"),
            gap=12,
        ),
        eyebrow="CHICAGO · OPEN-METEO", title="Weather",
    )


def source_panel(source, how, *readings):
    """Where a source is, what state it is in and how much it has brought."""
    well = source.state in ("open", "ok", "replaying")
    return kit.panel(
        box(
            row(text(source.state.upper(), classes="eyebrow chip", color=BUY if well else ACCENT),
                mono(f"{source.count} arrival{'' if source.count == 1 else 's'}", color=INK),
                gap=12, align_items="center"),
            mono(source.address, 11),
            readings,
            gap=8,
        ),
        eyebrow=how, title=source.library,
    )


@sketch(size=(1280, 780), capture_at=12)
class PythonMarketTape:
    def setup(self):
        self.trades = deque(maxlen=HISTORY)
        self.weather = None
        self.stream = Source("websockets", STREAM)
        self.forecast = Source("httpx", FORECAST)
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
        per_second = rate(trades)
        return kit.stage(
            box(
                strip(trades),
                row(
                    box(chart(trades), box(tape(trades), classes="tape"), gap=18, width=780),
                    box(
                        weather_panel(self.weather),
                        source_panel(self.stream, "PUSHED", kit.meter(
                            per_second / 60, "trades a second", f"{per_second:.1f}", width=360)),
                        source_panel(self.forecast, "POLLED"),
                        gap=18, flex_grow=1,
                    ),
                    gap=24,
                ),
                gap=18,
            ),
            title="Market tape.",
            subtitle="BTC/USDT through websockets, Chicago's weather through httpx, "
                     "one event loop on the sketch thread",
            footer="asyncio · websockets.connect · httpx.AsyncClient · "
                   "a capture replays tape.jsonl and weather.jsonl",
            ruled=True, stylesheet=STYLESHEET,
        )

    def finish(self):
        if self.tasks:
            for task in self.tasks:
                task.cancel()
            self.loop.run_until_complete(asyncio.gather(*self.tasks, return_exceptions=True))
            self.loop.close()
