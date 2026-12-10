import pytest

from sigil import Graphics, Image, io, render_cpu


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


def test_an_image_is_a_paint_and_a_thing_to_draw():
    image = Image.from_rgba8(2, 1, bytes([255, 0, 0, 255, 0, 0, 255, 255]))
    pen = Graphics(8, 4)
    pen.image(image, 0, 0, 8, 4)
    drawn = render_cpu(pen.finish(), 8, 4)
    assert drawn.pixel(1, 2) == (255, 0, 0, 255) and drawn.pixel(6, 2) == (0, 0, 255, 255)
