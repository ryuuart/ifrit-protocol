"""What the materials of a scene wear, made ready for the renderer while a frame is painted."""

from __future__ import annotations

from sigil import _native
from sigil import compositor as composition
from .materials import _SURFACE_MAP, NORMALS, Material, Texture, _is_maker
from .surroundings import Environment
from .values import _color

__all__ = ["Wearing"]


class Wearing:
    """The materials and the panorama of one scene as the renderer reads them, painted by one painter.

    ``wears`` is what each texture they name is: an image, or the name of a
    surface among the painter's, which is a drawing at the size and density
    it is worn at, the map of roughness and metal made from one or two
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
            "color": _color(made.color),
            "texture": self._drawing(made.color_texture),
            "emissive": made._glow(),
            "emissive_texture": self._drawing(made.emissive_texture),
            "metallic": made.metallic, "roughness": made.roughness,
            "surface_texture": self._surface_map(made.roughness_texture, made.metallic_texture),
            "normal_texture": self._normals(made),
            "unlit": made.unlit, "double_sided": made.double_sided,
            "alpha": made._alpha(),
            **made._layers(),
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

    def _surface_map(self, rough: Texture | None, metal: Texture | None) -> str | None:
        sized = rough or metal
        if sized is None:
            return None
        # A drawing left out counts as white everywhere, which leaves
        # the material's own number to stand alone.
        amounts = [composition.solid("white") if texture is None else self._source(texture) for texture in (rough, metal)]
        return self._surface(composition.shader(_SURFACE_MAP, *amounts), sized)

    def _normals(self, made: Material) -> str | None:
        if made.normal_texture is not None:
            # One drawing may be a colour elsewhere in the scene, and a texture is read as one or as numbers.
            return self._surface(self._source(made.normal_texture), made.normal_texture, "facing of ")
        if made.relief is None:
            return None
        heights = self._source(made.relief)
        if made.relief_shoulder > 0:
            # A blur of this spread rounds an edge over the shoulder.
            heights = heights.blurred(made.relief_shoulder / 2)
        return self._surface(composition.shader(NORMALS, heights, depth=made.relief_depth), made.relief)
