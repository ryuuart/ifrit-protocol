"""Gilding and foil: one book as a bindery hands it over, printed in all the ways metal, ink and varnish are put on cloth and paper.

Three sheets are drawn flat, a colour for each finish, and ``sigil.finishing`` makes a material of each. The materials bend with what wears them: a
case with a rounded spine, an open title, a folded wrapper and the web of a foil that has been used. Metal has no colour that is its own. It shows
what stands where it is mirrored, so a window and a lamp stand before the bench, and the book is turned by hand. Under the picture each part is taken
alone: any finish on any stock, one over another, how hot a die may be, how small type may be, how leaf is laid, and what comes back to the eye.

EDIT THESE FIRST: in the modules beside this file, ``artwork.FINISHES`` is what each colour of the three sheets is printed with, and ``artwork.case``,
``artwork.wrapper`` and ``artwork.spread`` are what is on them. ``stocks.STOCKS`` is what they are printed on. ``hero.PANELS`` is all that the gold
has to show, ``hero.EYE`` is who looks, and ``hero.SWAY`` how far the hand turns. ``heat.DIES`` and ``heat.DWELLS`` are the trials of the press,
``type.LADDER`` the type from large to small, and ``measure.ROUGH`` the sheet that it breaks on.
"""

from sigil import kit, sketch, use_time
from sigil.elements import box, grid, text
from sigil.finishing import SMOOTH

from gilding_and_foil import angle, first, heat, hero, leaf, over, press, type as setting
from gilding_and_foil.look import STYLESHEET
from gilding_and_foil.measure import ROUGH
from gilding_and_foil.table import table, worn

SHOWN = 9.8                             # when the still is taken: the front board sends the lamp to the eye

LIMITS = (
    "Nothing here throws a shadow of its own height. An emboss is shaded as if it were raised and stays flat, so no letter shades the next, and the bench is not mirrored in the boards.",
    "A finish has one shoulder for every size, where an engraver cuts a finer one for small letters.",
    "The grain is worked out and is not the scan of a sheet. Where a hairline breaks is chance, and how thin one must be to break is not.",
    "A die pushed twice in one place is not the sum of the two. The last one down says how high the sheet stands, which is the rule of this drawing and not of a press.",
    "Varnish over filmed foil turns its colour, and varnish over a gap in the foil mends the gap. Neither is so on a press.",
    "A foil whose film is thin at the rim shows a pale edge there, where there is no film to speak of.",
    "A finish is one amount all over, and a sheet has one side. What is uneven here is cut in many stamps, and the back of the web is its front seen through.",
)


@sketch(size=(1440, 7450), pixel_ratio=2, capture_at=SHOWN, tags=("Worlds", "Type"))
def gilding_and_foil():
    time = use_time()
    pictures, cotton = table()
    chart, trusted = setting.holds()
    listing, result = first.fewest(time)
    figure, told, plan, says = first.where_it_looks(time)
    return kit.stage(
        box(hero.picture(time),
            grid(*(box(text(name, classes="small"), text(said, classes="caption"), gap=2) for name, said in hero.NAMED), grid_template_columns="repeat(4, 1fr)", gap=20), gap=12),
        kit.section("The artwork, said once by colour", first.artwork(),
                    note="Each sheet is drawn flat, and what a colour is printed with is said in one place. Folds are in red, and lengths in millimetres."),
        kit.columns(
            kit.section("The fewest lines", listing, result, minor=True),
            kit.section("Where it looks", figure, told, plan, says, minor=True),
            kit.section("What it is not", box(*(text(each, classes="caption") for each in LIMITS), gap=7), minor=True), spans=(6, 3, 3)),
        kit.section("Any finish on any stock", pictures, index=1, code="sheet((die, finish), stock=stock)",
                    note="One die. Burnished leaf on cloth or on skin is no binder's work: its ground would crack. The table is read from the ten finishes."),
        kit.section("What the cotton row wears", worn(cotton), minor=True, note="Eight drawings, worked out once. A lamp reads all of them at every point."),
        kit.columns(
            kit.section("One finish over another", over.crossed(), index=2, code="sheet((under, a), (over, b))",
                        note="The row is laid first, and the column over half of it."),
            kit.section("Heat and dwell", heat.trade(), text("How hot the die is, how long it stays, and under each how hot the size got between the film and the sheet. In red the pairs that came out clean. The heat is worked out as it goes into any thick thing. How thick the film is, and at what heat its size melts and runs, was chosen for this sheet.", classes="caption"),
                        kit.section("A die that is not level", heat.uneven(), minor=True, note="It bears harder to the right. A finish is one amount all over, so this is 36 stamps."), index=3), spans=(6, 6)),
        kit.section("Cut through", press.cuts(), minor=True, note="Four ways a sheet is made to stand up or lie down, all to one scale."),
        kit.section("Down to the smallest", kit.columns(
            kit.figure(setting.ladder(SMOOTH), label="On a smooth sheet", code=f"Stock(tooth={SMOOTH.tooth:.2g})", caption="At the size of life on this page, from 72 points to 4.5. Below, one word at 14, 10, 8, 6 and 4.5 points under a glass of five."),
            kit.figure(setting.ladder(ROUGH), label="On a rough one", code=f"Stock(tooth={ROUGH.tooth:g})", caption="The same die and the same foil. It lies on the peaks of the grain, and parts over each valley that is too wide for it."), spans=(6, 6)), index=4),
        kit.columns(
            kit.section("How many keep the eye of their e", chart, minor=True, note="Measured: letters in foil whose eye is still shut all round, by size in points."),
            kit.section("From what size on", trusted, text("Below that the line goes up and down, for a small letter lies over one peak of the grain or two, and whether it holds is luck.", classes="caption"), minor=True),
            kit.section("What a shop asks for", setting.asked(), text("The smallest type and the thinnest line. Shops differ.", classes="caption"), minor=True), spans=(6, 3, 3)),
        kit.section("Close to", setting.close_to(), index=5, note="A letter of 14 points, or of 11, all at one magnification."),
        kit.section("One paragraph, printed four ways", setting.four_ways(time), index=6, note="One setting, four colours. A long lamp goes up and down before it."),
        kit.section("Leaf, from the ground up", leaf.stages(), index=7, note="An initial gilded by hand, in five stages. A window stands before all of them, and only what was rubbed can show it."),
        kit.columns(
            kit.section("A clear film on silver", angle.films(), index=8, code="film=(nm, nm)",
                        note="By how thick it is, and how far the sheet is turned. Before a white wall. Under each, the wavelength it takes out, worked out in nanometres."),
            kit.section("How a colour goes out", *angle.parted(), minor=True), spans=(8, 4)),
        kit.columns(
            kit.section("The same finish, before four things", angle.answered(), index=9),
            kit.section("What comes back as the lamp goes round", angle.by_angle(), index=10), spans=(6, 6)),
        text("On the right, measured from pictures of flat patches with the eye straight before them, against white paper. Gold that is flat has a peak, and gold in grains or in an ink has none. Varnish has one too, and aside of it is as dark as the ink it lies on.", classes="caption"),
        title="Gilding and foil",
        subtitle="Gold has no colour of its own. It shows what stands before it, and the sheet decides where it holds.",
        footer="Not shown: a foil that is a grating and parts light by ruled lines, type cast in metal, gold thread, and a shadow from anything that stands up from its sheet.",
        stylesheet=STYLESHEET,
    )
