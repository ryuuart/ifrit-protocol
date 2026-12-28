"""A host that shows a running sketch in a web browser, or to any program that asks as the browser does.

The server listens on this machine only. The page it serves asks for each
new frame as a PNG, draws it, and sends pointer and key input back, so a
browser tab is the sketch's window on any system with no windowing code
here at all.

What the page says is what any other viewer says:

``GET /frame?after=N``
    Waits for a frame newer than frame ``N`` and answers 200 with it, or
    204 when none came within five seconds. ``X-Frame`` is the frame's
    number and ``X-Status`` the sketch's status as percent-encoded JSON:
    its ``name``, ``width`` and ``height`` in units, ``time``,
    ``playing``, ``generation``, ``error``, the ``pixel_ratio`` the frame
    was drawn with, and ``finest_pixel_ratio``, the most it would be drawn
    with. The body is a PNG. With
    ``&pixels=rgba8`` it is instead the frame's pixels, four bytes each,
    row after row from the top, colour not multiplied by alpha, with
    ``X-Width`` and ``X-Height`` their counts. With ``&pixels=none``
    there is no body, for a viewer that has the frame some other way and
    wants its number, its size and the status. The body is empty when
    only the status changed and no frame has been drawn yet.
``POST /event``
    Takes one JSON object: ``{"type": "pointer", "x", "y", "inside"}`` in
    the sketch's units, with ``"button"`` and ``"pressed"`` where one went
    down or came up there, numbered as a browser numbers them, 0 the main
    one and 2 the second; ``{"type": "wheel", "delta_x", "delta_y"}`` in
    pixels, more than 0 to the right and down; ``{"type": "key", "key",
    "pressed"}`` with the key named as a browser names it;
    ``{"type": "view", "pixel_ratio"}`` with how many of the screen's pixels
    a unit of the sketch is shown with, which the frames from then on are
    drawn with; or ``{"type": "command", "name": "toggle" | "restart"}``.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from sigil._native import Image
from sigil.session import Drawn

__all__ = ["Preview", "WATCHED"]

#: How many seconds after pixels were last asked for a frame is still read
#: back as it is shown, so that whoever asked finds the next one ready.
WATCHED = 2.0

_PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>sigil</title>
<style>
  html, body { margin: 0; height: 100%; background: #0b0d10; color: #c9d1d9;
               font: 13px/1.4 ui-monospace, SFMono-Regular, Menlo, monospace; }
  body { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; }
  canvas:focus { outline: none; }
  canvas { max-width: 96vw; max-height: 84vh; box-shadow: 0 8px 40px #0008; background:
           repeating-conic-gradient(#1b1f24 0% 25%, #15181c 0% 50%) 50% / 20px 20px; }
  #bar { display: flex; gap: 16px; align-items: center; }
  button { font: inherit; color: inherit; background: #1b1f24; border: 1px solid #30363d;
           border-radius: 6px; padding: 3px 10px; cursor: pointer; }
  #error { white-space: pre-wrap; color: #ff9b8e; max-width: 96vw; max-height: 30vh; overflow: auto; }
</style></head>
<body>
<canvas id="frame" width="640" height="360" tabindex="0"></canvas>
<div id="bar"><span id="name"></span><span id="time"></span>
  <button id="toggle">pause</button><button id="restart">restart</button></div>
<div id="error"></div>
<script>
const canvas = document.getElementById("frame"), context = canvas.getContext("2d");
let status = {width: 640, height: 360}, after = 0;
let sending = Promise.resolve();
// One after another, since two sent at once may arrive in the other order.
function send(event) {
  sending = sending.then(() => fetch("/event", {method: "POST", body: JSON.stringify(event)}).catch(() => {}));
}
function place(event) {
  const box = canvas.getBoundingClientRect();
  return {x: (event.clientX - box.left) / box.width * status.width,
          y: (event.clientY - box.top) / box.height * status.height};
}
// The bit of each button among those held, and its number.
const BUTTONS = [[1, 0], [4, 1], [2, 2]];
let held = 0;
function pointer(event) {
  const at = {type: "pointer", ...place(event)};
  at.inside = event.type !== "pointerleave" && at.x >= 0 && at.y >= 0 && at.x <= status.width && at.y <= status.height;
  const turned = BUTTONS.filter(([bit]) => (event.buttons ^ held) & bit);
  held = event.buttons;
  for (const [bit, button] of turned) send({...at, button, pressed: Boolean(held & bit)});
  if (!turned.length) send(at);
}
for (const type of ["pointermove", "pointerup", "pointercancel", "pointerleave"]) canvas.addEventListener(type, pointer);
canvas.addEventListener("pointerdown", e => { canvas.focus(); canvas.setPointerCapture(e.pointerId); pointer(e); });
canvas.addEventListener("contextmenu", e => e.preventDefault());
canvas.addEventListener("wheel", e => { const line = e.deltaMode ? 40 : 1;
  send({type: "wheel", delta_x: e.deltaX * line, delta_y: e.deltaY * line}); e.preventDefault(); }, {passive: false});
canvas.addEventListener("keydown", e => { send({type: "key", key: e.key, pressed: true}); e.preventDefault(); });
canvas.addEventListener("keyup", e => send({type: "key", key: e.key, pressed: false}));
document.getElementById("toggle").onclick = () => send({type: "command", name: "toggle"});
document.getElementById("restart").onclick = () => send({type: "command", name: "restart"});
// How many of the screen's pixels a unit of the sketch is shown with, told once it has stood a moment.
let seen = 0, standing = 0;
function look() {
  const ratio = canvas.getBoundingClientRect().width * devicePixelRatio / status.width;
  if (!(ratio > 0) || ratio === seen) return;
  seen = ratio;
  clearTimeout(standing);
  standing = setTimeout(() => send({type: "view", pixel_ratio: ratio}), 200);
}
addEventListener("resize", look);
async function loop() {
  for (;;) {
    try {
      const response = await fetch("/frame?after=" + after);
      if (response.status === 200) {
        after = Number(response.headers.get("X-Frame"));
        status = JSON.parse(decodeURIComponent(response.headers.get("X-Status")));
        // Ahead of any picture, since a sheet too large for the device at its own size has none until this is told.
        canvas.style.aspectRatio = status.width + " / " + status.height;
        canvas.style.width = `min(96vw, ${status.width}px, ${84 * status.width / status.height}vh)`;
        look();
        const blob = await response.blob();
        if (blob.size) {
          const bitmap = await createImageBitmap(blob);
          if (canvas.width !== bitmap.width || canvas.height !== bitmap.height) {
            canvas.width = bitmap.width; canvas.height = bitmap.height;
          }
          context.clearRect(0, 0, canvas.width, canvas.height);
          context.drawImage(bitmap, 0, 0);
        }
        document.title = status.name + " · sigil";
        document.getElementById("name").textContent = status.name;
        document.getElementById("time").textContent = status.time.toFixed(2) + "s";
        document.getElementById("toggle").textContent = status.playing ? "pause" : "play";
        document.getElementById("error").textContent = status.error || "";
      }
    } catch (problem) {
      // The one that answers next may have been started anew, and was told nothing.
      seen = 0;
      await new Promise(done => setTimeout(done, 500));
    }
  }
}
loop();
</script></body></html>
"""


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    # Elsewhere this takes a port back at once from a server that has just
    # ended. On Windows it takes one from a server that is still listening,
    # and either then answers a browser.
    allow_reuse_address = os.name != "nt"

    def handle_error(self, request, client_address) -> None:
        # A viewer may go before it has its answer, and Windows has a name of its own for that.
        if not isinstance(sys.exception(), ConnectionError):
            super().handle_error(request, client_address)


class Preview:
    """Serves a running sketch to a browser on this machine.

    A frame is read back from the graphics device only for someone who
    asks for its pixels: while a browser is watching, as each frame is
    shown, and otherwise not at all. The first to ask after nobody was
    watching waits for the sketch's own thread to read the frame that
    stands, which it does the next time it asks for input. A frame on the
    device belongs to the thread that drew it, so the threads that answer
    requests never touch one: they are handed its size and its pixels, and
    encode them apart from the sketch's thread, which publishes the next
    frame meanwhile.
    """

    def __init__(self, port: int = 8765, address: str = "127.0.0.1"):
        self.closed = False
        self._ready = threading.Condition()
        self._index = 0
        # The frame on show, its size in pixels, and its pixels once somebody has wanted them.
        self._drawn: Drawn | None = None
        self._size: tuple[int, int] | None = None
        self._image: Image | None = None
        # When pixels were last asked for, and how many askers are waiting for them now.
        self._asked = float("-inf")
        self._asking = 0
        # The frame on show in each form asked for so far: encoded once, served to every asker.
        self._encoded: dict[str, bytes] = {}
        # Taken by whoever encodes, so that askers of one frame encode it once; publishing never waits on it.
        self._encoding = threading.Lock()
        self._status = "{}"
        self._events: list[dict] = []
        self._events_lock = threading.Lock()
        preview = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *arguments) -> None:
                pass

            def do_GET(self) -> None:
                parsed = urllib.parse.urlparse(self.path)
                if parsed.path == "/":
                    self._reply(200, "text/html; charset=utf-8", _PAGE.encode())
                elif parsed.path == "/frame":
                    query = urllib.parse.parse_qs(parsed.query)
                    preview._serve_frame(self, int(query.get("after", ["0"])[0]),
                                         query.get("pixels", ["png"])[0])
                else:
                    self._reply(404, "text/plain", b"not found")

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                try:
                    event = json.loads(self.rfile.read(length) or b"{}")
                except ValueError:
                    event = None
                if isinstance(event, dict):
                    with preview._events_lock:
                        preview._events.append(event)
                self._reply(204, "text/plain", b"")

            def _reply(self, code: int, kind: str, body: bytes, headers: dict | None = None) -> None:
                self.send_response(code)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                for name, value in (headers or {}).items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(body)

        self._server = _Server((address, port), Handler)
        self.address, self.port = self._server.server_address[:2]
        self.url = f"http://{self.address}:{self.port}/"
        self._thread = threading.Thread(target=self._server.serve_forever, name="sigil preview", daemon=True)
        self._thread.start()

    def _serve_frame(self, handler, after: int, form: str) -> None:
        if form not in ("png", "rgba8", "none"):
            handler._reply(400, "text/plain", b"pixels is png, rgba8 or none")
            return
        with self._ready:
            if form != "none":
                self._asked = time.monotonic()
                self._asking += 1
            try:
                self._ready.wait_for(lambda: self._index > after or self.closed, timeout=5.0)
                if self._index <= after:
                    handler._reply(204, "image/png", b"")
                    return
                if form != "none":
                    # The pixels of the frame that stands are read on the
                    # sketch's thread, which is told here that they are wanted.
                    self._ready.wait_for(lambda: self._image is not None or self._drawn is None or self.closed,
                                         timeout=5.0)
            finally:
                if form != "none":
                    self._asked = time.monotonic()
                    self._asking -= 1
            index, size, image, status = self._index, self._size, self._image, self._status
        body = b"" if form == "none" or image is None else self._encode(image, form)
        headers = {"X-Frame": str(index), "X-Status": urllib.parse.quote(status)}
        if form != "png" and size is not None:
            headers.update({"X-Width": str(size[0]), "X-Height": str(size[1])})
        handler._reply(200, "image/png" if form == "png" else "application/octet-stream", body, headers)

    def _encode(self, image: Image, form: str) -> bytes:
        """The pixels of ``image`` in ``form``, encoded once while it is the frame on show."""
        with self._encoding:
            with self._ready:
                body = self._encoded.get(form) if image is self._image else None
            if body is None:
                body = bytes(image.to_png() if form == "png" else image.rgba8())
                with self._ready:
                    if image is self._image:
                        self._encoded[form] = body
        return body

    def _watched(self) -> bool:
        """Whether someone is asking for pixels, or was a moment ago."""
        return self._asking > 0 or time.monotonic() - self._asked <= WATCHED

    def show(self, drawn: Drawn | None, status: dict) -> None:
        """Publishes a frame, or with none the status alone over the frame that stands."""
        text = json.dumps(status)
        with self._ready:
            if drawn is None and text == self._status:
                return
            if drawn is not None:
                self._drawn = drawn
                self._size = (drawn.width, drawn.height)
                # Pixels that are already here cost nothing to keep.
                self._image = drawn.image() if drawn.texture is None or self._watched() else None
                self._encoded = {}
            self._status = text
            self._index += 1
            self._ready.notify_all()

    def events(self) -> list[dict]:
        with self._ready:
            if self._image is None and self._drawn is not None and self._asking:
                self._image = self._drawn.image()
                self._ready.notify_all()
        with self._events_lock:
            events, self._events = self._events, []
        return events

    def close(self) -> None:
        self.closed = True
        with self._ready:
            self._ready.notify_all()
        self._server.shutdown()
        self._server.server_close()
