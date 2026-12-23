"""A sheet of pictures read by what TexturePacker and Aseprite write beside it."""

import json

import numpy
import pytest

from sigil import Image, fills, io
from sigil.fills import Spritesheet


def sheet(columns=4, rows=2, side=2):
    """Cells ``side`` pixels across, each filled with the number of its place."""
    places = numpy.arange(columns * rows, dtype=numpy.uint8).reshape(rows, columns)
    return io.image(numpy.kron(places, numpy.ones((side, side), numpy.uint8)))


def cell(index, columns=4, side=2):
    return {"x": index % columns * side, "y": index // columns * side, "w": side, "h": side}


def shown(run):
    """The place on the sheet of each picture of a run."""
    return [picture.pixel(0, 0)[0] for picture in run]


def test_the_frames_of_texture_packer_are_runs_by_the_names_and_numbers_they_have():
    # The numbers are out of order on the sheet, and one is written with fewer digits than the others.
    names = ["walk_02.png", "walk_10.png", "walk_1.png", "enemies/idle-01.png", "enemies/idle-02.png", "logo.png"]
    described = {"frames": {name: {"frame": cell(index), "rotated": False, "trimmed": False}
                            for index, name in enumerate(names)},
                 "meta": {"app": "https://www.codeandweb.com/texturepacker", "size": {"w": 8, "h": 4}, "scale": "1"}}
    read = Spritesheet(sheet(), described)
    assert {name: shown(run) for name, run in read.animations.items()} == {
        "walk": [2, 0, 1], "enemies/idle": [3, 4], "logo": [5]}
    assert list(read.frames) == names and read.frames["logo.png"].pixel(1, 1)[0] == 5
    # The same as a list, and as the text of the file.
    listed = {"frames": [{"filename": name, **entry} for name, entry in described["frames"].items()]}
    for other in (listed, json.dumps(described), json.dumps(listed).encode()):
        assert Spritesheet(sheet(), other).animations == read.animations
    # Runs the file itself names are the ones there are.
    named = Spritesheet(sheet(), {**described, "animations": {"stroll": ["walk_1.png", "walk_02.png"]}})
    assert {name: shown(run) for name, run in named.animations.items()} == {"stroll": [2, 0]}


def test_the_tags_of_aseprite_are_runs_played_the_way_each_says():
    tags = [("open", 0, 3, "forward"), ("shut", 4, 7, "reverse"), ("sway", 0, 3, "pingpong"),
            ("rock", 4, 6, "pingpong_reverse"), ("still", 5, 5, "pingpong"), ("pair", 0, 1, "pingpong")]
    frames = [{"filename": f"hero {index}.aseprite", "frame": cell(index), "duration": 100} for index in range(8)]
    described = {"frames": frames, "meta": {"size": {"w": 8, "h": 4}, "frameTags": [
        {"name": name, "from": first, "to": last, "direction": direction} for name, first, last, direction in tags]}}
    read = Spritesheet(sheet(), described)
    assert {name: shown(run) for name, run in read.animations.items()} == {
        "open": [0, 1, 2, 3], "shut": [7, 6, 5, 4], "sway": [0, 1, 2, 3, 2, 1], "rock": [6, 5, 4, 5], "still": [5],
        "pair": [0, 1]}
    # A file with no tags is one run, by the name of the file, or "all" where its frames have only numbers.
    untagged = {"frames": frames, "meta": {"frameTags": []}}
    assert shown(Spritesheet(sheet(), untagged).animations["hero"]) == list(range(8))
    numbered = {"frames": [{**frame, "filename": str(index)} for index, frame in enumerate(frames)]}
    assert shown(Spritesheet(sheet(), numbered).animations["all"]) == list(range(8))


def test_a_run_is_asked_for_by_the_number_of_the_frame_and_goes_round():
    read = Spritesheet(sheet(), {"frames": {f"walk{index}": {"frame": cell(index)} for index in range(4)}})
    assert [read.frame("walk", index).pixel(0, 0)[0] for index in (0, 1.9, 3, 4, 6, -1)] == [0, 1, 3, 0, 2, 3]
    # The same picture each time, which the device is given once.
    assert read.frame("walk", 6) is read.frame("walk", 2) and read.frame("walk") is read.frames["walk0"]
    with pytest.raises(ValueError, match="'run' is not a run of this sheet, which has walk"):
        read.frame("run", 0)
    with pytest.raises(ValueError, match=r"'walk0' is not a run .* it is one picture, which is frames\['walk0'\]"):
        read.frame("walk0")


def test_a_picture_turned_and_trimmed_to_fit_the_sheet_is_upright_and_whole_again():
    whole = numpy.zeros((6, 7, 4), numpy.uint8)
    whole[2:4, 1:6] = numpy.random.default_rng(1).integers(1, 256, (2, 5, 4), dtype=numpy.uint8)
    trimmed = whole[2:4, 1:6]
    placed = {"trimmed": True, "spriteSourceSize": {"x": 1, "y": 2, "w": 5, "h": 2}, "sourceSize": {"w": 7, "h": 6}}
    packed = numpy.zeros((9, 12, 4), numpy.uint8)
    packed[1:3, 1:6] = trimmed
    packed[3:8, 9:11] = numpy.rot90(trimmed, -1)  # a quarter clockwise
    read = Spritesheet(io.image(packed), {"frames": {
        "trimmed": {"frame": {"x": 1, "y": 1, "w": 5, "h": 2}, **placed},
        "turned": {"frame": {"x": 9, "y": 3, "w": 5, "h": 2}, "rotated": True},
        "both": {"frame": {"x": 9, "y": 3, "w": 5, "h": 2}, "rotated": True, **placed},
    }})
    assert (io.to_array(read.frames["trimmed"]) == whole).all()
    assert (io.to_array(read.frames["turned"]) == trimmed).all()
    assert (io.to_array(read.frames["both"]) == whole).all()


def test_what_does_not_describe_the_sheet_is_refused_by_name():
    image, one = Image.from_rgba8(2, 2, bytes(16)), {"frame": {"x": 1, "y": 0, "w": 2, "h": 2}}
    whole = {"frame": {"x": 0, "y": 0, "w": 2, "h": 2}}
    cases = [
        ("hero.json", ValueError, "the text of its JSON file, read first"),
        (3, TypeError, "what json.load makes of it, not 3"),
        ({"textures": []}, ValueError, "a sheet's description has 'frames'"),
        ([], TypeError, "a sheet is described by"),
        ("[]", ValueError, "a sheet's description has 'frames'"),
        ({"frames": {"a": one}}, ValueError, "the region .* is not inside an image of 2 by 2 pixels"),
        ({"frames": {"a": one}, "meta": {"size": {"w": 4, "h": 2}}}, ValueError, "a sheet of 4 by 2 pixels, and the"),
        ({"frames": {"a": one}, "meta": {"size": {"w": 4}}}, ValueError, "'meta' has a 'size' of w, h, each a whole"),
        ({"frames": {"a": 3}}, ValueError, "'frames' has 'a' with parts of its own, not 3"),
        ({"frames": [whole]}, ValueError, "picture 0 of 'frames' has a 'filename' that is text, not None"),
        ({"frames": {"a": {}}}, ValueError, "the picture 'a' has 'frame' with parts of its own, not None"),
        ({"frames": {"a": {"frame": {"x": 0, "y": 0.5, "w": 1, "h": 1}}}}, ValueError, "'a' has a 'frame' of x, y, w, h"),
        ({"frames": {"a": {**whole, "trimmed": True}}}, ValueError, "the picture 'a' has 'spriteSourceSize' with"),
        ({"frames": {"a": {**whole, "trimmed": True, "spriteSourceSize": {"x": 1, "y": 0},
                           "sourceSize": {"w": 2, "h": 2}}}}, ValueError, "the picture 'a' is 2 by 2 pixels at 1, 0"),
        ({"frames": {"a": whole}, "animations": {"go": ["a", "b"]}}, ValueError, "the run 'go' has a picture 'b'"),
        ({"frames": {"a": whole}, "meta": {"frameTags": [{"name": "go", "from": 0, "to": 1}]}}, ValueError,
         "the tag 'go' is from 0 to 1, and the sheet's pictures are 0 to 0"),
    ]
    for described, kind, words in cases:
        with pytest.raises(kind, match=words):
            Spritesheet(image, described)
    assert fills.Spritesheet is Spritesheet
