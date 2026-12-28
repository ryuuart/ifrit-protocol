"""A stone in five files: one carved palmette, read back from five files of four kinds, one of them points alone, and what every kind keeps, loses and gets wrong.

The stone is the top of a Greek grave marker: a palmette over two volutes
and a row of acanthus, broken in five. The foot is a .glb, the right side an
.obj, the crown a .ply, the left side a cloud of points in a .ply and the
volute a new piece out of a mill's .stl. The carving is a height over a
plan, the breaks are planes with noise on them, and the surfaces are found
where the solid ends. Every file is written here, to a folder that goes when
the sketch does, and a picture that is named for a file shows what came back
out of it.

A mesh is read back by solids.read, which answers points, the way each
faces, places on a texture and triangles. What it leaves in a file is read
again by read_points and dress_of, which know only the forms written here.
Joining points into triangles, thinning, cutting and measuring are this
sketch's own work on arrays too: a scan is never made into a surface here.

EDIT THESE FIRST
  relief.LENGTHS, relief.WIDTHS — the lobes of the palmette, from its middle outward.
  stone.SEEDS, stone.APART — where the stone broke, and how far its pieces stand apart.
  shelf.DOTS — how many points the scanner took of the red piece.
  thinned.GOALS — the numbers of triangles the volute is brought to.
  leaf.stained — what grows on the leaf of the later sections.
  hero.SWING, hero.LOOP — how far the stone turns on its plate, and in how long.
"""

import shutil
import tempfile
from pathlib import Path

from sigil import kit, on_cleanup, sketch

from mesh_codecs.asked import asked
from mesh_codecs.cloud import cloud
from mesh_codecs.drawing import STYLESHEET
from mesh_codecs.hero import hero
from mesh_codecs.kept import crossing, pictures
from mesh_codecs.painted import painted
from mesh_codecs.shelf import Shelf
from mesh_codecs.thinned import thinned
from mesh_codecs.written import written
from mesh_codecs.wrong import wrong


@sketch(size=(1440, 7520), capture_at=3.0, fps=30, pixel_ratio=2, tags=("Geometry/Meshes", "Media/Models"))
def mesh_codecs():
    folder = Path(tempfile.mkdtemp(prefix="stone-"))
    on_cleanup(lambda: shutil.rmtree(folder, ignore_errors=True))
    shelf = Shelf(folder)
    halves, read = pictures(shelf)
    return kit.stage(
        hero(shelf),
        kit.section("What each kind keeps", halves, crossing(shelf, read), index=1, note="One leaf in four files. To the left of the line, all that is in the file; to the right, what is read of it.", code="solids.read(file)"),
        kit.section("One file, and six things done to it", asked(shelf), index=2, note="The leaf as a mill wants it: in millimetres, with z up. In the second row, how far two faces must turn to have an edge between them.", code="solids.read(file, size, crease_angle)"),
        kit.section("Fewer and fewer", thinned(shelf), index=3, note="The volute, with its shortest and flattest edges closed one after another. By this sketch: nothing here thins a mesh.", code="fewer(points, triangles, goal)"),
        kit.section("Text against bytes", written(shelf), index=4, note="The same numbers as digits and as they lie in memory.", code="ply(points, triangles, binary)"),
        kit.section("Before it is a surface", cloud(shelf), index=5, note="The red piece as a scanner sends it: points taken from one side of it, and nothing that joins them."),
        kit.section("From another program", painted(shelf), index=6, note="The foot, painted at its points as a conservator maps a stone, and written here in the layout of Blender's exporter.", code="dressed(file)"),
        kit.section("What goes wrong", wrong(shelf), index=7, note="An .stl, .obj or .ply does not say its unit or its up, and nothing checks which side is out."),
        title="A stone in five files",
        subtitle="One carving out of five files of four kinds, one of them points alone. What is asked of each kind, what it has no room for, and what is left behind in it.",
        footer="Every file here was written by the sketch, in the published layout of its kind, and read back. Not shown: moving meshes, bones and shapes that blend, which a .glb may hold and solids.read leaves in it; and Houdini's .geo, which it does not read.",
        stylesheet=STYLESHEET)
