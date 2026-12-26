import os
from io import BytesIO

import pytest

from sigil import Graphics, Image, _files, io, loader, render_cpu
from sigil.session import Session


def test_images_cross_to_and_from_arrays_pillow_and_files(tmp_path):
    numpy = pytest.importorskip("numpy")
    pillow = pytest.importorskip("PIL.Image")
    pixels = numpy.zeros((2, 3, 4), numpy.uint8)
    pixels[0, 1] = (255, 128, 0, 255)
    image = io.image(pixels)
    assert (image.width, image.height) == (3, 2) and image.pixel(1, 0) == (255, 128, 0, 255)
    assert (io.to_array(image) == pixels).all()

    forms = {
        "floats": io.image(pixels.astype(numpy.float32) / 255),
        "colour without alpha": io.image(pixels[:, :, :3]),
        "grey": io.image(pixels[:, :, 0]),
        "pillow": io.image(pillow.fromarray(pixels, "RGBA")),
        "png bytes": io.image(image.to_png()),
    }
    assert {name: form.pixel(1, 0) for name, form in forms.items()} == {
        "floats": (255, 128, 0, 255), "colour without alpha": (255, 128, 0, 255),
        "grey": (255, 255, 255, 255), "pillow": (255, 128, 0, 255), "png bytes": (255, 128, 0, 255),
    }
    assert io.to_pil(image).getpixel((1, 0)) == (255, 128, 0, 255)

    for name in ("still.png", "still.jpg"):
        io.save(image, tmp_path / name)
        assert io.image(tmp_path / name).width == 3
    with pytest.raises(TypeError, match="an image is read from"):
        io.image(3.5)


def test_an_array_of_values_is_shown_in_the_colors_it_is_given():
    numpy = pytest.importorskip("numpy")

    def row(values, *colors):
        shown = io.image(numpy.array([values]), colors=colors)
        return [shown.pixel(x, 0) for x in range(shown.width)]

    assert row([-1.0, 0.0, 0.5, 1.0, 2.0], "black", "#ff8000") == [
        (0, 0, 0, 255), (0, 0, 0, 255), (128, 64, 0, 255), (255, 128, 0, 255), (255, 128, 0, 255)]
    # Whole numbers run to 255, a colour stands where it says, and one that fades keeps its hue.
    assert row([0, 51, 255], "red", ("lime", 0.2), "blue") == [(255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255)]
    assert row([0.0, 0.5], "transparent", (1.0, 0.0, 0.0)) == [(0, 0, 0, 0), (255, 0, 0, 128)]
    with pytest.raises(ValueError, match="'colors' are what an array of height x width"):
        io.image(numpy.zeros((2, 2, 3)), colors=("black", "white"))
    with pytest.raises(TypeError, match="not Image"):
        io.image(Image.from_rgba8(1, 1, bytes(4)), colors=("black", "white"))
    with pytest.raises(ValueError, match="at least two"):
        io.image(numpy.zeros((2, 2)), colors=("black",))


def test_an_image_is_encoded_in_a_format_at_a_quality(tmp_path):
    numpy = pytest.importorskip("numpy")
    pytest.importorskip("PIL.Image")
    down, across = numpy.indices((64, 64))
    pixels = numpy.stack([across * 4, down * 4, (across * down) % 256, numpy.full((64, 64), 255)], axis=2)
    source = io.image(pixels.astype(numpy.uint8))

    starts = {"png": b"\x89PNG", "jpeg": b"\xff\xd8\xff", "webp": b"RIFF"}
    for name, start in starts.items():
        fine, coarse = io.encode(source, name, quality=0.9), io.encode(source, name, quality=0.2)
        assert fine.startswith(start) and io.image(coarse).width == 64
        assert fine == coarse if name == "png" else len(coarse) < len(fine)
        # A file holds what it is encoded as, by the ending of its name.
        io.save(source, tmp_path / f"still.{name}", quality=0.2)
        assert (tmp_path / f"still.{name}").read_bytes() == coarse
    assert io.encode(source) == source.to_png()
    assert io.image(io.encode(source, "webp", quality=1)) == source != io.image(io.encode(source, "webp", quality=0.99))

    clear = Image.from_rgba8(8, 8, bytes([255, 255, 255, 0]) * 64)
    assert io.image(io.encode(clear, "jpeg")).pixel(4, 4) == (0, 0, 0, 255)
    with pytest.raises(ValueError, match="'quality'"):
        io.encode(source, "jpeg", quality=24)
    with pytest.raises(ValueError, match="'heic2' is not a format"):
        io.encode(source, "heic2")
    with pytest.raises(ValueError, match="ends in its format"):
        io.save(source, tmp_path / "still")


def test_a_difference_is_how_many_pixels_differ_by_how_much_and_where_the_most(tmp_path):
    numpy = pytest.importorskip("numpy")
    reference = numpy.full((4, 5, 4), 200, numpy.uint8)
    candidate = reference.copy()
    candidate[1, 3] = (200, 190, 203, 200)
    candidate[2, 0, 3] = 255
    candidate[3, 4, 3] = 145
    one, other = io.image(reference), io.image(candidate)
    # Down and then across: of two as wide apart, the first.
    assert io.difference(one, other) == io.difference(other, one) == (3, 55, 0, 2)
    assert io.difference(one, other, channels="rgb") == (1, 10, 3, 1)
    assert io.difference(one, other, channels="b") == (1, 3, 3, 1)
    assert io.difference(one, other, tolerance=10) == (2, 55, 0, 2)
    # What is within the tolerance is told and not counted, and where nothing differs there is no place.
    assert io.difference(one, other, tolerance=55) == (0, 55, 0, 2)
    assert io.difference(one, one) == io.Difference(0, 0, None, None)
    # A picture is compared with a file or an array as it is with an image.
    io.save(one, tmp_path / "still.png")
    assert io.difference(tmp_path / "still.png", candidate).differing == 3
    with pytest.raises(ValueError, match="the reference is 5 by 4 pixels and the candidate 4 by 4"):
        io.difference(one, candidate[:, :4])
    for channels in ("rgbx", "", 3):
        with pytest.raises(ValueError, match="'channels' takes the letters"):
            io.difference(one, other, channels=channels)
    for tolerance in (-1, 256):
        with pytest.raises(ValueError, match="'tolerance' is at"):
            io.difference(one, other, tolerance=tolerance)


def test_an_image_is_a_paint_and_a_thing_to_draw():
    image = Image.from_rgba8(2, 1, bytes([255, 0, 0, 255, 0, 0, 255, 255]))
    pen = Graphics(8, 4)
    pen.image(image, 0, 0, 8, 4)
    drawn = render_cpu(pen.finish(), 8, 4)
    assert drawn.pixel(1, 2) == (255, 0, 0, 255) and drawn.pixel(6, 2) == (0, 0, 255, 255)


def test_an_images_pixels_are_read_from_any_buffer_of_bytes_and_encoding_one_lets_other_threads_run():
    import array
    import pickle
    import sys
    import threading
    import time

    numpy = pytest.importorskip("numpy")
    pixels = bytes([255, 0, 0, 255, 0, 0, 255, 128])
    given = {
        "bytes": pixels, "bytearray": bytearray(pixels), "memoryview": memoryview(pixels),
        "array": array.array("B", pixels), "numpy": numpy.frombuffer(pixels, numpy.uint8).reshape(1, 2, 4),
        # A buffer and nothing else: it cannot be read one number at a time.
        "buffer alone": pickle.PickleBuffer(pixels), "list": list(pixels),
    }
    expected = Image.from_rgba8(2, 1, pixels)
    assert {name: Image.from_rgba8(2, 1, data) == expected for name, data in given.items()} == dict.fromkeys(given, True)
    with pytest.raises(TypeError, match="an image's pixels are bytes, or a buffer or sequence of numbers"):
        Image.from_rgba8(2, 1, "pixels")

    # Another thread counts while it holds the interpreter. Switching is left
    # to the threads themselves, so it counts while the image is encoded only
    # if encoding lets it go.
    large = Image.from_rgba8(1024, 1024, bytes(range(256)) * 4 * 4096)
    counted, stop = [0], threading.Event()

    def count():
        while not stop.is_set():
            counted[0] += 1
            time.sleep(0)

    interval = sys.getswitchinterval()
    sys.setswitchinterval(1000.0)
    counter = threading.Thread(target=count)
    try:
        counter.start()
        before = counted[0]
        large.to_png()
        during = counted[0] - before
    finally:
        stop.set()
        sys.setswitchinterval(interval)
        counter.join()
    assert during > 0


def test_a_format_is_named_as_a_file_ends_too_and_a_lossless_webp_keeps_what_does_not_show():
    source = Image.from_rgba8(2, 1, bytes([200, 100, 50, 0, 1, 2, 3, 255]))
    assert io.encode(source, "jpg") == io.encode(source, "jpeg")
    with pytest.raises(TypeError, match="'format' takes the name of a format"):
        io.encode(source, 3)
    pillow = pytest.importorskip("PIL.Image")
    decoded = pillow.open(BytesIO(io.encode(source, "webp", quality=1)))
    assert decoded.convert("RGBA").tobytes() == source.rgba8()


def test_a_format_is_named_as_a_canvas_names_it_too():
    pytest.importorskip("PIL.Image")
    source = Image.from_rgba8(2, 1, bytes([200, 100, 50, 255, 1, 2, 3, 255]))
    for name in ("png", "jpeg", "webp"):
        expected = io.encode(source, name)
        assert io.encode(source, f"image/{name}") == io.encode(source, f"IMAGE/{name.upper()}") == expected
    with pytest.raises(ValueError, match="'image/heic2' is not a format"):
        io.encode(source, "image/heic2")


# -- files ---------------------------------------------------------------------


def dyed(path, *pixel, written=0):
    """Writes a picture of one colour, as if at a time of its own."""
    io.save(Image.from_rgba8(2, 2, bytes([*pixel, 255]) * 4), path)
    os.utime(path, (1_000_000 + written, 1_000_000 + written))
    return path


def test_twenty_images_of_one_file_read_it_once_and_again_when_it_has_changed(tmp_path, monkeypatch):
    reads, read = [], io._bytes
    monkeypatch.setattr(io, "_bytes", lambda path: reads.append(path) or read(path))
    path = dyed(tmp_path / "dot.png", 255, 0, 0)
    monkeypatch.chdir(tmp_path)
    pictures = [io.image(named) for named in (path, str(path), "dot.png", "./dot.png") for _ in range(5)]
    assert len(reads) == 1 and all(picture is pictures[0] for picture in pictures)
    dyed(path, 0, 0, 255, written=5)
    assert [io.image(path).pixel(0, 0) for _ in range(3)] == [(0, 0, 255, 255)] * 3 and len(reads) == 2
    # One that cannot be read is not taken for one that was.
    path.write_bytes(b"no picture")
    for _ in range(2):
        with pytest.raises(Exception, match="cannot identify|Pillow"):
            io.image(path)
    path.unlink()
    with pytest.raises(FileNotFoundError):
        io.image(path)


def test_what_is_kept_of_files_is_what_was_asked_for_last_up_to_a_weight(tmp_path):
    kept, reads = _files.Kept(10, len), []

    def get(name, how=None):
        path = tmp_path / name
        return kept.get(str(path), lambda: reads.append(name) or path.read_bytes(), how)

    for name, size in (("a", 4), ("b", 4), ("c", 4), ("huge", 50)):
        (tmp_path / name).write_bytes(b"x" * size)
    get("a"), get("b"), get("a"), get("c")
    assert reads == ["a", "b", "c"]
    # The one asked for longest ago made room.
    get("a"), get("c"), get("b")
    assert reads == ["a", "b", "c", "b"]
    # Read in another way is another; and the last is kept whatever it weighs.
    get("b", how="aloud"), get("huge"), get("huge")
    assert reads == ["a", "b", "c", "b", "b", "huge"]


@pytest.mark.parametrize("declared", ["""
def shown():
    return box(image("photo/dot.png", width=20, height=20))
""", """
class Shown:
    def draw(self):
        return box(image("photo/dot.png", width=20, height=20))
"""], ids=["function", "class"])
def test_a_relative_path_starts_from_the_sketchs_own_file_and_then_from_the_working_folder(tmp_path, monkeypatch, declared):
    for folder in ("sketch/photo", "work/photo"):
        (tmp_path / folder).mkdir(parents=True)
    dyed(tmp_path / "sketch/photo/dot.png", 255, 0, 0)
    dyed(tmp_path / "work/photo/dot.png", 0, 0, 255)
    monkeypatch.chdir(tmp_path / "work")
    source = "from sigil import io, sketch\nfrom sigil.elements import box, image\nTOP = io.image('photo/dot.png')\n@sketch(size=(20, 20))"
    path = tmp_path / "sketch/shown.py"
    path.write_text(source + declared, encoding="utf-8")
    read = loader.load(path)
    assert read.namespace["TOP"].pixel(0, 0) == (255, 0, 0, 255)
    assert Session(read).render().pixel(5, 5) == (255, 0, 0, 255)
    # No sketch runs here, so the path is as it is anywhere in Python.
    assert io.image("photo/dot.png").pixel(0, 0) == (0, 0, 255, 255)
    (tmp_path / "sketch/photo/dot.png").unlink()
    assert Session(loader.load(path)).render().pixel(5, 5) == (0, 0, 255, 255)
    (tmp_path / "work/photo/dot.png").unlink()
    with pytest.raises(FileNotFoundError, match="No such file beside the sketch, in .*sketch, nor in the working folder: 'photo/dot.png'"):
        Session(loader.load(path)).render()
