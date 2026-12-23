"""What a surface is made of past its colour and its shine: layers over it, light through it, and how it mirrors."""

import math

import pytest

from sigil.painter import Painter
from sigil.world import material, scene, shape, sheet, sphere

#: Each amount of a material that is from 0 to 1.
SHARES = ("clearcoat", "clearcoat_roughness", "transmission", "diffuse_transmission", "anisotropy", "sheen_roughness",
          "specular")


def crossed(**look):
    """The material of a surface as the renderer reads it."""
    return scene(sheet(1, 1, **look))._staged(Painter())[0]["objects"][0]["material"]


def test_a_materials_numbers_are_refused_by_name_where_they_describe_nothing():
    for name in SHARES:
        assert getattr(material(**{name: 1}), name) == 1.0
        for refused in (-0.1, 1.1, math.nan):
            with pytest.raises(ValueError, match=f"'{name}' takes a"):
                material(**{name: refused})
    with pytest.raises(ValueError, match="'ior' takes an index of refraction, 1 or more, and 0.9 is below 1"):
        material(ior=0.9)
    with pytest.raises(ValueError, match="'thickness' takes a number of units, 0 or more"):
        material(thickness=-1)
    for refused in (0, -1, -math.inf, math.nan):
        with pytest.raises(ValueError, match="attenuation_distance"):
            material(attenuation_distance=refused)
    for name in ("attenuation_color", "sheen_color", "specular_color"):
        with pytest.raises(ValueError):
            material(**{name: "no colour"})
    assert material(anisotropy_rotation="90deg").anisotropy_rotation == pytest.approx(math.pi / 2)
    with pytest.raises(ValueError, match="'90' is not an angle for 'anisotropy_rotation'"):
        material(anisotropy_rotation="90")


def test_a_material_changed_keeps_the_rest_of_what_it_is():
    glass = material(transmission=0.9, thickness=2, ior=1.4, anisotropy_rotation="45deg", sheen_color="red")
    worn = sphere(1, material=glass, ior=1.6).material
    assert (worn.transmission, worn.thickness, worn.ior) == (0.9, 2.0, 1.6)
    assert (worn.anisotropy_rotation, worn.sheen_color) == (math.pi / 4, "red")
    assert shape(sphere(1).mesh, material=glass).material is glass


def test_a_material_tells_what_it_has_and_nothing_of_what_it_has_not():
    plain = "#ffffff, metallic 0 roughness 0.5"
    assert material().describe() == plain
    # What does nothing on its own says nothing.
    assert material(clearcoat_roughness=0.4, thickness=2, attenuation_color="red", attenuation_distance=3,
                    anisotropy_rotation=1, sheen_roughness=0.2).describe() == plain
    for look, told in (
        (dict(clearcoat=1, clearcoat_roughness=0.1), "clearcoat 1 roughness 0.1"),
        (dict(transmission=0.9), "transmission 0.9"),
        (dict(transmission=1, diffuse_transmission=0.5, thickness=2, attenuation_color="#ff0000",
              attenuation_distance=3), "transmission 1, diffuse transmission 0.5, 2 thick, #ff0000 through 3"),
        (dict(anisotropy=0.5), "anisotropy 0.5"),
        (dict(anisotropy=0.5, anisotropy_rotation="45deg"), "anisotropy 0.5 turned 45deg"),
        (dict(sheen_color="#0000ff"), "sheen #0000ff roughness 1"),
        (dict(specular=0.5, specular_color="#ff0000", ior=1.33), "specular 0.5, mirroring #ff0000, ior 1.33"),
    ):
        assert material(**look).describe() == f"{plain}, {told}"
        assert material(unlit=True, **look).describe() == f"{plain}, {told}, unlit"


def test_a_plain_material_crosses_with_none_of_the_layers():
    assert set(crossed()) == {
        "color", "texture", "emissive", "emissive_texture", "metallic", "roughness", "surface_texture",
        "normal_texture", "unlit", "double_sided", "alpha",
    }
    assert crossed(clearcoat_roughness=0.4, thickness=2, anisotropy_rotation=1, sheen_roughness=0.2) == crossed()
    red, white = (1.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0, 1.0)
    for look, layer in (
        (dict(clearcoat=0.5), {"clearcoat": {"factor": 0.5, "roughness": 0.0}}),
        (dict(diffuse_transmission=0.5), {"transmission": {
            "factor": 0.0, "diffuse": 0.5, "thickness": 0.0, "attenuation_distance": math.inf,
            "attenuation_color": white}}),
        (dict(anisotropy=1, anisotropy_rotation=2), {"anisotropy": {"strength": 1.0, "rotation": 2.0}}),
        (dict(sheen_color="red"), {"sheen": {"color": red, "roughness": 1.0}}),
        (dict(specular=0, specular_color="red", ior=2), {"specular": 0.0, "specular_color": red, "ior": 2.0}),
    ):
        assert crossed(**look) == {**crossed(), **layer}
