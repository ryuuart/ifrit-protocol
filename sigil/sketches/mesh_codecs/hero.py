"""The stone on its mount: five pieces out of five files of four kinds, stood where they belong."""

from math import pi, radians, sin

import numpy as np

from sigil import Frame, Graphics, solids, use_frame
from sigil.elements import Element, box, canvas, text
from sigil.signals import signal
from sigil.world import group, instances, material, model, quaternion, sphere

from mesh_codecs.drawing import CREAM, filled, line, stroked
from mesh_codecs.readers import read_points
from mesh_codecs.room import lit, measure, mount, seen
from mesh_codecs.shelf import Shelf, counted, weighed
from mesh_codecs.stone import APART
from mesh_codecs.weather import marble

WIDE, HIGH = 1360, 830
FLOOR = -0.0236
SWING, LOOP = radians(9), 24            # how far the plate turns to each side, and the seconds of a round
PLASTER = material("#eceef0", roughness=0.62)
DOT = 0.00118                           # the radius of a point of the scan
DARKER, REDDER = np.array((0.30, 0.0, 0.06)), np.array((0.95, 0.07, 0.20))


def red_points(places, back, radius: float = DOT):
    """Points of a scan as balls, the brighter the more light each sent back."""
    colors = DARKER + (REDDER - DARKER) * np.asarray(back)[:, None]
    return instances(sphere(radius, material=material(roughness=0.7)), places, color=np.column_stack([colors, np.ones(len(colors))]))


def hero(shelf: Shelf) -> Element:
    """The picture at the head, turned a little to either side, with a line from each piece to the file it came from."""
    stuff = marble()
    foot, right, crown = (solids.read(file) for file in (shelf.foot, shelf.right, shelf.crown))
    volute = solids.read(shelf.volute, crease_angle="180deg")       # it says how its facets lie and not how the surface does
    scan = read_points(shelf.left)
    stone = group(
        model(foot, position=APART["foot"], material=stuff),
        model(right, position=APART["right"], material=stuff),
        model(crown, position=APART["crown"], material=stuff),
        # A mill counts in millimetres, with z up.
        model(volute, position=APART["volute"], rotation=quaternion("-90deg", 0, 0), scale=0.001, material=PLASTER),
        group(red_points(scan.lane("x", "y", "z"), scan.columns["intensity"]), position=APART["left"]),
        mount())
    space = lit(stone, *measure(-0.335, FLOOR, 0.115), view=seen(), floor=FLOOR, turned=0.29, exposure=1.12)

    said = {                            # where on the stone each line starts, where on the page its words stand, and what they say
        "left.ply": ((-0.262, 0.330, 0.05), (60, 150), (f"{weighed(shelf.left.stat().st_size)}, {len(scan.columns['x']):,} points", "no triangles, so solids.read", "refuses it. Read by the sketch.")),
        "foot.glb": ((-0.190, 0.152, 0.06), (60, 470), (told(shelf.foot, foot), "metres, y up, and placed", "by a node of its own")),
        "crown.ply": ((0.110, 0.560, 0.066), (1090, 60), (told(shelf.crown, crown), "bytes, in the stone's own metres")),
        "right.obj": ((0.212, 0.366, 0.055), (1090, 260), (told(shelf.right, right), "the same as lines of text")),
        "volute.stl": ((0.235, 0.150, 0.05), (1090, 500), (told(shelf.volute, volute), "a new piece in plaster, milled after", "its mirrored fellow. Millimetres, z up:", "turned and made a thousandth as large"))}
    ends = signal({})

    @use_frame
    def turn(frame: Frame) -> None:
        stone.rotation.y = SWING * sin(2 * pi * (frame.time - 3) / LOOP)
        ends.set({name: space.to_local(*space.project(stone.to_global(start))[:2]) for name, (start, _, _) in said.items()})

    def leads(pen: Graphics) -> None:
        for name, (x, y) in ends().items():
            _, (left, top), _ = said[name]
            stroked(pen, CREAM, 1)
            line(pen, [(left + 64, top + 11), (left + 236, top + 11), (x, y)] if x > left else [(left - 12, top + 11), (x, y)])
            filled(pen, CREAM)
            pen.circle(x, y, 2.6)

    labels = [box(text(name, classes="file"), *(text(each, classes="faint" if place else None, white_space="nowrap") for place, each in enumerate(lines)), classes="on_stone", left=left, top=top)
              for name, (_, (left, top), lines) in said.items()]
    return box(space, canvas(leads, position="absolute", inset=0), *labels, classes="picture", height=HIGH)


def told(file, mesh) -> str:
    """What a file weighs and what was read from it."""
    points, triangles = counted(mesh)
    return f"{weighed(file.stat().st_size)}, {points:,} points, {triangles:,} triangles"
