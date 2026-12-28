"""One square, and a camera that is put anywhere in it: where it stands settles the perspective, and the lens how much of that is kept.

At the top six shots follow each other, and beside them the same square is seen from
outside at the same instant, with the camera at work in it: how it is turned, what it
takes in and the way it goes. The six are six cameras in one scene, which is looked at
through whichever camera= names.

Below, one question each: what changes while the tree keeps its height, distance
against lens as a crossing, the square with no perspective and to scale, what a lean
does to a tower, what the edge of a wide picture does to a ball, a drawing at its own
size, what the near plane takes away, what is in focus, and what each move tells that a
still does not.

The shots at the top, the held tree and the cut at the foot go on as they are looked at.
Every other picture is taken once, as the sheet is made, all of them of one second.
Lengths are metres and lenses are millimetres on a film 24 high and 36 wide.

EDIT THESE FIRST
  SHOTS, LASTS           scene_through_a_camera/reel.py: where the camera is at every instant of each shot, and how long a shot is
  STANDS                 scene_through_a_camera/reel.py: where the first of them is taken from
  DISTANCES, LENSES      scene_through_a_camera/crossing.py: the rows and the columns
  FIELD, THERE_AND_BACK  scene_through_a_camera/held.py: how much is seen at the tree while it is held, and how slowly it goes
  TILT, ROLL, RISE       scene_through_a_camera/upright.py: how the film is made to lean
  OPENING, EYE           scene_through_a_camera/focus.py: how wide the lens is open, and where it stands
  CAMERAS                scene_through_a_camera/moves.py: the three that the cut goes between
  LANTERN, DEEP          scene_through_a_camera/nameplate.py: how far before the plaque the lantern hangs, and how far behind it the niche goes
  SUN_WAY                scene_through_a_camera/drawings.py: where the sun stands, for the shadows and the sky
"""

from sigil import kit, sketch, use_time
from sigil.elements import Element, rule

from scene_through_a_camera.crossing import crossing, in_figures
from scene_through_a_camera.cutaway import near_cuts
from scene_through_a_camera.drafted import elevations
from scene_through_a_camera.edge import edge
from scene_through_a_camera.focus import in_focus
from scene_through_a_camera.held import held, proof, three_ways
from scene_through_a_camera.moves import frames, the_cut
from scene_through_a_camera.nameplate import nameplate
from scene_through_a_camera.reel import reel
from scene_through_a_camera.upright import upright


@sketch(size=(1440, 10440), capture_at=3.0, fps=30)
def scene_through_a_camera() -> Element:
    time = use_time()
    return kit.stage(
        *reel(time),
        kit.section("The tree keeps its height. The room does not.", held(time), three_ways(), proof(), index=1,
                    note="A camera that goes back while its lens grows longer. The tree is held, and all that is behind it comes up."),
        kit.section("How far, against how long a lens", *crossing(), in_figures(), index=2,
                    note="Every print has the tree at one height. Along a row it is one photograph, and only its edge changes: what the lens leaves out is washed over. Where a lens takes in more than the cell has room for, the whole negative is small in the corner, with the cell in red. Down a column the arches grow behind the tree. So the row is the perspective, and the column is the frame."),
        kit.section("No perspective", elevations(), index=3,
                    note="orthographic= is how many metres the picture is high. What is far is as large as what is near, so a length may be read off anywhere: in the front, the section and the plan 14 units of the page are a metre."),
        kit.section("Level, tilted, rolled, risen", upright(), index=4,
                    note="One place, 24 mm, an upright film. The red line is the height of the eye. The others are the tower's two edges, carried on until they meet."),
        kit.section("A ball at the edge of a wide picture", *edge(), index=5,
                    note="12 mm, 113 degrees across, before the middle ball of a row. Each is ringed where the rays from the eye graze it. Its shape is counted in the pixels, and what it should be follows from how far off the middle it is."),
        kit.section("A drawing at its own size", nameplate(), index=6,
                    note="fit_camera(height) stands where so many units of the scene are the height of the picture. With another fov= it stands nearer or farther to keep them so. It is the held tree in one word, for a thing at the origin seen face on."),
        kit.section("What near= takes away", near_cuts(), index=7, note="84 mm from 56 m, behind the south wall and nine metres up. In the first row nothing moves but the red line in the plan, where the picture begins."),
        kit.section("What is in focus", *in_focus(), index=8,
                    note="A camera here is a pinhole, and has no word for an opening. The upper row is made by hand from pictures taken all over one, the second from one picture and its distances, and the third is what the second gets wrong."),
        kit.section("What a move tells", *frames(), the_cut(time), index=9, note="Six frames of each shot at the top, a second and a fifth apart. A cone is where it begins, and a dot where each frame is. The red ticks follow one near thing and one far."),
        title="Where the camera stands",
        subtitle="Where it stands settles the perspective. The lens settles how much of it is kept.",
        footer="A model of a square that is nowhere. Not shown: a lens raised by a word of its own, which is reached here by a taller picture with its foot cut off; an opening, which is added up by hand; a body taken out of one camera's picture and left to throw its shadow; and a lens that bends straight lines. A camera here has no word for them.",
        stylesheet=[kit.STYLESHEET, rule(".title", font_size=72)],
    )
