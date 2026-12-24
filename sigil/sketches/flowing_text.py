"""Text that flows: round a float and its shape, round a stone that drifts, in columns, and on from element to element."""

from math import sin, tau

from sigil import kit, sketch
from sigil.elements import Tree, box, row, rule, text

PALETTE = kit.PALETTE

STORY = (
    "A frame is not a paragraph and not a column. It is a room, and a text is poured into as many rooms as it is "
    "given. The first begins at the first word, and each one after it begins at the word the one before had no room "
    "for. Nothing is copied from one to the next: the words are written once, and where one room ends and another "
    "begins is found again whenever a room is made wider or shorter, or a stone is put down in it. A line that meets "
    "the stone stops short of it, or parts and goes on at its other side. The last room is as tall as what is left."
)

RULES = (
    rule(".body", font_size=12, line_height=1.45, color=PALETTE.ash),
    rule(".stone", background=PALETTE.warm, border_radius="999px"),
    rule(".frame", background=PALETTE.cell, padding=10),
    rule(".held", width="100%"),
)


def stone(**declared):
    return box(classes="stone", width=84, height=84, **declared)


@sketch(size=(1200, 720), capture_at=1.0)
class FlowingText:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=[kit.STYLESHEET, *RULES], background=PALETTE.background)

    def draw(self):
        across = 20 + 100 * (1 + sin(self.context.clock.time * tau / 8))
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(box(stone(float="left", margin="0 12px 6px 0"), text(STORY, classes="body"), classes="held"),
                           label="Beside a float", code='float="left"', caption="Text keeps clear of its margin box."),
                kit.figure(box(stone(float="left", margin="0 12px 6px 0", shape_outside="circle(50%) border-box",
                                     shape_margin=8), text(STORY, classes="body"), classes="held"),
                           label="By its shape", code='shape_outside="circle(50%) border-box"',
                           caption="And here of the circle, with a margin round that."),
                kit.figure(box(text(STORY, classes="body"),
                               stone(position="absolute", left=across, top=60, wrap_flow="both",
                                     shape_outside="border-box", shape_margin=8),
                               classes="held", position="relative"),
                           label="On both sides", code='position="absolute", wrap_flow="both"',
                           caption="A stone out of the flow drifts, and the lines part."),
            ),
            kit.comparison(
                kit.figure(text(STORY, classes="body", column_count=3, column_gap=24,
                                column_rule=(1, PALETTE.rule), width="100%"),
                           label="In columns", code="column_count=3, column_gap=24, column_rule=(1, …)",
                           caption="As near one height as the lines divide."),
                kit.figure(row(
                    text(STORY, flow_into="story", flow_from="story", classes="body frame", width=170, height=108),
                    text(flow_from="story", classes="frame", width=120, height=195),
                    text(flow_from="story", classes="frame", flex_grow=1, flex_basis=0), gap=12, align_items="start",
                    classes="held"),
                    label="On from one to the next", code='flow_into="story", flow_from="story"',
                    caption="Each shows what the one before had no room for."),
                grid_template_columns="1fr 1fr",
            ),
            title="Flowing text", subtitle="One paragraph, and what it runs round and on into",
        ))
        return self.tree
