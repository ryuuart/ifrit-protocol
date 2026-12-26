"""Records what the two libraries of python_market_tape deliver, for the sketch to replay.

    python3 record.py            # sixteen seconds, over the tape.jsonl and weather.jsonl beside this file
    python3 record.py --watch    # prints every arrival instead, until it is interrupted

A recording is a line of JSON an arrival: the ``message`` as the library
handed it over, and ``at``, the seconds since the start that it landed at.
It wants `httpx` and `websockets` installed, and neither server wants a key.
"""

import argparse
import asyncio
import json
import time
from pathlib import Path

import httpx
import websockets

STREAM = "wss://data-stream.binance.vision/ws/btcusdt@trade"
FORECAST = "https://api.open-meteo.com/v1/forecast"
PLACE = {"latitude": 41.88, "longitude": -87.63, "current_weather": "true"}
POLL_SECONDS = 60
RECORD_SECONDS = 16


async def listen(arrived):
    async for connection in websockets.connect(STREAM):
        try:
            async for message in connection:
                arrived(json.loads(message))
        except websockets.ConnectionClosed:
            pass


async def poll(arrived):
    async with httpx.AsyncClient(timeout=10) as client:
        while True:
            response = await client.get(FORECAST, params=PLACE)
            arrived(response.raise_for_status().json())
            await asyncio.sleep(POLL_SECONDS)


async def record():
    began = time.monotonic()
    trades, readings = [], []

    def onto(arrivals):
        return lambda message: arrivals.append({"at": round(time.monotonic() - began, 3), "message": message})

    try:
        async with asyncio.timeout(RECORD_SECONDS):
            await asyncio.gather(listen(onto(trades)), poll(onto(readings)))
    except TimeoutError:
        pass
    for name, arrivals in (("tape.jsonl", trades), ("weather.jsonl", readings)):
        lines = [json.dumps(arrival, separators=(",", ":")) + "\n" for arrival in arrivals]
        Path(__file__).with_name(name).write_text("".join(lines), encoding="utf-8")
        print(f"{name}: {len(arrivals)} arrivals")


async def watch():
    await asyncio.gather(*(source(lambda message: print(json.dumps(message), flush=True)) for source in (listen, poll)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--watch", action="store_true", help="print the arrivals and write nothing")
    try:
        asyncio.run(watch() if parser.parse_args().watch else record())
    except KeyboardInterrupt:
        pass
