"""What the materials of a scene wear, made ready for the renderer while a frame is painted."""

from __future__ import annotations

from sigil import _native
from sigil import compositor as composition
from sigil.geometry import Transform
from .materials import NORMALS, WAYS, Material, Texture, _amounts_in, _is_maker
from .surroundings import Environment
from .values import _color

__all__ = ["Wearing"]


def _pixels(texture: Texture) -> float:
    """How many pixels a drawing is painted in, at one a unit of the frame."""
    width, height = texture._size()
    return width * height * texture.density ** 2


class Wearing:
    """The materials and the panorama of one scene as the renderer reads them, painted by one painter.

    ``wears`` is what each texture they name is: an image, or the name of a
    surface among the painter's, which is a drawing at the size and density
    it is worn at, a map of amounts made from up to three
    drawings, or the normals made from a drawing of heights. Each of those
    is a composition, so it is made on the graphics device and read there.
    A drawing that several materials wear is painted once.
    """

    def __init__(self, painter) -> None:
        self._painter = painter
        self.wears: dict[str, object] = {}
        self._shown: dict[tuple, composition.Node] = {}

    def material(self, made: Material) -> dict:
        """A material as the renderer takes it."""
        return {
            "color": _color(made.color), "emissive": made._glow(),
            "metallic": made.metallic, "roughness": made.roughness,
            "unlit": made.unlit, "double_sided": made.double_sided,
            "alpha": made._alpha(),
            **made._layers(), **self.drawings(made),
        }

    def drawings(self, made: Material) -> dict[str, str | None]:
        """The names of the textures a material wears, which is all of it that may be another from one frame to the next."""
        return {
            "texture": self._drawing(made.color_texture),
            "emissive_texture": self._drawing(made.emissive_texture),
            "surface_texture": self._amounts("gb", made.roughness_texture, made.metallic_texture),
            "normal_texture": self._normals(made),
            **{name: worn for name, worn in (
                ("layer_texture", self._amounts(
                    "rgb", made.clearcoat_texture, made.clearcoat_roughness_texture, made.transmission_texture)),
                ("clearcoat_normal_texture", self._read_as_numbers(made.clearcoat_normal_texture)),
                ("anisotropy_texture", self._ways(made.anisotropy_texture)),
                ("sheen_texture", self._drawing(made.sheen_color_texture)),
                ("iridescence_texture", self._amounts(
                    "rg", made.iridescence_texture, made.iridescence_thickness_texture)),
            ) if worn is not None},
        }

    def environment(self, around: Environment, shown: bool) -> dict:
        """The surroundings as the renderer takes them, seen where nothing else is with ``shown``."""
        return {"texture": self._drawing(around.texture), "brightness": around.intensity,
                "diffuse": around.diffuse, "specular": around.specular, "rotation": around.rotation, "shown": shown}

    def _source(self, texture: Texture) -> composition.Node:
        """A drawing as a composition reads it: itself, the maker painted, or the picture or image held."""
        held = texture.source
        if isinstance(held, composition.Node):
            return held
        name = texture._identity()
        if name not in self._shown:
            painter = self._painter
            self._shown[name] = composition.Source(painter.name(held) if _is_maker(held) else painter.hold(held))
        return self._shown[name]

    def _surface(self, node: composition.Node, sized: Texture, read_as: str = "") -> str:
        """The texture that is the surface a composition makes at the size and density a drawing is worn at."""
        made = self._painter.show(node, *sized._size(), sized.density, "texture")
        name = read_as + made
        self.wears[name] = made
        return name

    def _drawing(self, texture: Texture | None) -> str | None:
        if texture is None:
            return None
        if isinstance(texture.source, _native.Image):
            # Named for itself: which objects wear it says nothing of what it shows.
            name = f"image {id(texture.source)}"
            self.wears[name] = texture.source
            return name
        return self._surface(self._source(texture), texture)

    def _amounts(self, channels: str, *drawn: Texture | None) -> str | None:
        """The map with an amount in each of ``channels`` that a drawing is of, as fine as the finest; none of none."""
        sized = max(filter(None, drawn), key=_pixels, default=None)
        if sized is None:
            return None
        width, height = sized._size()

        def over(texture: Texture | None) -> composition.Node:
            # A drawing left out counts as white everywhere, which leaves
            # the material's own number to stand alone.
            if texture is None:
                return composition.solid("white")
            shown, (own_width, own_height) = self._source(texture), texture._size()
            if (own_width, own_height) == (width, height):
                return shown
            # Each lies over the whole surface, whatever size it was drawn at.
            # Stretched, its last pixels fade out toward its edges, so under it
            # lies the same grown by a pixel on every side.
            fitted = Transform.scale(width / own_width, height / own_height)
            pixel = 1.0 / texture.density
            grown = fitted @ Transform.translate(-pixel, -pixel) @ Transform.scale(
                1.0 + 2.0 * pixel / own_width, 1.0 + 2.0 * pixel / own_height)
            return composition.stack(*(composition.layer(shown, transform=each) for each in (grown, fitted)))

        return self._surface(composition.shader(_amounts_in(channels), *map(over, drawn)), sized)

    def _read_as_numbers(self, texture: Texture | None) -> str | None:
        # One drawing may be a colour elsewhere in the scene, and a texture is read as one or as numbers.
        return None if texture is None else self._surface(self._source(texture), texture, "numbers of ")

    def _ways(self, texture: Texture | None) -> str | None:
        # The renderer has each way at twice its angle, in which one and its opposite are the same.
        return None if texture is None else self._surface(composition.shader(WAYS, self._source(texture)), texture)

    def _normals(self, made: Material) -> str | None:
        if made.normal_texture is not None:
            return self._read_as_numbers(made.normal_texture)
        if made.relief is None:
            return None
        heights = self._source(made.relief)
        if made.relief_shoulder > 0:
            # A blur of this spread rounds an edge over the shoulder.
            heights = heights.blurred(made.relief_shoulder / 2)
        return self._surface(composition.shader(NORMALS, heights, depth=made.relief_depth), made.relief)
