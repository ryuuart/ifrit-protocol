//! A scene in three dimensions read from Python values and rendered.

use std::collections::HashMap;
use std::sync::{Arc, Mutex};
use std::sync::atomic::{AtomicU64, Ordering};

use pyo3::buffer::PyBuffer;
use pyo3::exceptions::{PyKeyError, PyTypeError, PyValueError};
use pyo3::intern;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyString, PyTuple};
use sigil_world::{
    Alpha, Ambient, Anisotropy, Camera, Clearcoat, Counts, Environment, Iridescence, Light, Material, Mesh, Object, Place,
    Samples, Scene, Setting, Shadows, Sheen, Texel, Tonemap, Transmission,
};

use crate::convert::{color, colors, failed, refused, rows};
use crate::device::Device;
use crate::own_thread::OwnThread;
use crate::picture::Image;

mod kept;

pub(crate) use kept::KeptScene;

/// How many different things worlds have been readied to render, all
/// worlds together, so that no two of them go by one number.
static READIED: AtomicU64 = AtomicU64::new(0);

/// Triangles given point by point, read once: a scene that shows them in
/// every frame hands the renderer the same lists without reading them
/// again. With no `normals` each point faces the way its triangles do.
#[pyclass(module = "sigil._native", frozen)]
pub(crate) struct Triangles {
    mesh: Mesh,
}

#[pymethods]
impl Triangles {
    /// `normals` and `uvs` are as long as `positions`, and every three
    /// `indices` are one triangle over them, wound anticlockwise seen from
    /// its front. With no `normals` each point faces the way its triangles do.
    #[new]
    fn new(
        positions: Vec<[f64; 3]>,
        normals: Option<Vec<[f32; 3]>>,
        uvs: Vec<[f32; 2]>,
        indices: Vec<u32>,
    ) -> PyResult<Self> {
        let mesh = Mesh::triangles(positions, normals, uvs, indices).map_err(|error| refused(error.into()))?;
        Ok(Self { mesh })
    }
}

/// The places one body of a scene is drawn at, read once: a scene that
/// shows them in every frame hands the renderer the same lists without
/// reading them again.
#[pyclass(module = "sigil._native", frozen)]
pub(crate) struct Instances {
    inner: sigil_world::Instances,
}

#[pymethods]
impl Instances {
    /// `places` is a buffer of 32-bit numbers, ten a place: where it is
    /// (x, y, z), its rotation as a quaternion (x, y, z, w) and its scale
    /// along each axis. `colors` is one of four a place, the colour the
    /// body has there in place of its material's.
    #[new]
    #[pyo3(signature = (places, colors=None))]
    fn new(py: Python<'_>, places: PyBuffer<f32>, colors: Option<PyBuffer<f32>>) -> PyResult<Self> {
        let place = |[x, y, z, i, j, k, w, across, up, deep]: [f32; 10]| Place {
            translation: [x, y, z],
            rotation: [i, j, k, w],
            scale: [across, up, deep],
        };
        let places = rows("places", py, &places)?.into_iter().map(place).collect();
        let colors = colors.map(|given| self::colors("colors", py, &given)).transpose()?;
        sigil_world::Instances::new(places, colors)
            .map(|inner| Self { inner })
            .map_err(refused)
    }

    fn __len__(&self) -> usize {
        self.inner.places().len()
    }
}

/// A renderer of scenes whose surfaces wear, as their materials, images
/// and the surfaces of the frame the world is drawn in.
#[pyclass(module = "sigil._native")]
pub(crate) struct World {
    inner: OwnThread<sigil_world::World>,
    /// The image each texture name shows, by the image's identity, and
    /// what its bytes were read as.
    shown: HashMap<String, (u64, Texel)>,
    /// The scene the world was last readied to render.
    staged: Option<Staged>,
    /// The surface of the frame each texture name is filled from, and what
    /// it is read as.
    worn: Vec<(String, String, Texel)>,
    /// What each texture filled from a surface was last filled with, where
    /// the surface could tell: the number it went by, and what it was read
    /// as.
    filled: HashMap<String, (u64, Texel)>,
    /// A number for what the world was last readied to render, apart
    /// from the surfaces it wears.
    version: u64,
}

/// What a world was readied to render.
enum Staged {
    /// A scene described whole.
    Described(Scene),
    /// A scene that is kept, and the number its writes went by.
    Kept { scene: Arc<Mutex<sigil_world::KeptScene>>, revision: u64 },
}

impl PartialEq for Staged {
    fn eq(&self, other: &Self) -> bool {
        match (self, other) {
            (Self::Described(one), Self::Described(other)) => one == other,
            (Self::Kept { scene: one, revision: of_one }, Self::Kept { scene: other, revision: of_other }) => {
                Arc::ptr_eq(one, other) && of_one == of_other
            }
            _ => false,
        }
    }
}

impl World {
    /// The frame's size in pixels.
    pub(crate) fn size(&self) -> PyResult<(u32, u32)> {
        Ok(self.inner.get()?.size())
    }

    /// A number that stays the same while the world is readied with the
    /// same scene, at the same size, wearing the same images and the same
    /// names of surfaces. What those surfaces hold is theirs to tell.
    pub(crate) fn version(&self) -> u64 {
        self.version
    }

    /// The surfaces of the frame the readied scene wears.
    pub(crate) fn reads(&self) -> Vec<String> {
        self.worn.iter().map(|(_, surface, _)| surface.clone()).collect()
    }

    /// The surfaces the readied scene wears that it need not be handed again,
    /// each with the number it went by when every texture filled from it last
    /// was.
    pub(crate) fn copies(&self) -> HashMap<String, u64> {
        let Ok(world) = self.inner.get() else { return HashMap::new() };
        let mut copies: HashMap<&str, Option<u64>> = HashMap::with_capacity(self.worn.len());
        for (name, surface, texel) in &self.worn {
            let filled = self.filled.get(name).filter(|(_, read_as)| read_as == texel && world.has_texture(name));
            let number = filled.map(|(version, _)| *version);
            let every = copies.entry(surface).or_insert(number);
            if *every != number {
                *every = None;
            }
        }
        copies.into_iter().filter_map(|(surface, number)| Some((surface.to_owned(), number?))).collect()
    }

    /// Renders the scene the world was readied with into a texture of the
    /// device it shares, wearing `surfaces` under the names it reads them
    /// by. A surface that goes by the number it went by when its texture
    /// was last filled holds the same pixels, and is not read again, so it need
    /// not be among them.
    pub(crate) fn render_into(
        &mut self,
        target: &wgpu::TextureView,
        surfaces: &HashMap<String, sigil_compositor::Region>,
        versions: &HashMap<String, u64>,
    ) -> sigil_core::Result<()> {
        let Some(staged) = &self.staged else {
            return Err(sigil_core::Error::new("a world is rendered once it has been given a scene"));
        };
        let world = self.inner.get_mut()?;
        for (name, surface, texel) in &self.worn {
            let now = versions.get(surface).map(|version| (*version, *texel));
            if now.is_some() && self.filled.get(name) == now.as_ref() && world.has_texture(name) {
                continue;
            }
            let Some(made) = surfaces.get(surface) else {
                return Err(sigil_core::Error::new(format!(
                    "the texture '{name}' is the surface '{surface}', which the frame did not make"
                )));
            };
            world.set_texture_from(name, &made.view, *texel);
            match now {
                Some(now) => self.filled.insert(name.clone(), now),
                None => self.filled.remove(name),
            };
        }
        match staged {
            Staged::Described(scene) => world.render_into(scene, target),
            Staged::Kept { scene, .. } => world.render_kept_into(&mut kept::held(scene), target),
        }
    }
}

#[pymethods]
impl World {
    /// The most pixels a frame may have either way.
    #[classattr]
    const LARGEST_SIDE: u32 = sigil_world::World::LARGEST_SIDE;

    /// Starts a renderer on `device`, the graphics device everything else
    /// in a frame is drawn on, for frames of `width` by `height` pixels.
    #[new]
    fn new(device: &Device, width: u32, height: u32) -> PyResult<Self> {
        let gpu = device.gpu();
        let inner = sigil_world::World::on(
            gpu.instance.clone(),
            gpu.adapter.clone(),
            gpu.device.clone(),
            gpu.queue.clone(),
            width,
            height,
        );
        Ok(Self {
            inner: OwnThread::new("a World", inner.map_err(failed)?),
            shown: HashMap::new(),
            staged: None,
            worn: Vec::new(),
            filled: HashMap::new(),
            version: READIED.fetch_add(1, Ordering::Relaxed),
        })
    }

    /// Readies a scene to be rendered into a frame of `width` by `height`
    /// pixels, each looked at in 1, 4 or 16 places as `samples` says, without
    /// rendering it. A world readied is a source a
    /// device's frame can read: the device has it render into a texture
    /// of the frame's, where the frame stays.
    ///
    /// `scene` is a dictionary of `camera`, `background`, `ambient`,
    /// `lights`, `objects`, `exposure`, `bloom` and `tonemap`, and of an
    /// `environment` where it has one. What a material, a light or the
    /// ambient light has beyond the plain ones (a material's `specular`,
    /// `specular_color`, `ior`, `clearcoat`, `transmission`, `anisotropy`,
    /// `sheen` and `iridescence`, and the textures its layers wear: `layer_texture`, whose red
    /// is of the clear coat, green of its roughness and blue of the
    /// transmission, `clearcoat_normal_texture`, `anisotropy_texture`, which has
    /// each way at twice its angle,
    /// `sheen_texture` and `iridescence_texture`, whose red is of the film and
    /// green of its thickness; a light's `radius`, the ambient light's `ground`) is
    /// in its dictionary only where it has it. `textures` maps every texture name
    /// the scene's materials wear, and its environment's, to an `Image`, or
    /// to the name of a surface of the frame the world is drawn in, which the
    /// world then reads on the device; a name that is not in it is
    /// forgotten. A texture is read as colour where a material wears it
    /// as its colour, its light or its sheen's colour and where it is the
    /// environment, and as numbers where a material wears it as any other.
    #[pyo3(signature = (scene, textures, width, height, samples=4))]
    fn stage(
        &mut self,
        scene: &Bound<'_, PyDict>,
        textures: &Bound<'_, PyDict>,
        width: u32,
        height: u32,
        samples: u32,
    ) -> PyResult<()> {
        let scene = read_scene(scene)?;
        let texels = scene.textures().map_err(kept::refused)?;
        self.ready(Staged::Described(scene), &texels, textures, width, height, samples)
    }

    /// Readies a kept scene to be rendered as `stage` does a described one.
    /// What is written to it afterwards is drawn once it is readied again. One
    /// with several cameras, none of them named to be looked through, is
    /// refused.
    #[pyo3(signature = (scene, textures, width, height, samples=4))]
    fn stage_kept(
        &mut self,
        scene: &KeptScene,
        textures: &Bound<'_, PyDict>,
        width: u32,
        height: u32,
        samples: u32,
    ) -> PyResult<()> {
        let scene = scene.shared();
        let (texels, revision) = {
            let mut kept = kept::held(&scene);
            let _ = kept.camera().map_err(kept::refused)?;
            (kept.textures().map_err(kept::refused)?.clone(), kept.revision())
        };
        self.ready(Staged::Kept { scene, revision }, &texels, textures, width, height, samples)
    }

    /// What the world did for its renderer since it was made, by name:
    /// `placed`, the things that stood already and were placed elsewhere;
    /// `lights`, the lights that were made, or written for anything but where
    /// they are;
    /// `meshes` and `painted`, the meshes and the materials of bodies that
    /// were made or written; and `measured`, the times how deep the scene is
    /// was worked out.
    fn counts(&self) -> PyResult<HashMap<&'static str, u64>> {
        let Counts { placed, lights, meshes, painted, measured } = self.inner.get()?.counts();
        let counts = [
            ("placed", placed),
            ("lights", lights),
            ("meshes", meshes),
            ("painted", painted),
            ("measured", measured),
        ];
        Ok(HashMap::from(counts))
    }
}

impl World {
    /// Readies a scene that wears `texels`, given as `textures`.
    fn ready(
        &mut self,
        staged: Staged,
        texels: &HashMap<String, Texel>,
        textures: &Bound<'_, PyDict>,
        width: u32,
        height: u32,
        samples: u32,
    ) -> PyResult<()> {
        let samples = match samples {
            1 => Samples::One,
            4 => Samples::Four,
            16 => Samples::Sixteen,
            _ => return Err(PyValueError::new_err(format!("a pixel is looked at in 1, 4 or 16 places, not {samples}"))),
        };
        let world = self.inner.get_mut()?;
        let resized = (world.size(), world.samples()) != ((width, height), samples);
        world.resize(width, height).map_err(refused)?;
        world.sample(samples);
        let mut given = HashMap::with_capacity(textures.len());
        let mut worn = Vec::new();
        let mut names = std::collections::HashSet::with_capacity(textures.len());
        for (name, source) in textures.iter() {
            let name: String = name.extract()?;
            let texel = texels.get(name.as_str()).copied().unwrap_or(Texel::Color);
            if let Ok(image) = source.cast::<Image>() {
                let image = &image.get().inner;
                let shown = (image.id(), texel);
                if self.shown.get(&name) != Some(&shown) {
                    world
                        .set_texture(&name, image.width(), image.height(), image.rgba8().to_vec(), texel)
                        .map_err(refused)?;
                }
                let _ = given.insert(name.clone(), shown);
                let _ = self.filled.remove(&name);
            } else if let Ok(surface) = source.extract::<String>() {
                // The frame gives the texture its size and its pixels when
                // it draws the world.
                worn.push((name.clone(), surface, texel));
            } else {
                return Err(PyTypeError::new_err(format!(
                    "the texture '{name}' is neither an Image nor the name of a surface"
                )));
            }
            let _ = names.insert(name);
        }
        world.retain_textures(|name| names.contains(name));
        self.filled.retain(|name, _| names.contains(name));
        let same = !resized && self.shown == given && self.worn == worn && self.staged.as_ref() == Some(&staged);
        if !same {
            self.version = READIED.fetch_add(1, Ordering::Relaxed);
        }
        self.shown = given;
        self.worn = worn;
        self.staged = Some(staged);
        Ok(())
    }
}

/// A key of a description, made into text of Python's once and not at every
/// object of every frame.
macro_rules! key {
    ($from:ident, $name:literal) => {
        intern!($from.py(), $name)
    };
}

/// A value a description must carry under `name`.
fn field<'py, T>(from: &Bound<'py, PyDict>, name: &Bound<'py, PyString>) -> PyResult<T>
where
    T: for<'a> FromPyObject<'a, 'py>,
    for<'a> <T as FromPyObject<'a, 'py>>::Error: Into<PyErr>,
{
    let Some(value) = from.get_item(name)? else {
        return Err(PyKeyError::new_err(format!("a scene's description has no '{name}' here")));
    };
    read(&value, name)
}

fn read<'py, T>(value: &Bound<'py, PyAny>, name: &Bound<'py, PyString>) -> PyResult<T>
where
    T: for<'a> FromPyObject<'a, 'py>,
    for<'a> <T as FromPyObject<'a, 'py>>::Error: Into<PyErr>,
{
    value.extract::<T>().map_err(|problem| {
        let problem: PyErr = problem.into();
        PyTypeError::new_err(format!("'{name}' in a scene's description: {problem}"))
    })
}

/// A value a description carries under `name` only where it has one.
fn given<'py, T>(from: &Bound<'py, PyDict>, name: &Bound<'py, PyString>) -> PyResult<Option<T>>
where
    T: for<'a> FromPyObject<'a, 'py>,
    for<'a> <T as FromPyObject<'a, 'py>>::Error: Into<PyErr>,
{
    from.get_item(name)?.map(|value| read(&value, name)).transpose()
}

fn colored<'py>(from: &Bound<'py, PyDict>, name: &Bound<'py, PyString>) -> PyResult<sigil_core::Color> {
    let Some(value) = from.get_item(name)? else {
        return Err(PyKeyError::new_err(format!("a scene's description has no '{name}' here")));
    };
    color(&value)
}

/// A colour a description carries under `name` only where it has one.
fn given_color<'py>(from: &Bound<'py, PyDict>, name: &Bound<'py, PyString>) -> PyResult<Option<sigil_core::Color>> {
    from.get_item(name)?.map(|value| color(&value)).transpose()
}

fn read_scene(from: &Bound<'_, PyDict>) -> PyResult<Scene> {
    let objects: Vec<Bound<'_, PyDict>> = field(from, key!(from, "objects"))?;
    let objects = objects.iter().map(read_object).collect::<PyResult<_>>()?;
    let camera: Bound<'_, PyDict> = field(from, key!(from, "camera"))?;
    let camera = read_camera(&camera)?;
    let lights: Vec<Bound<'_, PyDict>> = field(from, key!(from, "lights"))?;
    let lights = lights.iter().map(read_light).collect::<PyResult<_>>()?;
    let Setting { background, ambient, environment, exposure, bloom, tonemap } = read_setting(from)?;
    Ok(Scene { camera, background, ambient, environment, lights, objects, exposure, bloom, tonemap })
}

/// All a description says but its objects, its lights and its camera.
fn read_setting(from: &Bound<'_, PyDict>) -> PyResult<Setting> {
    let ambient: Bound<'_, PyDict> = field(from, key!(from, "ambient"))?;
    let tonemap: String = field(from, key!(from, "tonemap"))?;
    Ok(Setting {
        background: colored(from, key!(from, "background"))?,
        ambient: Ambient {
            color: colored(&ambient, key!(ambient, "color"))?,
            brightness: field(&ambient, key!(ambient, "brightness"))?,
            ground: given_color(&ambient, key!(ambient, "ground"))?,
        },
        environment: given::<Bound<'_, PyDict>>(from, key!(from, "environment"))?.map(|around| read_environment(&around)).transpose()?,
        exposure: field(from, key!(from, "exposure"))?,
        bloom: field(from, key!(from, "bloom"))?,
        tonemap: match tonemap.as_str() {
            "none" => Tonemap::None,
            "reinhard" => Tonemap::Reinhard,
            "reinhard-luminance" => Tonemap::ReinhardLuminance,
            "aces" => Tonemap::Aces,
            "agx" => Tonemap::AgX,
            "tony" => Tonemap::Tony,
            "neutral" => Tonemap::Neutral,
            other => {
                return Err(PyValueError::new_err(format!(
                    "'{other}' is not a tonemap: use none, reinhard, reinhard-luminance, aces, agx, tony or neutral"
                )));
            }
        },
    })
}

fn read_camera(from: &Bound<'_, PyDict>) -> PyResult<Camera> {
    Ok(Camera {
        position: field(from, key!(from, "position"))?,
        target: field(from, key!(from, "target"))?,
        up: field(from, key!(from, "up"))?,
        fov: field(from, key!(from, "fov"))?,
        near: field(from, key!(from, "near"))?,
        far: field(from, key!(from, "far"))?,
        orthographic: field(from, key!(from, "orthographic"))?,
    })
}

fn read_environment(from: &Bound<'_, PyDict>) -> PyResult<Environment> {
    Ok(Environment {
        texture: field(from, key!(from, "texture"))?,
        brightness: field(from, key!(from, "brightness"))?,
        diffuse: field(from, key!(from, "diffuse"))?,
        specular: field(from, key!(from, "specular"))?,
        rotation: field(from, key!(from, "rotation"))?,
        shown: field(from, key!(from, "shown"))?,
    })
}

/// The shadows a light casts, which one that casts none has nothing said of.
fn read_shadows(from: &Bound<'_, PyDict>) -> PyResult<Option<Shadows>> {
    let casts: bool = field(from, key!(from, "shadows"))?;
    let usual = Shadows::default();
    Ok(if casts {
        Some(Shadows {
            samples: given(from, key!(from, "shadow_samples"))?.unwrap_or(usual.samples),
            normal_bias: given(from, key!(from, "shadow_normal_bias"))?.or(usual.normal_bias),
        })
    } else {
        None
    })
}

fn read_light(from: &Bound<'_, PyDict>) -> PyResult<Light> {
    let kind: String = field(from, key!(from, "kind"))?;
    Ok(match kind.as_str() {
        "directional" => Light::Directional {
            direction: field(from, key!(from, "direction"))?,
            color: colored(from, key!(from, "color"))?,
            illuminance: field(from, key!(from, "illuminance"))?,
            angular_size: given(from, key!(from, "angular_size"))?.unwrap_or(0.0),
            shadows: read_shadows(from)?,
        },
        "point" => Light::Point {
            position: field(from, key!(from, "position"))?,
            color: colored(from, key!(from, "color"))?,
            intensity: field(from, key!(from, "intensity"))?,
            range: field(from, key!(from, "range"))?,
            radius: given(from, key!(from, "radius"))?.unwrap_or(0.0),
            shadows: read_shadows(from)?,
        },
        "spot" => Light::Spot {
            position: field(from, key!(from, "position"))?,
            target: field(from, key!(from, "target"))?,
            color: colored(from, key!(from, "color"))?,
            intensity: field(from, key!(from, "intensity"))?,
            range: field(from, key!(from, "range"))?,
            inner_cone_angle: field(from, key!(from, "inner_cone_angle"))?,
            outer_cone_angle: field(from, key!(from, "outer_cone_angle"))?,
            radius: given(from, key!(from, "radius"))?.unwrap_or(0.0),
            shadows: read_shadows(from)?,
        },
        "rect" => Light::Rect {
            position: field(from, key!(from, "position"))?,
            target: field(from, key!(from, "target"))?,
            width: field(from, key!(from, "width"))?,
            height: field(from, key!(from, "height"))?,
            color: colored(from, key!(from, "color"))?,
            intensity: field(from, key!(from, "intensity"))?,
            range: field(from, key!(from, "range"))?,
            shadows: read_shadows(from)?,
        },
        "disk" => Light::Disk {
            position: field(from, key!(from, "position"))?,
            target: field(from, key!(from, "target"))?,
            radius: field(from, key!(from, "radius"))?,
            color: colored(from, key!(from, "color"))?,
            intensity: field(from, key!(from, "intensity"))?,
            range: field(from, key!(from, "range"))?,
            shadows: read_shadows(from)?,
        },
        other => {
            return Err(PyValueError::new_err(format!(
                "'{other}' is not a light: use directional, point, spot, rect or disk"
            )));
        }
    })
}

fn read_object(from: &Bound<'_, PyDict>) -> PyResult<Object> {
    let mesh: Bound<'_, PyTuple> = field(from, key!(from, "mesh"))?;
    let material: Bound<'_, PyDict> = field(from, key!(from, "material"))?;
    Ok(Object {
        key: field(from, key!(from, "key"))?,
        mesh: read_mesh(&mesh)?,
        material: read_material(&material)?,
        translation: field(from, key!(from, "translation"))?,
        rotation: field(from, key!(from, "rotation"))?,
        scale: field(from, key!(from, "scale"))?,
        instances: read_instances(from)?,
        cast_shadow: field(from, key!(from, "cast_shadow"))?,
        receive_shadow: field(from, key!(from, "receive_shadow"))?,
    })
}

/// The places an object is drawn at, which only one drawn at many has.
fn read_instances(from: &Bound<'_, PyDict>) -> PyResult<Option<sigil_world::Instances>> {
    from.get_item(key!(from, "instances"))?.map_or(Ok(None), |given| read_places(&given))
}

fn read_places(given: &Bound<'_, PyAny>) -> PyResult<Option<sigil_world::Instances>> {
    if given.is_none() {
        return Ok(None);
    }
    let Ok(instances) = given.cast::<Instances>() else {
        return Err(PyTypeError::new_err(format!(
            "the places an object is drawn at are given as Instances, not as {}",
            given.get_type().name()?
        )));
    };
    Ok(Some(instances.get().inner.clone()))
}

/// A mesh is its kind followed by that kind's measures, a box's radius only
/// where its edges are rounded; triangles are followed by the `Triangles` they are.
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
            radius: if from.len() > 4 { measure(4)? } else { 0.0 },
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
        "triangles" => {
            let given = from.get_item(1)?;
            let Ok(triangles) = given.cast::<Triangles>() else {
                return Err(PyTypeError::new_err(format!(
                    "a mesh of triangles is given as Triangles, which read its points once, not as {}",
                    given.get_type().name()?
                )));
            };
            triangles.get().mesh.clone()
        }
        other => {
            return Err(PyValueError::new_err(format!(
                "'{other}' is not a mesh: use rectangle, box, sphere, cylinder, torus or triangles"
            )));
        }
    })
}

fn read_material(from: &Bound<'_, PyDict>) -> PyResult<Material> {
    let Some(alpha) = from.get_item(key!(from, "alpha"))? else {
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
    let plain = Material::default();
    let layer = |name| given::<Bound<'_, PyDict>>(from, name);
    Ok(Material {
        color: colored(from, key!(from, "color"))?,
        texture: field(from, key!(from, "texture"))?,
        emissive: field(from, key!(from, "emissive"))?,
        emissive_texture: field(from, key!(from, "emissive_texture"))?,
        metallic: field(from, key!(from, "metallic"))?,
        roughness: field(from, key!(from, "roughness"))?,
        surface_texture: field(from, key!(from, "surface_texture"))?,
        normal_texture: field(from, key!(from, "normal_texture"))?,
        layer_texture: given(from, key!(from, "layer_texture"))?,
        clearcoat_normal_texture: given(from, key!(from, "clearcoat_normal_texture"))?,
        anisotropy_texture: given(from, key!(from, "anisotropy_texture"))?,
        sheen_texture: given(from, key!(from, "sheen_texture"))?,
        iridescence_texture: given(from, key!(from, "iridescence_texture"))?,
        unlit: field(from, key!(from, "unlit"))?,
        double_sided: field(from, key!(from, "double_sided"))?,
        specular: given(from, key!(from, "specular"))?.unwrap_or(plain.specular),
        specular_color: given_color(from, key!(from, "specular_color"))?.unwrap_or(plain.specular_color),
        ior: given(from, key!(from, "ior"))?.unwrap_or(plain.ior),
        clearcoat: layer(key!(from, "clearcoat"))?.map(|coat| read_clearcoat(&coat)).transpose()?,
        transmission: layer(key!(from, "transmission"))?.map(|through| read_transmission(&through)).transpose()?,
        anisotropy: layer(key!(from, "anisotropy"))?.map(|drawn| read_anisotropy(&drawn)).transpose()?,
        sheen: layer(key!(from, "sheen"))?.map(|sheen| read_sheen(&sheen)).transpose()?,
        iridescence: layer(key!(from, "iridescence"))?.map(|film| read_iridescence(&film)).transpose()?,
        alpha,
    })
}

fn read_clearcoat(from: &Bound<'_, PyDict>) -> PyResult<Clearcoat> {
    Ok(Clearcoat {
        factor: field(from, key!(from, "factor"))?,
        roughness: field(from, key!(from, "roughness"))?,
    })
}

fn read_transmission(from: &Bound<'_, PyDict>) -> PyResult<Transmission> {
    Ok(Transmission {
        factor: field(from, key!(from, "factor"))?,
        diffuse: field(from, key!(from, "diffuse"))?,
        thickness: field(from, key!(from, "thickness"))?,
        attenuation_distance: field(from, key!(from, "attenuation_distance"))?,
        attenuation_color: colored(from, key!(from, "attenuation_color"))?,
        dispersion: field(from, key!(from, "dispersion"))?,
    })
}

fn read_anisotropy(from: &Bound<'_, PyDict>) -> PyResult<Anisotropy> {
    Ok(Anisotropy {
        strength: field(from, key!(from, "strength"))?,
        rotation: field(from, key!(from, "rotation"))?,
    })
}

fn read_iridescence(from: &Bound<'_, PyDict>) -> PyResult<Iridescence> {
    Ok(Iridescence {
        factor: field(from, key!(from, "factor"))?,
        ior: field(from, key!(from, "ior"))?,
        thickness: field(from, key!(from, "thickness"))?,
    })
}

fn read_sheen(from: &Bound<'_, PyDict>) -> PyResult<Sheen> {
    Ok(Sheen {
        color: colored(from, key!(from, "color"))?,
        roughness: field(from, key!(from, "roughness"))?,
    })
}
