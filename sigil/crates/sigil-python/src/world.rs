//! A scene in three dimensions read from Python values and rendered.

use std::collections::HashMap;

use pyo3::exceptions::{PyKeyError, PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyString, PyTuple};
use sigil_world::{Alpha, Ambient, Camera, Light, Material, Mesh, Object, Scene, Texel, Tonemap};

use crate::convert::{color, failed, refused};
use crate::picture::Image;

/// A renderer of scenes whose surfaces wear images as their materials.
#[pyclass(module = "sigil._native", unsendable)]
pub(crate) struct World {
    inner: sigil_world::World,
    /// The image each texture name shows, by the image's identity, and
    /// what its bytes were read as.
    shown: HashMap<String, (u64, Texel)>,
}

#[pymethods]
impl World {
    /// Opens the machine's graphics device for frames of `width` by
    /// `height` pixels.
    #[new]
    fn new(width: u32, height: u32) -> PyResult<Self> {
        Ok(Self {
            inner: sigil_world::World::new(width, height).map_err(failed)?,
            shown: HashMap::new(),
        })
    }

    /// Renders a scene into a frame of `width` by `height` pixels.
    ///
    /// `scene` is a dictionary of `camera`, `background`, `ambient`,
    /// `lights`, `objects`, `bloom` and `tonemap`. `textures` maps every
    /// texture name the scene's materials wear to an `Image`; a name that
    /// is not in it is forgotten. An image is read as colour where a
    /// material wears it as its colour or its light, and as numbers where
    /// one wears it as its surface map or its normals.
    fn render(
        &mut self,
        scene: &Bound<'_, PyDict>,
        textures: &Bound<'_, PyDict>,
        width: u32,
        height: u32,
    ) -> PyResult<Image> {
        let scene = read_scene(scene)?;
        self.inner.resize(width, height).map_err(refused)?;
        let mut texels: HashMap<&str, Texel> = HashMap::new();
        for object in &scene.objects {
            let worn = object.material.colors().map(|name| (name, Texel::Color));
            for (name, texel) in worn.chain(object.material.data().map(|name| (name, Texel::Data))) {
                if texels.insert(name, texel).is_some_and(|before| before != texel) {
                    return Err(PyValueError::new_err(format!(
                        "the texture '{name}' is worn both as colour and as a map of numbers"
                    )));
                }
            }
        }
        let mut given = HashMap::with_capacity(textures.len());
        for (name, image) in textures.iter() {
            let name: String = name.extract()?;
            let Ok(image) = image.cast::<Image>() else {
                return Err(PyTypeError::new_err(format!("the texture '{name}' is not an Image")));
            };
            let image = &image.get().inner;
            let shown = (image.id(), texels.get(name.as_str()).copied().unwrap_or(Texel::Color));
            if self.shown.get(&name) != Some(&shown) {
                self.inner
                    .set_texture(&name, image.width(), image.height(), image.rgba8().to_vec(), shown.1)
                    .map_err(refused)?;
            }
            given.insert(name, shown);
        }
        self.inner.retain_textures(|name| given.contains_key(name));
        self.shown = given;
        let rgba = self.inner.render(&scene).map_err(refused)?;
        sigil_picture::Image::from_rgba8(width, height, rgba)
            .map(|inner| Image { inner })
            .map_err(failed)
    }
}

/// The map a relief is lit by, from a drawing of how high each point
/// stands: white is raised by `depth` pixels of the drawing over black,
/// and a sharp edge is rounded over `shoulder` pixels.
#[pyfunction]
#[pyo3(signature = (heights, depth=1.0, shoulder=0.0))]
pub(crate) fn relief_map(heights: &Image, depth: f32, shoulder: f32) -> PyResult<Image> {
    let heights = &heights.inner;
    let normals = sigil_world::relief_normals(heights.width(), heights.height(), heights.rgba8(), depth, shoulder)
        .map_err(refused)?;
    sigil_picture::Image::from_rgba8(heights.width(), heights.height(), normals)
        .map(|inner| Image { inner })
        .map_err(failed)
}

/// One map of how rough and how metallic a surface is, from a drawing of
/// each in which white is fully rough, or fully metal. A drawing left out
/// counts as white everywhere; the two are the same size.
#[pyfunction]
#[pyo3(signature = (roughness=None, metallic=None))]
pub(crate) fn surface_map(roughness: Option<&Image>, metallic: Option<&Image>) -> PyResult<Image> {
    let Some(sized) = roughness.or(metallic) else {
        return Err(PyValueError::new_err("a surface map is made from a drawing of roughness, of metal, or both"));
    };
    let (width, height) = (sized.inner.width(), sized.inner.height());
    let map = sigil_world::surface_map(
        width,
        height,
        roughness.map(|image| image.inner.rgba8()),
        metallic.map(|image| image.inner.rgba8()),
    )
    .map_err(refused)?;
    sigil_picture::Image::from_rgba8(width, height, map)
        .map(|inner| Image { inner })
        .map_err(failed)
}

/// A value a description must carry under `name`.
fn field<'py, T>(from: &Bound<'py, PyDict>, name: &str) -> PyResult<T>
where
    T: for<'a> FromPyObject<'a, 'py>,
    for<'a> <T as FromPyObject<'a, 'py>>::Error: Into<PyErr>,
{
    let Some(value) = from.get_item(name)? else {
        return Err(PyKeyError::new_err(format!("a scene's description has no '{name}' here")));
    };
    value.extract::<T>().map_err(|problem| {
        let problem: PyErr = problem.into();
        PyTypeError::new_err(format!("'{name}' in a scene's description: {problem}"))
    })
}

fn colored(from: &Bound<'_, PyDict>, name: &str) -> PyResult<sigil_core::Color> {
    let Some(value) = from.get_item(name)? else {
        return Err(PyKeyError::new_err(format!("a scene's description has no '{name}' here")));
    };
    color(&value)
}

fn read_scene(from: &Bound<'_, PyDict>) -> PyResult<Scene> {
    let camera: Bound<'_, PyDict> = field(from, "camera")?;
    let ambient: Bound<'_, PyDict> = field(from, "ambient")?;
    let lights: Vec<Bound<'_, PyDict>> = field(from, "lights")?;
    let objects: Vec<Bound<'_, PyDict>> = field(from, "objects")?;
    let tonemap: String = field(from, "tonemap")?;
    Ok(Scene {
        camera: Camera {
            position: field(&camera, "position")?,
            target: field(&camera, "target")?,
            up: field(&camera, "up")?,
            fov: field(&camera, "fov")?,
            near: field(&camera, "near")?,
            far: field(&camera, "far")?,
            orthographic: field(&camera, "orthographic")?,
        },
        background: colored(from, "background")?,
        ambient: Ambient {
            color: colored(&ambient, "color")?,
            brightness: field(&ambient, "brightness")?,
        },
        lights: lights.iter().map(read_light).collect::<PyResult<_>>()?,
        objects: objects.iter().map(read_object).collect::<PyResult<_>>()?,
        bloom: field(from, "bloom")?,
        tonemap: match tonemap.as_str() {
            "none" => Tonemap::None,
            "reinhard" => Tonemap::Reinhard,
            "aces" => Tonemap::Aces,
            "agx" => Tonemap::AgX,
            "tony" => Tonemap::Tony,
            other => {
                return Err(PyValueError::new_err(format!(
                    "'{other}' is not a tonemap: use none, reinhard, aces, agx or tony"
                )));
            }
        },
    })
}

fn read_light(from: &Bound<'_, PyDict>) -> PyResult<Light> {
    let kind: String = field(from, "kind")?;
    Ok(match kind.as_str() {
        "directional" => Light::Directional {
            direction: field(from, "direction")?,
            color: colored(from, "color")?,
            illuminance: field(from, "illuminance")?,
            shadows: field(from, "shadows")?,
        },
        "point" => Light::Point {
            position: field(from, "position")?,
            color: colored(from, "color")?,
            intensity: field(from, "intensity")?,
            range: field(from, "range")?,
            shadows: field(from, "shadows")?,
        },
        "spot" => Light::Spot {
            position: field(from, "position")?,
            target: field(from, "target")?,
            color: colored(from, "color")?,
            intensity: field(from, "intensity")?,
            range: field(from, "range")?,
            angle: field(from, "angle")?,
            shadows: field(from, "shadows")?,
        },
        other => {
            return Err(PyValueError::new_err(format!(
                "'{other}' is not a light: use directional, point or spot"
            )));
        }
    })
}

fn read_object(from: &Bound<'_, PyDict>) -> PyResult<Object> {
    let mesh: Bound<'_, PyTuple> = field(from, "mesh")?;
    let material: Bound<'_, PyDict> = field(from, "material")?;
    Ok(Object {
        key: field(from, "key")?,
        mesh: read_mesh(&mesh)?,
        material: read_material(&material)?,
        translation: field(from, "translation")?,
        rotation: field(from, "rotation")?,
        scale: field(from, "scale")?,
    })
}

/// A mesh is its kind followed by that kind's measures.
fn read_mesh(from: &Bound<'_, PyTuple>) -> PyResult<Mesh> {
    let kind: String = from.get_item(0)?.extract()?;
    let measure = |index: usize| -> PyResult<f32> { from.get_item(index)?.extract() };
    Ok(match kind.as_str() {
        "rectangle" => Mesh::Rectangle {
            width: measure(1)?,
            height: measure(2)?,
        },
        "box" => Mesh::Box {
            size: [measure(1)?, measure(2)?, measure(3)?],
        },
        "sphere" => Mesh::Sphere { radius: measure(1)? },
        "cylinder" => Mesh::Cylinder {
            radius: measure(1)?,
            height: measure(2)?,
        },
        "torus" => Mesh::Torus {
            minor: measure(1)?,
            major: measure(2)?,
        },
        "triangles" => Mesh::Triangles {
            positions: from.get_item(1)?.extract()?,
            normals: from.get_item(2)?.extract()?,
            uvs: from.get_item(3)?.extract()?,
            indices: from.get_item(4)?.extract()?,
        },
        other => {
            return Err(PyValueError::new_err(format!(
                "'{other}' is not a mesh: use rectangle, box, sphere, cylinder, torus or triangles"
            )));
        }
    })
}

fn read_material(from: &Bound<'_, PyDict>) -> PyResult<Material> {
    let Some(alpha) = from.get_item("alpha")? else {
        return Err(PyKeyError::new_err("a material's description has no 'alpha'"));
    };
    let alpha = if let Ok(text) = alpha.cast::<PyString>() {
        match text.to_str()? {
            "opaque" => Alpha::Opaque,
            "blend" => Alpha::Blend,
            other => {
                return Err(PyValueError::new_err(format!(
                    "'{other}' is not how a material uses alpha: use opaque, blend, or a threshold from 0 to 1"
                )));
            }
        }
    } else {
        Alpha::Mask(alpha.extract()?)
    };
    Ok(Material {
        color: colored(from, "color")?,
        texture: field(from, "texture")?,
        emissive: field(from, "emissive")?,
        emissive_texture: field(from, "emissive_texture")?,
        metallic: field(from, "metallic")?,
        roughness: field(from, "roughness")?,
        surface_texture: field(from, "surface_texture")?,
        normal_texture: field(from, "normal_texture")?,
        unlit: field(from, "unlit")?,
        double_sided: field(from, "double_sided")?,
        alpha,
    })
}
