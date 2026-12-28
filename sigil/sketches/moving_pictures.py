"""Moving pictures: a frame is a length of time, and what a film is, is which picture stands at which moment.

One thing is filmed through the whole sheet: a beat of the wings of a ruddy darter, slowed forty times. The same beat is a film, a GIF, a sheet of equal
cells and a packed sheet; it is taken slowly and quickly, joined to itself, laid twelve times on one plate, worn by the inside of a drum, and used to
cut other pictures. The films are made by the sketch the first time it is opened, which takes a minute or two. The sheet comes part by part meanwhile and says
which is being made. They are kept in this machine's temporary folder.

Press the film that stands in section 4 and it goes on. Pull the red bar beside it.

EDIT THESE FIRST, in the modules beside this file: ``stores.MOMENTS`` is what every store is asked, ``stored.HELD_AT`` which
frames the GIF has and so how long each is held, ``times.OPEN`` how long a shutter is open, ``times.CAMERAS`` how often a picture is taken,
``many.EXPOSURES`` and ``many.APART`` how many moments are on the plate and how far apart, ``plays.ramp`` the curve that a film is played by, and
``goes.TOGETHER`` how many rows of the wall are at one moment. ``films.beat`` is where the film comes from: a path to one of your own does as well.
"""

from sigil import Frame, kit, sketch, use_frame, use_time
from sigil.elements import rule, text
from sigil.signals import computed, each, signal, when

from moving_pictures import between, goes, many, mattes, plays, stores, strip, times, zoetrope

STYLESHEET = [
    kit.STYLESHEET,
    rule(".over", font_size=12, font_weight=600),
    rule(".reading_of", font_size=12, font_weight=600, font_variant_numeric="tabular-nums"),
    rule(".title", font_size=72),
]


@sketch(size=(1360, 11360), pixel_ratio=1.4375, capture_at=2.31, tags=("Compositing", "Video"))
def moving_pictures():
    time = use_time()
    parts = [
        ("the beat, filmed", lambda: many.plate(time)),
        ("its frames, side by side", lambda: strip.strip(time)),
        ("the same before a pond", lambda: strip.in_numbers(time)),
        ("Which picture at this time", lambda: kit.section("Which picture at this time", stores.crossing(), index=1, note="One beat in seven stores, each asked for the same seven moments. A red edge is a picture that is not the one the first row has.")),
        ("The GIF", lambda: stores.as_the_gif_is()),
        ("The packed sheet", lambda: stores.as_the_packer_left_it()),
        ("Runs of the sheet", lambda: stores.tags_and_the_wrap(time)),
        ("A frame is a length of time", lambda: kit.section("A frame is a length of time", times.shutter(), index=2, note=f"One moment, and the light of so long about it. Each is the mean of {times.TAKEN} moments, but the first.", code="1/40 s to a beat")),
        ("In what order they come", lambda: kit.section("In what order they come", times.order(time), minor=True, note="Every second frame of the beat, twelve a second.")),
        ("How long each stands", lambda: kit.section("How long each stands", times.held(time), minor=True, note="Red is where the tip of the near fore wing is shown, and grey where it is. Beneath, a block for each picture as long as it stands.")),
        ("How often one is taken", lambda: kit.section("How often one is taken", times.sampled(time), minor=True, note="Forty beats a second, to four cameras. All are played at 24 frames a second.")),
        ("Where it joins", lambda: kit.section("Where it joins", times.join(time), minor=True, note="The last frame laid on the first, and the height of the body on either side of the join.")),
        ("Many moments at once", lambda: kit.section("Many moments at once", kit.columns(
            kit.figure(many.contact(), label="Side by side", caption="A contact sheet: the first beat, frame by frame. Whoever chose one has ringed it.", width=843),
            kit.figure(many.eights(), label="One over another", caption="All forty-eight frames of the gilded marks. Each wing goes down by one way and comes up by another."), spans=(8, 4)), index=3)),
        ("Laid on one plate", lambda: kit.section("Laid on one plate", many.grounds(), minor=True, note="Eight moments, five frames apart.")),
        ("Side by side within one picture", lambda: kit.section("Side by side within one picture", many.slits(), minor=True, note="A slit takes a narrow part of the frame at each moment, and the picture is made of those.")),
        ("How it plays", lambda: kit.section("How it plays", plays.players(time), index=4, note="Eight of one file. A line is where in the film each is, over the six seconds that hold this one; the film is two seconds long.")),
        ("Where a film goes", lambda: kit.section("Where a film goes", goes.fitted(), index=5, note="In a wide room and in a tall one. The broken red line is round all of the film, as large as it is laid.")),
        ("A picture at its own size", lambda: kit.section("A picture at its own size", goes.its_own_size(), minor=True, note="In a room of 64 by 64 units, and beside it the same enlarged, pixel by pixel.", code='image(PICTURE, width=64, height=64, object_fit="none")')),
        ("Drawn", lambda: kit.section("Drawn", goes.by_a_pen(time), minor=True)),
        ("Worn", lambda: kit.section("Worn", zoetrope.zoetrope(time), minor=True, code="material(color_texture=film.frame(k / 12))",
                    note="A zoetrope: twelve pictures of the beat, on a strip that goes round the inside of a drum, over against twelve slits.")),
        ("A hundred leaves", lambda: kit.section("A hundred leaves", goes.wall(time), minor=True, note="Fifty ponds, and over each the marks of its own insect, a second insect or the spray.")),
        ("On nothing, and on black", lambda: kit.section("On nothing, and on black", goes.on_what(), minor=True)),
        ("A film as a matte", lambda: kit.section("A film as a matte", mattes.crossing(), index=6, note="Yes, a matte may be a film that is playing. Three things of its frame can cut another picture: in red, the one that serves.")),
        ("Lit by a film", lambda: kit.section("Lit by a film", mattes.lit_by_a_film(), minor=True, code='mask(day, film, mode="luminance")')),
        ("A clear thing before a coloured wall", lambda: kit.section("A clear thing before a coloured wall", mattes.a_clear_wing(), minor=True, note="How much there is of each pixel of a wing, in white, at four times its size.")),
        ("What another program hands over", lambda: kit.section("What another program hands over", between.as_it_is_read(), index=7, note="A numbered picture for each frame, over pale paper. Beneath, the tip of one wing at four times its size.")),
        ("A picture between two", lambda: kit.section("A picture between two", between.between_two(), minor=True, note="Halfway from frame 1007 to frame 1008. The planes say where each pixel goes, so there is something to carry it by.")),
    ]
    # A part makes its films as its body runs, and nothing is seen while it does. So each comes in a frame of its own, after a picture that says which is next.
    there = signal(0)

    @use_frame
    def go_on(frame: Frame):
        if frame.time > 0 and there.peek() < len(parts):
            there.set(there.peek() + 1)

    return kit.stage(
        each(computed(lambda: range(there())), lambda place: parts[place][1]()),
        when(computed(lambda: there() < len(parts)), lambda: text(computed(lambda: f"Now being made, {there() + 1} of {len(parts)}: {parts[min(there(), len(parts) - 1)][0]}. "
                                                                  "The films are made here once, which takes a minute or two, and are kept."))),
        title="Moving pictures",
        subtitle="A frame is a length of time. What a film is, is which picture stands at which moment.",
        footer="Not shown: sound, a live camera, an AVIF, the number of rounds that a GIF asks for, which is read and not kept to, and a folder of numbered pictures opened as a film, which nothing here does.",
        stylesheet=STYLESHEET,
    )
