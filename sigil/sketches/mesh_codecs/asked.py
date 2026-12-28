"""One file read as it comes, and then with one thing after another done to it: how large, how sharp, turned up, stood, dressed, sawn."""

import numpy as np

from sigil import kit, solids
from sigil.elements import Element, box
from sigil.fills import stripes
from sigil.world import Mesh, camera, material, model, texture

from mesh_codecs import writers
from mesh_codecs.drawing import RED
from mesh_codecs.leaf import leaf, places_on_drawing, stained
from mesh_codecs.pictures import BARE, UPRIGHT, bar, leaf_view, picture, plain, stood
from mesh_codecs.sawing import area, face, sawn
from mesh_codecs.shelf import Shelf, counted, lying
from mesh_codecs.skin import volume
from mesh_codecs.weather import drawn

HIGH = 262
STRAY = 140.0, -60.0, 35.0              # where the scanner had its own middle, in millimetres
MARBLE = 2.7                            # grams to a cubic centimetre
CUT, LIFTED = 0.088, 0.052              # how high the saw goes through, and how far the upper part is raised


def asking(shelf: Shelf) -> Element:
    """Six pictures of one .stl, each with one thing more done to it."""
    made = leaf()
    file = shelf.save("scan.stl", writers.stl(lying(made.points) + STRAY, made.triangles))
    raw, sized = solids.read(file), solids.read(file, size=0.22)
    long = np.ptp(raw.measures[0], axis=0).max()
    middle = tuple(np.mean([np.min(raw.measures[0], axis=0), np.max(raw.measures[0], axis=0)], axis=0))
    far = camera((middle[0] + 300, 235, 1300 + middle[2]), (middle[0], 20 + middle[1], middle[2]), fov="11.4deg", near=10)
    color, rough = stained()
    # A file of this kind says nothing of a texture, so each point is given the place it has seen from the front.
    positions, normals, _, indices = raw.measures
    own = np.array(positions) - STRAY
    upright = own[:, [0, 2, 1]] * (0.001, 0.001, -0.001)
    dressed = Mesh.triangles(own, indices, normals, places_on_drawing(upright))
    marble = material(color_texture=drawn(color), roughness=1, roughness_texture=drawn(rough))
    weight = volume(made.points, made.triangles) * 1e6 * MARBLE
    figures = [
        kit.figure(picture(plain(raw), height=HIGH, view=far, target=middle, reach=170, floor=float(np.min(raw.measures[0], axis=0)[1])), label="As it is read", code="solids.read(file)",
                   caption=f"It is {long:.0f} long, on its face and off to one side. The camera stands {1300:,} away, where the others stand 1.3."),
        kit.figure(picture(plain(sized), *bar(), height=HIGH), label="So long", code="size=0.22",
                   caption="Its longest side is 0.22. It was moved to its own middle too, so the ground cuts it in half."),
        kit.figure(picture(plain(sized, rotation=UPRIGHT), *bar(), height=HIGH), label="Turned up", code='quaternion("-90deg", 0, 0)',
                   caption="The turn is said where it is placed. Nothing asks what the file means by up."),
        kit.figure(picture(stood(plain(sized, rotation=UPRIGHT)), *bar(), height=HIGH), label="Stood", code="-thing.bounds.min[1]",
                   caption="It is lifted as far as it reached below the ground, which is known once it is in a scene."),
        kit.figure(picture(stood(model(dressed, rotation=UPRIGHT, scale=0.001, material=marble)), *bar(), height=HIGH), label="Dressed", code="Mesh.triangles(..., uvs)",
                   caption="A drawing needs places on it, which are given here: across and up, as from the front."),
        kit.figure(cut_leaf(HIGH), label="Sawn", code="by the sketch",
                   caption=f"It is cut at {CUT * 1000:.0f} mm, where its face is {area(sawn(made.points, made.triangles, CUT)[2]) * 1e4:.1f} cm\N{SUPERSCRIPT TWO}. A closed body can be weighed: the whole leaf is {weight:,.0f} g of marble.")]
    return kit.comparison(*figures)


def cut_leaf(height: float) -> Element:
    """The leaf in two, the upper part raised, with the stone hatched where the saw went."""
    made = leaf()
    points, triangles, cut = sawn(made.points, made.triangles, CUT)
    above = sawn(made.points * (1, -1, 1), made.triangles[:, ::-1], -CUT)
    hatch = material(color_texture=texture(stripes((RED, 15), ("#f3ece0", 15), angle="45deg"), 320, 320), roughness=0.9)
    cap = model(solids.extrude(face(cut), 0, parts="front"), rotation=UPRIGHT, position=(0, CUT + 0.0002, 0), material=hatch)
    lower = model(Mesh.triangles(points, triangles.ravel()), material=BARE)
    upper = model(Mesh.triangles(above[0] * (1, -1, 1), above[1][:, ::-1].ravel()), position=(0, LIFTED, 0), material=BARE)
    return picture(lower, cap, upper, *bar(), height=height, view=camera((0.38, 0.72, 1.12), (0, 0.120, 0.02), fov="12.8deg"))


def creases(shelf: Shelf) -> Element:
    """The break and the side of the leaf at four angles, and a file that brought its own normals, on which the word does nothing."""
    made = leaf()
    bare = shelf.save("bare.stl", writers.stl(made.points, made.triangles))
    smooth = shelf.save("smooth.obj", writers.obj(made.points, made.triangles, normals=made.normals))

    def figure(file, angle, label: str, caption: str) -> Element:
        mesh = solids.read(file, crease_angle=angle)
        return kit.figure(picture(plain(mesh), height=HIGH, view=leaf_view(3.2, (-0.036, 0.078, 0.02))), label=label, code=f"crease_angle={angle!r}",
                          caption=caption.format(f"{counted(mesh)[0]:,} points"))

    return kit.comparison(
        figure(bare, 0, "bare.stl", "Every triangle is flat, with corners of its own: {}."),
        figure(bare, "30deg", "bare.stl", "This is the angle unless one is said: round, but for what is sharp. It makes {}."),
        figure(bare, "60deg", "bare.stl", "The arrises of the leaf begin to go: {}."),
        figure(bare, "180deg", "bare.stl", "It is all one curve, and the edges look like soap: {}."),
        figure(smooth, 0, "smooth.obj", "This file brought a normal for each of its {}. Those are kept."),
        figure(smooth, "180deg", "smooth.obj", "So the angle changes nothing here, and nothing says that it was not used: {}."))


def asked(shelf: Shelf) -> Element:
    return box(asking(shelf), creases(shelf), gap=22)
