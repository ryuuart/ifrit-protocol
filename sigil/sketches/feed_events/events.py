"""Sends the recording beside this file to the port feed_events listens on, over and over, each message at its time.

    python3 events.py

Interrupt it to stop. Nothing but Python is needed.
"""

import json
import socket
import time
from pathlib import Path

DOOR = ("127.0.0.1", 27072)
SECONDS = 8  # how long the recording runs before it begins again

recording = [json.loads(line) for line in Path(__file__).with_name("events.jsonl").read_text(encoding="utf-8").splitlines()]
began = time.monotonic()
print("sending to {}:{}".format(*DOOR))
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
    while True:
        for entry in recording:
            time.sleep(max(0, began + entry["time"] - time.monotonic()))
            sender.sendto(json.dumps(entry["message"]).encode(), DOOR)
        began += SECONDS
