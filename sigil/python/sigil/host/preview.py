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
    ``playing``, ``generation`` and ``error``. The body is a PNG. With
    ``&pixels=rgba8`` it is instead the frame's pixels, four bytes each,
    row after row from the top, colour not multiplied by alpha, with
    ``X-Width`` and ``X-Height`` their counts. The body is empty when
    only the status changed and no frame has been drawn yet.
``POST /event``
    Takes one JSON object: ``{"type": "pointer", "x", "y", "pressed",
    "inside"}`` in the sketch's units, ``{"type": "key", "key",
    "pressed"}`` with the key named as a browser names it, or
    ``{"type": "command", "name": "toggle" | "restart"}``.
"""

from __future__ import annotations

import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .._native import Image

__all__ = ["Preview"]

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
function send(event) {
  fetch("/event", {method: "POST", body: JSON.stringify(event)}).catch(() => {});
}
function place(event) {
  const box = canvas.getBoundingClientRect();
  return {x: (event.clientX - box.left) / box.width * status.width,
          y: (event.clientY - box.top) / box.height * status.height};
}
let held = false;
canvas.addEventListener("pointermove", e => send({type: "pointer", ...place(e), pressed: held}));
canvas.addEventListener("pointerdown", e => { held = true; canvas.focus();
  send({type: "pointer", ...place(e), pressed: true}); });
window.addEventListener("pointerup", e => { if (held) { held = false;
  send({type: "pointer", ...place(e), pressed: false}); } });
canvas.addEventListener("pointerleave", e => send({type: "pointer", ...place(e), pressed: held, inside: false}));
canvas.addEventListener("keydown", e => { send({type: "key", key: e.key, pressed: true}); e.preventDefault(); });
canvas.addEventListener("keyup", e => send({type: "key", key: e.key, pressed: false}));
document.getElementById("toggle").onclick = () => send({type: "command", name: "toggle"});
document.getElementById("restart").onclick = () => send({type: "command", name: "restart"});
async function loop() {
  for (;;) {
    try {
      const response = await fetch("/frame?after=" + after);
      if (response.status === 200) {
        after = Number(response.headers.get("X-Frame"));
        status = JSON.parse(decodeURIComponent(response.headers.get("X-Status")));
        const blob = await response.blob();
        if (blob.size) {
          const bitmap = await createImageBitmap(blob);
          if (canvas.width !== bitmap.width || canvas.height !== bitmap.height) {
            canvas.width = bitmap.width; canvas.height = bitmap.height;
          }
          canvas.style.aspectRatio = status.width + " / " + status.height;
          canvas.style.width = "min(96vw, " + status.width + "px)";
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
      await new Promise(done => setTimeout(done, 500));
    }
  }
}
loop();
</script></body></html>
"""


class Preview:
    """Serves a running sketch to a browser on this machine."""

    def __init__(self, port: int = 8765, address: str = "127.0.0.1"):
        self.closed = False
        self._ready = threading.Condition()
        self._index = 0
        self._image: Image | None = None
        # The frame on show in each form asked for so far: encoded once, served to every asker.
        self._encoded: dict[str, bytes] = {}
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

        self._server = ThreadingHTTPServer((address, port), Handler)
        self._server.daemon_threads = True
        self.address, self.port = self._server.server_address[:2]
        self.url = f"http://{self.address}:{self.port}/"
        self._thread = threading.Thread(target=self._server.serve_forever, name="sigil preview", daemon=True)
        self._thread.start()

    def _serve_frame(self, handler, after: int, form: str) -> None:
        if form not in ("png", "rgba8"):
            handler._reply(400, "text/plain", b"pixels is png or rgba8")
            return
        with self._ready:
            self._ready.wait_for(lambda: self._index > after or self.closed, timeout=5.0)
            if self._index <= after:
                handler._reply(204, "image/png", b"")
                return
            index, image, status = self._index, self._image, self._status
            if image is None:
                body = b""
            elif form in self._encoded:
                body = self._encoded[form]
            else:
                body = self._encoded[form] = bytes(image.to_png() if form == "png" else image.rgba8())
        headers = {"X-Frame": str(index), "X-Status": urllib.parse.quote(status)}
        if form == "rgba8" and image is not None:
            headers.update({"X-Width": str(image.width), "X-Height": str(image.height)})
        try:
            handler._reply(200, "image/png" if form == "png" else "application/octet-stream", body, headers)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def show(self, image: Image | None, status: dict) -> None:
        """Publishes a frame, or with no image the status alone over the frame that stands."""
        text = json.dumps(status)
        with self._ready:
            if image is None and text == self._status:
                return
            if image is not None:
                self._image = image
                self._encoded = {}
            self._status = text
            self._index += 1
            self._ready.notify_all()

    def events(self) -> list[dict]:
        with self._events_lock:
            events, self._events = self._events, []
        return events

    def close(self) -> None:
        self.closed = True
        with self._ready:
            self._ready.notify_all()
        self._server.shutdown()
        self._server.server_close()
