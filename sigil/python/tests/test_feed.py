import base64
import gc
import hashlib
import os
import socket
import struct
import threading
import time
import urllib.request
from urllib.parse import urlsplit

import pytest

from sigil import _lines
from sigil.feed import Feed, OscMessage, json_lines, osc
from sigil.live import Live

LOOPBACK = "udp://127.0.0.1:0"


def until(told, what):
    """Waits for ``told()`` to answer something, as a sketch would by asking every frame, and gives the answer."""
    deadline = time.monotonic() + 5.0
    while not (answer := told()):
        assert time.monotonic() < deadline, f"{what} did not happen"
        time.sleep(0.005)
    return answer


def collected(feed, count):
    """The next ``count`` messages of a feed."""
    messages = []
    until(lambda: messages.extend(feed.read()) or len(messages) >= count, f"{count} messages arriving")
    return messages


def send(feed, *datagrams):
    where = urlsplit(feed.url)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
        for datagram in datagrams:
            sender.sendto(datagram, (where.hostname, where.port))


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as one:
        one.bind(("127.0.0.1", 0))
        return one.getsockname()[1]


def post(port, *numbers):
    """Sends numbers to a port of this machine, and gives the thread that listens there the time to take them."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sending:
        for number in numbers:
            sending.sendto(b"%d" % number, ("127.0.0.1", port))
    time.sleep(0.02)


def threads():
    return [thread for thread in threading.enumerate() if thread.name.startswith("sigil feed")]


@pytest.fixture(autouse=True)
def nothing_is_left_running():
    yield
    gc.collect()
    until(lambda: not threads(), "every feed's thread ending")


@pytest.fixture
def server():
    """A server on a port the system picks, and the port."""
    with socket.create_server(("127.0.0.1", 0)) as listening:
        listening.settimeout(5.0)
        yield listening, listening.getsockname()[1]


def test_a_feed_reads_every_message_once_and_keeps_the_newest():
    with Feed(LOOPBACK) as feed:
        assert feed.open and feed.error is None
        assert feed.latest is None and feed.read() == []
        before = time.time()
        send(feed, b'{"level": 1}', b'{"level": 2}', b'{"level": 3}')
        messages = collected(feed, 3)
        assert [message.data["level"] for message in messages] == [1, 2, 3]
        assert feed.latest is messages[-1] and feed.read() == []
        assert before - 1 <= messages[0].time_stamp <= time.time() + 1
        assert messages[0].origin.startswith("udp://127.0.0.1:")

        # Reading only the newest leaves the others to be read.
        send(feed, b"4", b"5")
        until(lambda: feed.latest.data == 5, "the newest arriving")
        assert [message.data for message in feed.read()] == [4, 5]
    assert not feed.open and feed.latest.data == 5


def test_a_feed_keeps_the_newest_messages_a_sketch_has_not_read():
    with Feed(LOOPBACK, capacity=3) as feed:
        send(feed, *(b"%d" % number for number in range(10)))
        until(lambda: feed.latest and feed.latest.data == 9, "the last message arriving")
        assert [message.data for message in feed.read()] == [7, 8, 9]


def counts(feed):
    return feed.received, feed.dropped, feed.undecodable


def test_a_feed_counts_what_it_received_and_what_of_that_was_dropped_or_could_not_be_decoded():
    sent = []

    def source(arrive):
        sent.append(arrive)
        return lambda: None

    def arrive(*messages):
        for message in messages:
            sent[0](message)

    with Feed(source, decode=json_lines, capacity=3) as feed:
        assert counts(feed) == (0, 0, 0)
        arrive(b"1", b"2")
        # It counts what waits to be read too, and no message twice however often it is asked.
        assert counts(feed) == counts(feed) == (2, 0, 0) and len(feed.read()) == 2
        with pytest.warns(UserWarning, match="could not be read"):
            arrive(b"3", b"{oops", b"4")
            assert counts(feed) == (5, 0, 1)
        # Those that came since any was read are dropped past three, whether anything was asked meanwhile or not.
        arrive(b"5", b"6")
        assert counts(feed) == (7, 1, 1) and [message.data for message in feed.read()] == [4, 5, 6]
        arrive(*(b"%d" % number for number in range(10)))
        assert counts(feed) == (17, 8, 1) and [message.data for message in feed.read()] == [7, 8, 9]
        # One that is made several of is as many, and what is read is what is neither dropped nor undecodable.
        arrive(b"10\n11")
        assert len(feed.read()) == 2 and counts(feed) == (19, 8, 1)


def test_data_is_json_or_text_or_bytes_or_what_decode_answers():
    sent = {b'{"a": [1, null]}': {"a": [1, None]}, b"2.5": 2.5, b"hello": "hello", b"NaN": "NaN", b"{oops": "{oops",
            "\u00e9t\u00e9".encode(): "\u00e9t\u00e9", b"\xff\x00": b"\xff\x00", b"": ""}
    with Feed(LOOPBACK) as feed:
        send(feed, *sent)
        assert [message.data for message in collected(feed, len(sent))] == list(sent.values())
    with Feed(LOOPBACK, decode=lambda raw: struct.unpack("<2f", raw)) as feed:
        send(feed, struct.pack("<2f", 0.5, 1.5))
        assert collected(feed, 1)[0].data == (0.5, 1.5)
    with Feed(LOOPBACK, decode=json_lines) as feed:
        send(feed, b"1\n\n[2, 3]\n")
        assert [message.data for message in collected(feed, 2)] == [1, [2, 3]]


def test_a_message_that_cannot_be_read_is_passed_over_and_said():
    with Feed(LOOPBACK, decode=json_lines) as feed:
        send(feed, b"1")
        collected(feed, 1)
        send(feed, b"2\nnot json")
        with pytest.warns(UserWarning, match="could not be read"):
            until(lambda: feed.read() or feed.error, "the message being refused")
        assert feed.latest.data == 1 and feed.open and "JSONDecodeError" in feed.error
        send(feed, b"3")
        assert collected(feed, 1)[0].data == 3 and feed.error is None


def text(value):
    raw = value.encode() + b"\0"
    return raw + b"\0" * (-len(raw) % 4)


def bundle(*packets):
    return text("#bundle") + struct.pack(">Q", 1) + b"".join(struct.pack(">I", len(one)) + one for one in packets)


def test_osc_reads_every_type_of_argument_and_the_messages_of_a_bundle():
    level = text("/mixer/1/level") + text(",f") + struct.pack(">f", 0.5)
    assert list(osc(level)) == [OscMessage("/mixer/1/level", (0.5,))]
    assert list(osc(text("/go"))) == list(osc(text("/go") + text(","))) == [OscMessage("/go", ())]

    everything = (text("/all") + text(",ihdsbcrmtTFNI[i[s]]") + struct.pack(">iqd", -7, 1 << 40, 0.1) + text("four")
                  + struct.pack(">I", 5) + b"12345\0\0\0" + struct.pack(">I", ord("k")) + bytes((255, 128, 0, 64))
                  + bytes((0, 0x90, 60, 127)) + struct.pack(">Q", (2_208_988_800 + 10) << 32 | 1 << 31)
                  + struct.pack(">i", 1) + text("two"))
    (address, arguments), = osc(everything)
    assert address == "/all"
    assert arguments == (-7, 1 << 40, 0.1, "four", b"12345", "k", (255, 128, 0, 64), (0, 0x90, 60, 127), 10.5,
                         True, False, None, True, (1, ("two",)))

    assert [message.address for message in osc(bundle(text("/a"), bundle(text("/b"), level), text("/c")))] == [
        "/a", "/b", "/mixer/1/level", "/c"]


def test_osc_refuses_a_packet_that_is_not_one():
    level = text("/level") + text(",f") + struct.pack(">f", 0.5)
    deep = text("/a")
    for _ in range(40):
        deep = bundle(deep)
    broken = [b"", b"/no end", b"level\0\0\0", text("/a") + text("f"), text("/a") + text(",?"), level[:-2],
              text("/a") + text(",b") + struct.pack(">I", 1 << 31), text("/a") + text(",[i") + b"\0\0\0\1",
              text("/a") + text(",]"), text("/a") + text("," + "[" * 40), bundle(level)[:-4],
              text("#bundle") + b"\0" * 8 + b"\0\0\0\0", deep]
    for packet in broken:
        with pytest.raises(ValueError):
            list(osc(packet))


def test_a_tcp_feed_reads_each_line_and_calls_again_when_the_server_goes(server):
    listening, port = server
    with Feed(f"tcp://127.0.0.1:{port}") as feed:
        called, _ = listening.accept()
        with called:
            called.sendall(b'{"at": 1}\r\n\n{"at"')
            assert collected(feed, 1)[0].data == {"at": 1}
            called.sendall(b": 2}\nnot ended")
            assert collected(feed, 1)[0].data == {"at": 2}
            assert feed.open and feed.latest.origin == f"tcp://127.0.0.1:{port}"
        until(lambda: not feed.open, "the feed closing with its server")
        assert "closed" in feed.error
        called, _ = listening.accept()
        with called:
            called.sendall(b"3\n")
            assert collected(feed, 1)[0].data == 3
            assert feed.open and feed.error is None


def test_a_stream_is_cut_where_its_delimiter_says_or_left_to_decode(server):
    listening, port = server
    for delimiter, chunks, whole in ((b"\r\n\r\n", (b"one\r\n", b"\r", b"\ntwo\nlines\r\n\r\n"), ["one", "two\nlines"]),
                                     (None, (b"\x01\x02",), ["\x01\x02"])):
        with Feed(f"tcp://127.0.0.1:{port}", delimiter=delimiter) as feed:
            called, _ = listening.accept()
            with called:
                called.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                for chunk in chunks:
                    called.sendall(chunk)
                assert [message.data for message in collected(feed, len(whole))] == whole


def frame(kind, payload, last=True):
    """A frame as a server sends it."""
    length = len(payload)
    size = (bytes((length,)) if length < 126 else b"\x7e" + struct.pack(">H", length) if length < 1 << 16
            else b"\x7f" + struct.pack(">Q", length))
    return bytes(((0x80 if last else 0) | kind,)) + size + payload


def exactly(called, count):
    taken = b""
    while len(taken) < count:
        chunk = called.recv(count - len(taken))
        assert chunk, "the feed closed early"
        taken += chunk
    return taken


def client_frame(called):
    """The kind and the payload of the next frame the feed sends, which is masked."""
    first, length = exactly(called, 2)
    assert length & 0x80
    mask = exactly(called, 4)
    payload = exactly(called, length & 0x7F)
    return first & 0x0F, bytes(byte ^ mask[index % 4] for index, byte in enumerate(payload))


def answer(listening, status="101 Switching Protocols", then=b""):
    """Takes a WebSocket call and answers it; gives the connection and the request."""
    called, _ = listening.accept()
    called.settimeout(5.0)
    request = b""
    while b"\r\n\r\n" not in request:
        request += called.recv(4096)
    key = next(line.split(b": ")[1] for line in request.split(b"\r\n") if line.startswith(b"Sec-WebSocket-Key"))
    accept = base64.b64encode(hashlib.sha1(key + b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest())
    called.sendall(f"HTTP/1.1 {status}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n".encode()
                   + b"Sec-WebSocket-Accept: " + accept + b"\r\n\r\n" + then)
    return called, request.decode()


def test_a_websocket_feed_reads_messages_answers_pings_and_says_when_it_closes(server):
    listening, port = server
    with Feed(f"ws://127.0.0.1:{port}/sky?scene=2") as feed:
        called, request = answer(listening, then=frame(1, b'{"first": true}'))
        with called:
            assert request.startswith("GET /sky?scene=2 HTTP/1.1\r\n") and f"Host: 127.0.0.1:{port}\r\n" in request
            assert collected(feed, 1)[0].data == {"first": True}
            assert feed.open and feed.latest.origin == f"ws://127.0.0.1:{port}"

            long, longer = "a" * 300, "b" * 70_000
            called.sendall(frame(1, b"[1, ", last=False) + frame(9, b"there?") + frame(0, b"2]")
                           + frame(2, b"\xff\x00") + frame(1, long.encode()) + frame(1, longer.encode()))
            assert client_frame(called) == (10, b"there?")
            assert [message.data for message in collected(feed, 4)] == [[1, 2], b"\xff\x00", long, longer]
            feed.close()
            assert client_frame(called) == (8, struct.pack(">H", 1000))
    assert not feed.open


def test_a_websocket_server_that_refuses_is_said_and_called_again(server):
    listening, port = server
    with Feed(f"ws://127.0.0.1:{port}/") as feed:
        answer(listening, "404 Not Found")[0].close()
        assert "404 Not Found" in until(lambda: feed.error, "the refusal being said") and not feed.open
        called, _ = answer(listening)
        with called:
            until(lambda: feed.open, "the feed opening")
            called.sendall(frame(8, struct.pack(">H", 1001)))
            assert client_frame(called) == (8, struct.pack(">H", 1001))
            until(lambda: not feed.open, "the feed closing with its server")


def test_a_file_is_read_at_once_and_followed_as_it_grows(tmp_path):
    path = tmp_path / "levels of today.jsonl"
    path.write_text("1\n2\nnot en", encoding="utf-8")
    with Feed(path.as_uri()) as feed:
        # What the file holds is there before the first frame, whatever the machine.
        assert [message.data for message in feed.read()] == [1, 2]
        with path.open("a", encoding="utf-8") as file:
            file.write('ded\n{"three": 3}\n')
        assert [message.data for message in collected(feed, 2)] == ["not ended", {"three": 3}]
        # One written anew is read again, whether it came out shorter, as long or longer.
        for written in (["4"], ["5"], ["6", "seven", "8" * 40], ["9", "ten", "8" * 40, "11"]):
            path.write_text("\n".join(written) + "\n", encoding="utf-8")
            assert [str(message.data) for message in collected(feed, len(written))] == written

def test_the_last_line_of_a_file_needs_no_end_once_the_file_stands_still(tmp_path, monkeypatch):
    path = tmp_path / "recording.jsonl"
    path.write_text("1\n2", encoding="utf-8")
    os.utime(path, (1e9, 1e9))
    monkeypatch.chdir(tmp_path)
    with Feed("file:recording.jsonl") as feed:
        # A recording that was finished long ago is all there before the first frame.
        assert [message.data for message in feed.read()] == [1, 2]
        with path.open("a", encoding="utf-8") as file:
            file.write("\n3")
        assert [message.data for message in collected(feed, 1)] == [3]
        # The end that comes after is no message, and what follows it is one of its own.
        with path.open("a", encoding="utf-8") as file:
            file.write("\n4\n")
        assert [message.data for message in collected(feed, 1)] == [4]


def test_a_file_that_is_not_there_yet_is_read_once_it_is(tmp_path):
    with Feed((tmp_path / "later").as_uri()) as feed:
        assert not feed.open and "No such file" in feed.error
        (tmp_path / "later").write_text("5\n", encoding="utf-8")
        assert collected(feed, 1)[0].data == 5 and feed.open


@pytest.mark.filterwarnings("ignore:.*nturl2path:DeprecationWarning")
def test_a_file_is_opened_by_the_path_windows_has_for_it(tmp_path, monkeypatch):
    windows = pytest.importorskip("nturl2path")
    held = tmp_path / "held"
    held.write_text("1\n2\n", encoding="utf-8")
    opened = []

    def on_windows(path, mode):
        assert mode == "rb"
        opened.append(path)
        return held.open("rb")

    monkeypatch.setattr(urllib.request, "url2pathname", windows.url2pathname)
    monkeypatch.setattr(_lines, "open", on_windows, raising=False)
    for url, path in (("file:///C:/data/levels%20of%20today.jsonl", r"C:\data\levels of today.jsonl"),
                      ("file:C:/data/levels.jsonl", r"C:\data\levels.jsonl"), ("file:recordings/levels.jsonl", r"recordings\levels.jsonl"),
                      ("file://C:/data/levels.jsonl", r"C:\data\levels.jsonl"), ("file://localhost/C:/data/levels.jsonl", r"C:\data\levels.jsonl"),
                      ("file://server/share/levels.jsonl", r"\\server\share\levels.jsonl")):
        with Feed(url) as feed:
            assert [message.data for message in feed.read()] == [1, 2] and feed.open and {*opened} == {path}
        opened.clear()


@pytest.mark.skipif(os.name == "nt", reason="Windows opens a file of another machine by its path")
def test_a_file_of_another_machine_is_not_looked_for_on_this_one(tmp_path):
    (tmp_path / "levels").write_text("1\n", encoding="utf-8")
    with Feed(f"file://localhost{tmp_path}/levels") as feed:
        assert feed.open and feed.read()[0].data == 1
    with Feed(f"file://server{tmp_path}/levels") as feed:
        assert not feed.open and feed.error and not feed.read()


def test_an_address_nobody_can_listen_to_is_refused():
    for url in ("9000", "http://a/b", "udp://127.0.0.1", "tcp://:9000", "ws:///path", "file:", "udp://a:99999"):
        with pytest.raises(ValueError):
            Feed(url)
    for options in ({"capacity": 0}, {"delimiter": b""}):
        with pytest.raises(ValueError):
            Feed(LOOPBACK, **options)


def test_a_port_that_is_held_is_said_and_taken_once_it_is_free():
    with Feed(LOOPBACK) as holder:
        with pytest.warns(UserWarning, match="did not open"):
            feed = Feed(holder.url)
        assert holder.open and not feed.open and "listening there" in feed.error
    with feed:
        until(lambda: feed.open, "the port being taken")
        send(feed, b"1")
        assert collected(feed, 1)[0].data == 1 and feed.error is None


def test_a_feed_nothing_holds_is_closed():
    feed = Feed(LOOPBACK)
    url = feed.url
    del feed
    assert not threads()
    Feed(url).close()


SKETCH = """
from sigil import sketch
from sigil.feed import Feed

@sketch(size=(32, 32))
class Listens:
    def setup(self):
        self.feed = Feed("{url}")
        self.itself = self  # a cycle, which only the collector lets go
        self.levels = []

    def update(self):
        self.levels += [message.data for message in self.feed.read()]

    def draw(self):
        self.context.canvas.clear("{colour}")
"""


def test_a_sketch_that_never_closes_its_feed_runs_again_on_the_same_address(tmp_path):
    with Feed(LOOPBACK) as picked:
        url = picked.url
    path = tmp_path / "listens.py"
    path.write_text(SKETCH.format(url=url, colour="#000"), encoding="utf-8")
    gc.disable()  # so that nothing but opening the address again collects the cycle
    try:
        live = Live(path, target="cpu")
        first = live.session.instance.feed
        live.step(0.1)

        # Saving keeps the feed that is open, with the code changed under it.
        path.write_text(SKETCH.format(url=url, colour="#ffffff"), encoding="utf-8")
        assert live.poll() and live.error is None and live.session.instance.feed is first and first.open
        del first

        live.restart()
        feed = live.session.instance.feed
        assert feed.open and len(threads()) == 1
        send(feed, b"7")
        until(lambda: live.step(0.02) and live.session.instance.levels == [7], "the message reaching the sketch")
    finally:
        gc.enable()
    del feed
    live.session.finish()
