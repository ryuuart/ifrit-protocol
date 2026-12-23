//! A scene as plain values.
//!
//! Lengths are in the scene's own units, with x to the right, y up and z
//! toward the viewer. Colours are straight sRGB; light is in the units a
//! physically based renderer expects (lux for a sun, lumens for a lamp).

use std::sync::Arc;

use sigil_core::Color;

use crate::Instances;

/// Where the scene is seen from.
#[derive(Clone, Debug, PartialEq)]
pub struct Camera {
    pub position: [f32; 3],
    /// The point the camera looks at.
    pub target: [f32; 3],
    pub up: [f32; 3],
    /// The vertical field of view, in radians.
    pub fov: f32,
    /// How far off what is nearest and furthest may be to be seen. With a
    /// perspective what lies past `far` is seen as well.
    pub near: f32,
    pub far: f32,
    /// With a height the camera has no perspective and shows that many
    /// units from the bottom of the frame to the top.
    pub orthographic: Option<f32>,
}

impl Default for Camera {
    fn default() -> Self {
        Self {
            position: [0.0, 0.0, 5.0],
            target: [0.0, 0.0, 0.0],
            up: [0.0, 1.0, 0.0],
            fov: std::f32::consts::FRAC_PI_4,
            near: 0.1,
            far: 1000.0,
            orthographic: None,
        }
    }
}

/// Light that reaches every surface from every side.
#[derive(Clone, Debug, PartialEq)]
pub struct Ambient {
    pub color: Color,
    /// In candela per square metre. A white surface sends all of it back.
    pub brightness: f32,
}

impl Default for Ambient {
    fn default() -> Self {
        Self {
            color: Color::WHITE,
            brightness: 80.0,
        }
    }
}

#[derive(Clone, Debug, PartialEq)]
pub enum Light {
    /// Parallel light from far away, travelling along `direction`.
    Directional {
        direction: [f32; 3],
        color: Color,
        /// In lux.
        illuminance: f32,
        shadows: bool,
    },
    /// Light from a point in every direction.
    Point {
        position: [f32; 3],
        color: Color,
        /// In lumens.
        intensity: f32,
        /// Where the light has been brought smoothly to nothing; `None`
        /// leaves it to fall off with the square of the distance alone.
        range: Option<f32>,
        shadows: bool,
    },
    /// A cone of light from a point toward a target.
    Spot {
        position: [f32; 3],
        target: [f32; 3],
        color: Color,
        /// In lumens.
        intensity: f32,
        /// As a point's.
        range: Option<f32>,
        /// How far off its axis the light is still whole, in radians, and no
        /// more than `outer_cone_angle`. Between the two it falls to nothing.
        inner_cone_angle: f32,
        /// How far off its axis the light ends, in radians, less than a
        /// quarter turn.
        outer_cone_angle: f32,
        shadows: bool,
    },
}

/// The shape of an object, centred on its own origin.
#[derive(Clone, Debug)]
pub enum Mesh {
    /// A flat sheet in the x-y plane facing +z, textured edge to edge with
    /// the texture's top at +y.
    Rectangle { width: f32, height: f32 },
    Box { size: [f32; 3] },
    Sphere { radius: f32 },
    /// Standing along y.
    Cylinder { radius: f32, height: f32 },
    /// Lying in the x-z plane.
    Torus { minor: f32, major: f32 },
    /// Triangles given point by point. `normals` and `uvs` are as long as
    /// `positions`; every three `indices` are one triangle, wound
    /// anticlockwise seen from its front.
    ///
    /// The lists are shared, so a scene described again with the same
    /// lists is copied and compared without reading them: a mesh that
    /// stays the same from frame to frame costs nothing however many
    /// points it has.
    Triangles {
        positions: Arc<[[f32; 3]]>,
        normals: Arc<[[f32; 3]]>,
        uvs: Arc<[[f32; 2]]>,
        indices: Arc<[u32]>,
    },
}

/// Two meshes are equal when they are the same shape at the same measures;
/// lists that are one list are equal without being read.
impl PartialEq for Mesh {
    fn eq(&self, other: &Self) -> bool {
        fn same<T: PartialEq>(one: &Arc<[T]>, other: &Arc<[T]>) -> bool {
            Arc::ptr_eq(one, other) || one == other
        }
        match (self, other) {
            (Self::Rectangle { width, height }, Self::Rectangle { width: w, height: h }) => (width, height) == (w, h),
            (Self::Box { size }, Self::Box { size: other }) => size == other,
            (Self::Sphere { radius }, Self::Sphere { radius: other }) => radius == other,
            (Self::Cylinder { radius, height }, Self::Cylinder { radius: r, height: h }) => (radius, height) == (r, h),
            (Self::Torus { minor, major }, Self::Torus { minor: n, major: m }) => (minor, major) == (n, m),
            (
                Self::Triangles {
                    positions,
                    normals,
                    uvs,
                    indices,
                },
                Self::Triangles {
                    positions: p,
                    normals: n,
                    uvs: u,
                    indices: i,
                },
            ) => same(positions, p) && same(normals, n) && same(uvs, u) && same(indices, i),
            _ => false,
        }
    }
}

/// How a material's alpha is used.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Alpha {
    /// Alpha is ignored and the surface hides what is behind it.
    Opaque,
    /// The surface covers what is behind it in proportion to its alpha.
    Blend,
    /// The surface is cut away wherever its alpha is under the threshold.
    Mask(f32),
}

/// What a surface is made of.
#[derive(Clone, Debug, PartialEq)]
pub struct Material {
    /// The surface's colour, multiplied with `texture` where there is one.
    pub color: Color,
    /// The name of the texture that colours the surface.
    pub texture: Option<String>,
    /// Light the surface gives off, in linear red, green and blue; values
    /// over one are what a bloom spreads.
    pub emissive: [f32; 3],
    /// The name of the texture that says where the surface gives off light.
    pub emissive_texture: Option<String>,
    pub metallic: f32,
    pub roughness: f32,
    /// The name of the texture, of numbers and not colour, that says how
    /// rough the surface is in its green and how metallic in its blue.
    /// Each is multiplied with the number above it.
    pub surface_texture: Option<String>,
    /// The name of the texture, of numbers and not colour, that says
    /// which way the surface faces at every point, as a relief is lit.
    pub normal_texture: Option<String>,
    /// An unlit surface shows its colour as it is, whatever the lights, the
    /// exposure and, where there is no bloom, the tonemap.
    pub unlit: bool,
    /// A double sided surface is drawn, and lit, from behind too.
    pub double_sided: bool,
    pub alpha: Alpha,
}

impl Default for Material {
    fn default() -> Self {
        Self {
            color: Color::WHITE,
            texture: None,
            emissive: [0.0; 3],
            emissive_texture: None,
            metallic: 0.0,
            roughness: 0.5,
            surface_texture: None,
            normal_texture: None,
            unlit: false,
            double_sided: false,
            alpha: Alpha::Opaque,
        }
    }
}

impl Material {
    /// The names of the textures of colour the material wears.
    pub fn colors(&self) -> impl Iterator<Item = &str> {
        [&self.texture, &self.emissive_texture].into_iter().flatten().map(String::as_str)
    }

    /// The names of the textures of numbers the material wears.
    pub fn data(&self) -> impl Iterator<Item = &str> {
        [&self.surface_texture, &self.normal_texture].into_iter().flatten().map(String::as_str)
    }

    /// The names of every texture the material wears.
    pub fn textures(&self) -> impl Iterator<Item = &str> {
        self.colors().chain(self.data())
    }
}

/// One thing in the scene.
#[derive(Clone, Debug, PartialEq)]
pub struct Object {
    /// What tells this object from the others, and the same object apart
    /// from one frame to the next.
    pub key: String,
    pub mesh: Mesh,
    pub material: Material,
    pub translation: [f32; 3],
    /// A rotation as a quaternion: x, y, z, w.
    pub rotation: [f32; 4],
    pub scale: [f32; 3],
    /// With these the body is drawn once at each of their places, every
    /// one inside the object's own, and not where the object itself is.
    pub instances: Option<Instances>,
}

/// How light brighter than a screen can show is brought into range.
///
/// It is light that is brought into range, so unlit surfaces and the
/// background keep their colours under every one of them. A bloom spreads
/// what is brighter than white, so with one the whole frame is brought into
/// range after it, unlit surfaces and all.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Tonemap {
    /// Colours are shown as they are and clipped at white.
    None,
    /// Each of red, green and blue brought under white on its own, so a
    /// bright colour pales.
    Reinhard,
    /// How bright a colour is brought under white, its hue and its
    /// saturation kept.
    ReinhardLuminance,
    Aces,
    AgX,
    /// A neutral film-like curve that keeps hues as they brighten.
    #[default]
    Tony,
    /// The Khronos group's neutral curve: colours nearly as they are until
    /// they near white, and paler past it.
    Neutral,
}

/// Everything a render shows.
#[derive(Clone, Debug, PartialEq)]
pub struct Scene {
    pub camera: Camera,
    /// What is seen where no object is. With an alpha under one the frame
    /// is see-through there.
    pub background: Color,
    pub ambient: Ambient,
    pub lights: Vec<Light>,
    pub objects: Vec<Object>,
    /// How many times brighter lit surfaces and the light surfaces give off
    /// are seen, before a bloom and the tonemap; more than zero. The
    /// background and unlit surfaces keep their colours, but for a bloom's
    /// tonemap.
    pub exposure: f32,
    /// How strongly bright light spreads past its edges; `None` for none.
    pub bloom: Option<f32>,
    pub tonemap: Tonemap,
}

impl Default for Scene {
    fn default() -> Self {
        Self {
            camera: Camera::default(),
            background: Color::BLACK,
            ambient: Ambient::default(),
            lights: Vec::new(),
            objects: Vec::new(),
            exposure: 1.0,
            bloom: None,
            tonemap: Tonemap::default(),
        }
    }
}
