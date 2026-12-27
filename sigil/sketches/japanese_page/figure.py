"""The figure the columns part round: a sitting cat, seen from behind, whose tail comes round into a ring."""

from sigil import Path, Transform, brush, paths


# As SVG writes a path: over the head from ear to ear, down the right side, along the ground and up the left.
BODY = """
    M 80 29 C 90 24 104 24 114 28
    C 118 17 126 7 136 2 C 141 13 142 27 142 42
    C 142 56 140 67 131 76 C 127 80 129 86 134 93
    C 147 110 158 132 163 158 C 168 182 166 200 157 211 C 152 217 144 219 132 219
    L 58 219 C 46 219 37 216 32 208
    C 24 195 24 176 29 156 C 35 130 47 110 60 93
    C 65 86 67 80 63 76 C 54 67 51 56 51 42
    C 51 27 51 12 55 0 C 66 6 75 17 80 29 Z
"""
# Along the ground, up, and round on itself until its tip lies over where the ring began; and how thick it is on the way.
TAIL = "M 128 209 C 168 213 205 214 224 196 C 240 180 242 146 218 136 C 194 127 172 142 173 166 C 174 189 192 202 212 198 C 218 197 223 194 227 191"
THICK = 19, 17, 15, 14, 13, 12, 10, 5


def cat(height: float = 1.0, left: float = 0.0, top: float = 0.0) -> Path:
    """The whole silhouette, so tall, its top left corner at a place."""
    whole = paths.union(Path.from_svg(BODY), brush.ribbon(Path.from_svg(TAIL), THICK))
    x, y, _, tall = whole.bounds()
    size = height / tall
    return whole.transformed(Transform.translate(left - x * size, top - y * size) @ Transform.scale(size))
