//! A scene whose things exist from one frame to the next, written to from
//! Python in whole batches.

use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use pyo3::buffer::PyBuffer;
use pyo3::exceptions::{PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList, PyTuple};
use sigil_world::{Body, Intersection, MaterialId, NodeId, Placing, Property, Ray, Rotation, Thing};

use super::{read_camera, read_light, read_material, read_mesh, read_places, read_setting};
use crate::convert::rows;

/// How deep groups may be in each other where they are mounted at once. Each
/// is read by a call within that for the one it is in, and a list that holds
/// itself would have no end.
const DEEPEST: usize = 200;

/// The bodies, groups, lights and cameras of a scene, each mounted once and
/// named by a number, and the materials its bodies wear, each added once and
/// named by a number apart from those. A world shows it once it is readied with it.
#[pyclass(module = "sigil._native", frozen)]
pub(crate) struct KeptScene {
    /// Shared with each world that is readied to render it.
    inner: Arc<Mutex<sigil_world::KeptScene>>,
}

impl KeptScene {
    pub(super) fn shared(&self) -> Arc<Mutex<sigil_world::KeptScene>> {
        Arc::clone(&self.inner)
    }
}

/// The scene itself, for as long as it is written to or read. A write is
/// done whole or not at all, so one that was cut short left nothing half
/// written.
pub(super) fn held(scene: &Mutex<sigil_world::KeptScene>) -> MutexGuard<'_, sigil_world::KeptScene> {
    scene.lock().unwrap_or_else(PoisonError::into_inner)
}

pub(super) fn refused(error: sigil_world::Error) -> PyErr {
    PyValueError::new_err(error.to_string())
}

#[pymethods]
impl KeptScene {
    #[new]
    fn new() -> Self {
        Self { inner: Arc::default() }
    }

    fn __len__(&self) -> usize {
        held(&self.inner).len()
    }

    /// States everything of the scene but its things: a dictionary as
    /// `World.stage` takes one, with no `objects`, `lights` or `camera`, which
    /// are mounted.
    fn set_setting(&self, setting: &Bound<'_, PyDict>) -> PyResult<()> {
        for mounted in ["objects", "lights", "camera"] {
            if setting.contains(mounted)? {
                return Err(PyValueError::new_err(format!(
                    "a kept scene's setting has no '{mounted}': what stands in the scene is mounted"
                )));
            }
        }
        held(&self.inner).set_setting(read_setting(setting)?).map_err(refused)
    }

    /// Adds things, the last of those the group `parent` holds or of those
    /// the scene itself does. A body is `(mesh, material, instances)`, its
    /// mesh and instances as an object described to `World.stage` has them and
    /// its material the number of one that was added, and a group is a list of
    /// things; both are on the origin of what holds them. A light is
    /// `("light", light)` and a camera `("camera", camera)`, each a dictionary
    /// as `World.stage` takes it, whose points are in the space of what holds
    /// it. Answers a number for every one, a group's before those of what it
    /// holds.
    fn mount(&self, parent: Option<u64>, things: &Bound<'_, PyList>) -> PyResult<Vec<u64>> {
        let things = read_things(things, 0)?;
        let named = held(&self.inner).mount(parent.map(Into::into), things).map_err(refused)?;
        Ok(numbers(named))
    }

    /// States the whole of what the group `parent` holds, or the scene
    /// itself, in order. One that another group held goes over to this one,
    /// with the placing it has. None that was held here may be left out: let
    /// go of it first.
    fn order(&self, parent: Option<u64>, children: Vec<u64>) -> PyResult<()> {
        held(&self.inner).order(parent.map(Into::into), &nodes(children)).map_err(refused)
    }

    /// Lets go of things, each with all it holds.
    fn release(&self, things: Vec<u64>) -> PyResult<()> {
        held(&self.inner).release(&nodes(things)).map_err(refused)
    }

    /// Adds materials for bodies to wear, each a dictionary as an object
    /// described to `World.stage` has it, and answers a number for each.
    fn add_materials(&self, materials: Vec<Bound<'_, PyDict>>) -> PyResult<Vec<u64>> {
        let materials = materials.iter().map(read_material).collect::<PyResult<_>>()?;
        held(&self.inner).add_materials(materials).map(numbers).map_err(refused)
    }

    /// Makes materials others, on every body that wears them, as
    /// `(material, dictionary)`. Answers the numbers of those that were let go,
    /// which stop no other.
    fn set_materials(&self, writes: Vec<(u64, Bound<'_, PyDict>)>) -> PyResult<Vec<u64>> {
        let writes = writes.iter().map(|(material, given)| Ok(((*material).into(), read_material(given)?)));
        let writes = writes.collect::<PyResult<_>>()?;
        held(&self.inner).set_materials(writes).map(numbers).map_err(refused)
    }

    /// Lets go of materials. One that bodies wear stays as it is for as long
    /// as any does, and takes no writes and no other wearers.
    fn release_materials(&self, materials: Vec<u64>) -> PyResult<()> {
        let materials: Vec<MaterialId> = materials.into_iter().map(Into::into).collect();
        held(&self.inner).release_materials(&materials).map_err(refused)
    }

    /// Names the camera the scene is seen through, or none with `None`. The
    /// only camera of a scene needs no name, and a scene with none is seen
    /// from where one that says nothing is.
    fn look_through(&self, camera: Option<u64>) -> PyResult<()> {
        held(&self.inner).look_through(camera.map(Into::into)).map_err(refused)
    }

    /// Says where bodies and groups are in what holds them. `nodes` is a
    /// buffer of 64-bit whole numbers, the things, and `rows` one of 64-bit
    /// numbers with a row for each: where it is (x, y, z), its rotation, and
    /// its scale along each axis. The rotation is three angles, in radians, about x, then
    /// y, then z, or four numbers, a quaternion (x, y, z, w), the same for
    /// every row. Answers the numbers of those that were let go, which stop
    /// no other.
    fn place(&self, py: Python<'_>, nodes: PyBuffer<u64>, rows: PyBuffer<f64>) -> PyResult<Vec<u64>> {
        let things = nodes.to_vec(py)?;
        let placings = placings(py, &rows, things.len())?;
        let places: Vec<_> = things.into_iter().map(NodeId::from).zip(placings).collect();
        held(&self.inner).place(&places).map(numbers).map_err(refused)
    }

    /// Gives things a property each, as `(node, property, value)` with the
    /// value as `mount` takes it. A body's property is `"mesh"`, `"material"`
    /// or `"instances"`, a light's is `"light"` and a camera's `"camera"`,
    /// which are all of it. `"visible"` is whether a body, a group or a light
    /// is there to see, with all that it holds. `"cast_shadow"` and
    /// `"receive_shadow"` are what a body or a group says of its part in the
    /// shadows, `None` for what holds it to say. Answers the numbers of those
    /// that were let go, which stop no other.
    fn set(&self, writes: Vec<(u64, String, Bound<'_, PyAny>)>) -> PyResult<Vec<u64>> {
        let writes = writes.into_iter().map(|(node, property, value)| {
            let property = match property.as_str() {
                "mesh" => Property::Mesh(read_mesh(value.cast()?)?),
                "material" => Property::Material(value.extract::<u64>()?.into()),
                "instances" => Property::Instances(read_places(&value)?),
                "light" => Property::Light(read_light(value.cast()?)?),
                "camera" => Property::Camera(read_camera(value.cast()?)?),
                "visible" => Property::Visible(value.extract()?),
                "cast_shadow" => Property::CastShadow(value.extract()?),
                "receive_shadow" => Property::ReceiveShadow(value.extract()?),
                other => {
                    return Err(PyValueError::new_err(format!(
                        "'{other}' is not a property of a thing: use mesh, material, instances, light, camera, visible, \
                         cast_shadow or receive_shadow"
                    )));
                }
            };
            Ok((node.into(), property))
        });
        let writes = writes.collect::<PyResult<Vec<_>>>()?;
        held(&self.inner).set(writes).map(numbers).map_err(refused)
    }

    /// A point of a body's or a group's own space, in the scene's, as it
    /// follows from all that was placed until now: nothing is rendered.
    fn to_global(&self, node: u64, point: [f32; 3]) -> PyResult<[f32; 3]> {
        held(&self.inner).to_global(node.into(), point).map_err(refused)
    }

    /// The way back from `to_global`. It is refused of a thing that is
    /// flattened by a scale of 0.
    fn to_local(&self, node: u64, point: [f32; 3]) -> PyResult<[f32; 3]> {
        held(&self.inner).to_local(node.into(), point).map_err(refused)
    }

    /// The upright box round a body, or round all that a group holds, in the
    /// scene's space: its least corner and its greatest. Where nothing takes
    /// up room both are where the thing itself is.
    fn bounds(&self, node: u64) -> PyResult<([f32; 3], [f32; 3])> {
        let bounds = held(&self.inner).bounds(node.into()).map_err(refused)?;
        Ok((bounds.min, bounds.max))
    }

    /// Where a frame of `width` by `height` shows a point of the scene through
    /// its camera, across and down from its upper left corner, and whether the
    /// point is in front of the camera: `((x, y), in_front)`.
    fn project(&self, point: [f32; 3], width: f32, height: f32) -> PyResult<([f32; 2], bool)> {
        let seen = held(&self.inner).project(point, [width, height]).map_err(refused)?;
        Ok((seen.at, seen.in_front))
    }

    /// The ray through a point of a frame of `width` by `height`, as where it
    /// starts and which way it goes, one unit long: all that may be seen there.
    fn ray(&self, x: f32, y: f32, width: f32, height: f32) -> PyResult<([f32; 3], [f32; 3])> {
        let ray = held(&self.inner).ray([x, y], [width, height]).map_err(refused)?;
        Ok((ray.origin, ray.direction))
    }

    /// The bodies a ray meets, the nearest first, each where it is met first:
    /// `(distance, point, normal, body, instance)`, the last `None` for a body
    /// with no instances, which is met once for each of its places otherwise.
    fn raycast(&self, origin: [f32; 3], direction: [f32; 3]) -> PyResult<Vec<Met>> {
        held(&self.inner).raycast(&Ray { origin, direction }).map(met).map_err(refused)
    }

    /// The bodies at a point of a frame of `width` by `height`, seen or behind
    /// another, as `raycast` answers those on the ray through it, without what
    /// the camera shows nothing of.
    fn raycast_from(&self, x: f32, y: f32, width: f32, height: f32) -> PyResult<Vec<Met>> {
        held(&self.inner).raycast_from([x, y], [width, height]).map(met).map_err(refused)
    }
}

/// How far off a body is met, where, which way it faces there, which it is,
/// and at which of its places.
type Met = (f32, [f32; 3], [f32; 3], u64, Option<usize>);

fn met(found: Vec<Intersection>) -> Vec<Met> {
    found.into_iter().map(|met| (met.distance, met.point, met.normal, met.body.into(), met.instance)).collect()
}

fn numbers<Name: Into<u64>>(names: Vec<Name>) -> Vec<u64> {
    names.into_iter().map(Into::into).collect()
}

fn nodes(numbers: Vec<u64>) -> Vec<NodeId> {
    numbers.into_iter().map(Into::into).collect()
}

fn read_things(from: &Bound<'_, PyList>, depth: usize) -> PyResult<Vec<Thing>> {
    if depth > DEEPEST {
        return Err(PyValueError::new_err(format!("groups mounted at once are {DEEPEST} deep in each other at the most")));
    }
    let things = from.iter().map(|thing| {
        if let Ok(group) = thing.cast::<PyList>() {
            return read_things(group, depth + 1).map(Thing::Group);
        }
        if let Ok((kind, given)) = thing.extract::<(String, Bound<'_, PyDict>)>() {
            return match kind.as_str() {
                "light" => read_light(&given).map(Thing::Light),
                "camera" => read_camera(&given).map(Thing::Camera),
                other => Err(PyValueError::new_err(format!("'{other}' is not a thing to mount: use light or camera"))),
            };
        }
        let Ok((mesh, material, instances)) = thing.extract::<(Bound<'_, PyTuple>, u64, Bound<'_, PyAny>)>()
        else {
            return Err(PyTypeError::new_err(format!(
                "a thing to mount is a body, (mesh, material, instances), a light, ('light', light), a camera, \
                 ('camera', camera), or a list of things, not {}",
                thing.repr()?
            )));
        };
        Ok(Thing::Body(Body { mesh: read_mesh(&mesh)?, material: material.into(), instances: read_places(&instances)? }))
    });
    things.collect()
}

/// The rows of a batch of places, nine or ten numbers each by how their
/// rotation is written.
fn placings(py: Python<'_>, given: &PyBuffer<f64>, count: usize) -> PyResult<Vec<Placing>> {
    let three = |x: f64, y: f64, z: f64| [x, y, z].map(|part| part as f32);
    let numbers = given.item_count();
    if numbers == count * 9 {
        let placing = |[x, y, z, about_x, about_y, about_z, across, up, deep]: [f64; 9]| Placing {
            position: three(x, y, z),
            rotation: Rotation::Turns([about_x, about_y, about_z]),
            scale: three(across, up, deep),
        };
        Ok(rows("rows", py, given)?.into_iter().map(placing).collect())
    } else if numbers == count * 10 {
        let placing = |[x, y, z, i, j, k, w, across, up, deep]: [f64; 10]| Placing {
            position: three(x, y, z),
            rotation: Rotation::Quaternion([i, j, k, w].map(|part| part as f32)),
            scale: three(across, up, deep),
        };
        Ok(rows("rows", py, given)?.into_iter().map(placing).collect())
    } else {
        Err(PyValueError::new_err(format!(
            "'rows' holds nine numbers a thing, or ten with a rotation of four, not {numbers} for {count}"
        )))
    }
}
