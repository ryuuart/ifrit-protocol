"""Moving pictures: a frame is a length of time, and what a film is, is which picture stands at which moment.

One thing is filmed through the whole sheet: a beat of the wings of a ruddy darter, slowed forty times. The same beat is a film, a GIF, a sheet of equal
cells and a packed sheet; it is taken slowly and quickly, joined to itself, laid twelve times on one plate, worn by the inside of a drum, and used to
cut other pictures. The films are made by the sketch the first time it is opened, which takes a while with nothing to be seen,
and are kept in this machine's temporary folder.

Press the film that stands in section 4 and it goes on. Pull the red bar beside it.

EDIT THESE FIRST, in the modules beside this file: ``stores.MOMENTS`` is what every store is asked, ``stored.HELD_AT`` which
frames the GIF has and so how long each is held, ``times.OPEN`` how long a shutter is open, ``times.CAMERAS`` how often a picture is taken,
``many.EXPOSURES`` and ``many.APART`` how many moments are on the plate and how far apart, ``plays.ramp`` the curve that a film is played by, and
``goes.TOGETHER`` how many rows of the wall are at one moment. ``films.beat`` is where the film comes from: a path to one of your own does as well.
"""

from sigil import kit, sketch, use_time
from sigil.elements import rule

from moving_pictures import between, goes, many, mattes, plays, stores, strip, times, zoetrope

STYLESHEET = [
    kit.STYLESHEET,
    rule(".over", font_size=12, font_weight=600),
    rule(".reading_of", font_size=12, font_weight=600, font_variant_numeric="tabular-nums"),
    rule(".title", font_size=72),
]


@sketch(size=(1360, 10900), pixel_ratio=1.5, capture_at=2.31, tags=("Compositing", "Video"))
def moving_pictures():
    time = use_time()
    return kit.stage(
        many.plate(time),
        strip.strip(time),
        strip.in_numbers(time),
        kit.section("Which picture at this time", stores.crossing(), index=1, note="One beat in seven stores, each asked for the same seven moments. A red edge is a picture that is not the one the first row has."),
        stores.as_the_gif_is(),
        stores.as_the_packer_left_it(),
        stores.tags_and_the_wrap(time),
        kit.section("A frame is a length of time", times.shutter(), index=2, note=f"One moment, and the light of so long about it. Each is the mean of {times.TAKEN} moments, but the first.", code="1/40 s to a beat"),
        kit.section("In what order they come", times.order(time), minor=True, note="Every second frame of the beat, twelve a second."),
        kit.section("How long each stands", times.held(time), minor=True, note="Red is where the tip of the near fore wing is shown, and grey where it is. Beneath, a block for each picture as long as it stands."),
        kit.section("How often one is taken", times.sampled(time), minor=True, note="Forty beats a second, to four cameras. All are played at 24 frames a second."),
        kit.section("Where it joins", times.join(time), minor=True, note="The last frame laid on the first, and the height of the body on either side of the join."),
        kit.section("Many moments at once", kit.columns(
            kit.figure(many.contact(), label="Side by side", caption="A contact sheet: the first beat, frame by frame. Whoever chose one has ringed it.", width=843),
            kit.figure(many.eights(), label="One over another", caption="All forty-eight frames of the gilded marks. Each wing goes down by one way and comes up by another."), spans=(8, 4)), index=3),
        kit.section("Laid on one plate", many.grounds(), minor=True, note="Eight moments, five frames apart."),
        kit.section("Side by side within one picture", many.slits(), minor=True, note="A slit takes a narrow part of the frame at each moment, and the picture is made of those."),
        kit.section("How it plays", plays.players(time), index=4, note="Eight of one file. A line is where in the film each is, over six seconds of the sketch; the film is two seconds long."),
        kit.section("Where a film goes", goes.fitted(), index=5, note="In a wide room and in a tall one. The broken red line is round all of the film, as large as it is laid."),
        kit.section("A picture at its own size", goes.its_own_size(), minor=True, note="In a room of 64 by 64 units, and beside it the same enlarged, pixel by pixel.", code='image(PICTURE, width=64, height=64, object_fit="none")'),
        kit.section("Drawn", goes.by_a_pen(time), minor=True),
        kit.section("Worn", zoetrope.zoetrope(time, 1280, 530), minor=True, code="material(color_texture=film.frame(k / 12))",
                    note="A zoetrope. Twelve pictures of the beat are on a strip in the drum, which is turned one picture at a time, so each place has the next at once: the insects beat, and stay."),
        kit.section("A hundred leaves", goes.wall(time), minor=True, note="Fifty ponds, and over each the insect, the marks or the spray."),
        kit.section("On nothing, and on black", goes.on_what(), minor=True),
        kit.section("A film as a matte", mattes.crossing(), index=6, note="Three things of a film can cut another picture. In red, the one that each of these has: .mov keeps coverage, .gif a coverage of one step, and .mp4 none, only light and colour."),
        kit.section("Lit by a film", mattes.lit_by_a_film(), minor=True, code='mask(day, film, mode="luminance")'),
        kit.section("A clear thing before a coloured wall", mattes.a_clear_wing(), minor=True, note="How much there is of each pixel of a wing, in white, at four times its size."),
        kit.section("What another program hands over", between.as_it_is_read(), index=7, note="A numbered picture for each frame, over pale paper. Beneath, the tip of one wing at four times its size."),
        kit.section("A picture between two", between.between_two(), minor=True, note="Halfway from frame 1007 to frame 1008. The planes say where each pixel goes, so there is something to carry it by."),
        title="Moving pictures",
        subtitle="A frame is a length of time. What a film is, is which picture stands at which moment.",
        footer="Not shown: sound, a live camera, an AVIF, the number of rounds that a GIF asks for, which is read and not kept to, and a folder of numbered pictures opened as a film, which nothing here does.",
        stylesheet=STYLESHEET,
    )
