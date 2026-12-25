//! A scene as plain values.
//!
//! Lengths are in the scene's own units, with x to the right, y up and z
//! toward the viewer. Colours are straight sRGB; light is in the units a
//! physically based renderer expects (lux for a sun, lumens for a lamp).

use std::collections::HashMap;
use std::sync::Arc;

use sigil_core::Color;

use crate::{Error, Instances, Texel};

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
    /// With a ground the light is of two colours, as under a sky: `color`
    /// comes from straight above and this from straight below, and a
    /// surface is lit by each as far as it faces it, one that faces the
    /// horizon by half of both.
    pub ground: Option<Color>,
}

impl Default for Ambient {
    fn default() -> Self {
        Self {
            color: Color::WHITE,
            brightness: 80.0,
            ground: None,
        }
    }
}

/// The surroundings of a scene as a picture of them, which lights every
/// surface and is what a smooth one mirrors.
///
/// Where a scene has one its [`Ambient`] light is left out: the picture is
/// all of the surroundings.
#[derive(Clone, Debug, PartialEq)]
pub struct Environment {
    /// The name of the texture that is the panorama: everything round a
    /// point on one sheet twice as wide as it is high, the way round
    /// running across it and the way up along it (an equirectangular
    /// panorama). Its middle is what is seen looking along -z, its top
    /// what is straight above.
    pub texture: String,
    /// What white in the panorama stands for, in candela per square metre.
    /// Nothing in it is brighter than that, a sun no more than a wall, so
    /// what casts light of its own is a [`Light`]. Where the panorama is
    /// see-through it gives as much less light.
    pub brightness: f32,
    /// How much of that light a surface scatters, as many times what it would:
    /// with none, what mirrors nothing is lit by the scene's lights alone.
    pub diffuse: f32,
    /// How much of it a surface mirrors, its coat and its sheen among it.
    /// Neither changes the panorama where it is seen itself.
    pub specular: f32,
    /// How far the surroundings are turned about the y axis, in radians,
    /// anticlockwise seen from above.
    pub rotation: f32,
    /// Whether the panorama is seen where no object is, in place of the
    /// scene's background. It is light, so unlike a background it goes
    /// through the exposure and the tonemap, as a mirror beside it shows it.
    /// It covers the frame, over a see-through background too. A camera with
    /// no perspective looks one way at every point, and sees the one colour
    /// that lies there.
    pub shown: bool,
}

/// The shadows a light casts, as far as they are more than whether it does.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Shadows {
    /// How many places of a light that has a size are asked whether they are
    /// seen, for each point it lights. More make a wide shadow smoother, and
    /// cost more. For a lamp, a spot and a sun it is rounded up to a multiple
    /// of eight. In a frame of
    /// [`Samples::Sixteen`], where four points make a pixel, each has half as
    /// many. A light with no size asks for none of them.
    pub samples: u32,
    /// How far a surface is lifted off itself before it is asked what shades
    /// it, in texels of the light's shadow map. Less lets a shadow begin
    /// nearer to what casts it, and too little has surfaces shade themselves.
    /// `None` is as much as a light of its kind needs: half a texel for one
    /// that has a size, whose map is held against a surface as it leans, and
    /// 1.8 for one that has none, whose map is not.
    pub normal_bias: Option<f32>,
}

impl Shadows {
    /// The most samples a light may ask for.
    pub const MOST_SAMPLES: u32 = 256;
}

impl Default for Shadows {
    fn default() -> Self {
        Self { samples: 128, normal_bias: None }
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
        /// How wide what gives the light is, seen from the scene, in
        /// radians: 0 for light whose every ray goes one way. The wider it
        /// is, the sooner its shadows soften away from what casts them.
        angular_size: f32,
        shadows: Option<Shadows>,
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
        /// How large the ball is that the light comes from. Its light
        /// falls on a surface as a point's does, its shadows are as soft as
        /// such a ball's, and what a smooth surface mirrors of it is that
        /// large, and dimmer than a ball that sends out so much light is.
        /// What is in the ball casts no shadow.
        radius: f32,
        shadows: Option<Shadows>,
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
        /// As a point's.
        radius: f32,
        shadows: Option<Shadows>,
    },
    /// Light from one face of a rectangle, as a window or a soft box
    /// gives: it wraps round what it lights, and a smooth surface mirrors
    /// it as a rectangle. Its shadows are as soft as it is large.
    Rect {
        /// The middle of the rectangle.
        position: [f32; 3],
        /// The point its lit face is turned toward.
        target: [f32; 3],
        /// Its size across, which lies level unless it faces straight up
        /// or down, and its size the other way.
        width: f32,
        height: f32,
        color: Color,
        /// In lumens, all of them out of the one face: far off it lights
        /// what it faces four times as brightly as a point of as many does,
        /// whose light goes every way.
        intensity: f32,
        /// As a point's, counted from the middle of the rectangle.
        range: Option<f32>,
        shadows: Option<Shadows>,
    },
    /// Light from one face of a disc, as a round panel or a ring flash gives. In
    /// all else it is as a rectangle's.
    Disk {
        /// The middle of the disc.
        position: [f32; 3],
        /// The point its lit face is turned toward.
        target: [f32; 3],
        radius: f32,
        color: Color,
        /// In lumens, all of them out of the one face, as a rectangle's are.
        intensity: f32,
        /// As a point's, counted from the middle of the disc.
        range: Option<f32>,
        shadows: Option<Shadows>,
    },
}

impl Light {
    /// Whether the light comes from one direction, as a sun's.
    pub(crate) fn is_sun(&self) -> bool {
        matches!(self, Self::Directional { .. })
    }

    /// Whether it casts shadows and has a size, by which they are soft.
    pub(crate) fn is_soft(&self) -> bool {
        self.shadows().is_some()
            && match *self {
                Self::Directional { angular_size: size, .. }
                | Self::Point { radius: size, .. }
                | Self::Spot { radius: size, .. } => size > 0.0,
                Self::Rect { .. } | Self::Disk { .. } => true,
            }
    }

    /// The shadows it casts, if it casts any.
    pub fn shadows(&self) -> Option<Shadows> {
        match *self {
            Self::Directional { shadows, .. }
            | Self::Point { shadows, .. }
            | Self::Spot { shadows, .. }
            | Self::Rect { shadows, .. }
            | Self::Disk { shadows, .. } => shadows,
        }
    }
}

/// The shape of an object, centred on its own origin.
#[derive(Clone, Debug)]
pub enum Mesh {
    /// A flat sheet in the x-y plane facing +z, textured edge to edge with
    /// the texture's top at +y.
    Rectangle { width: f32, height: f32 },
    /// A solid of six faces. Its edges and corners are rounded to `radius`,
    /// which is no more than half of its least side however much is asked for,
    /// and are sharp where that is 0.
    Box { size: [f32; 3], radius: f32 },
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
            (Self::Box { size, radius }, Self::Box { size: s, radius: r }) => (size, radius) == (s, r),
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
    /// The surface covers what is behind it in proportion to its alpha, mixed
    /// as on a page: by the mean of their encoded colours, or under a bloom by
    /// that of their light.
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
    /// The name of the texture, of numbers and not colour, that says how much
    /// there is of the layers a surface has: of its `clearcoat` in red, of how
    /// rough that is in green, and of the light its `transmission` lets
    /// through in blue. Each is multiplied with the number the layer states.
    pub layer_texture: Option<String>,
    /// The name of the texture, of numbers and not colour, that says which way
    /// the clearcoat faces at every point. Without one it is smooth over
    /// whatever the surface under it is shaped as.
    pub clearcoat_normal_texture: Option<String>,
    /// The name of the texture, of numbers and not colour, that says which way
    /// the shine is drawn out at every point in its red and its green, as a
    /// `normal_texture` says a way along the surface, and how far in its blue.
    /// The two turn and weigh the `anisotropy`. It is glTF's
    /// `anisotropyTexture` but for this: each way is at twice its angle, so
    /// that a way and its opposite, which are one, are the same texel, and what
    /// lies between two texels is a way between theirs.
    pub anisotropy_texture: Option<String>,
    /// The name of the texture that colours the `sheen`.
    pub sheen_texture: Option<String>,
    /// The name of the texture, of numbers and not colour, that says in its red
    /// how much there is of the `iridescence` and in its green how thick its
    /// film is, each multiplied with the number the layer states.
    pub iridescence_texture: Option<String>,
    /// How strongly a surface that is not metal mirrors what it faces
    /// head on, as glTF's `KHR_materials_specular` counts it: 1 is what its
    /// `ior` gives, 0 a surface that mirrors nothing.
    pub specular: f32,
    /// The colour of what a surface that is not metal mirrors head on.
    pub specular_color: Color,
    /// The index of refraction: how much the material slows light, which
    /// is how strongly it mirrors head on and how far it bends what is
    /// seen through it. 1.5 is glass and most plastics, 1.33 water.
    pub ior: f32,
    /// A clear layer over the surface, as lacquer or a glaze is.
    pub clearcoat: Option<Clearcoat>,
    /// Light let through the surface, as glass or a leaf lets it.
    pub transmission: Option<Transmission>,
    /// Shine drawn out along one direction of the surface, as on brushed
    /// metal.
    pub anisotropy: Option<Anisotropy>,
    /// The soft shine of fibres seen along the surface, as on velvet.
    pub sheen: Option<Sheen>,
    /// The colours of a thin film over the surface, as on a soap bubble or on
    /// oil.
    pub iridescence: Option<Iridescence>,
    /// An unlit surface shows its colour as it is, whatever the lights, the
    /// exposure and, where there is no bloom, the tonemap.
    pub unlit: bool,
    /// A double sided surface is drawn, and lit, from behind too.
    pub double_sided: bool,
    pub alpha: Alpha,
}

/// A clear layer over a surface, with a shine of its own on top of what is
/// under it. The measures are glTF's `KHR_materials_clearcoat`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Clearcoat {
    /// How much of a layer there is, from 0 to 1.
    pub factor: f32,
    /// How rough the layer is, apart from the surface under it.
    pub roughness: f32,
}

impl Default for Clearcoat {
    fn default() -> Self {
        Self {
            factor: 1.0,
            roughness: 0.0,
        }
    }
}

/// Light let through a surface. `factor` is glTF's
/// `KHR_materials_transmission`, `diffuse` its
/// `KHR_materials_diffuse_transmission`, and the rest its
/// `KHR_materials_volume`.
#[derive(Clone, Debug, PartialEq)]
pub struct Transmission {
    /// How much of the light that is not mirrored goes through and is seen
    /// through the surface, bent and blurred by its roughness, from 0 to 1.
    pub factor: f32,
    /// How much of the light that falls on the back of the surface is
    /// scattered out of its front, as through paper or a leaf, from 0 to 1.
    /// It comes out in the surface's colour.
    pub diffuse: f32,
    /// How thick the body under the surface is, in the units of its mesh, so
    /// that it grows with the object's scale; what is seen through it is
    /// bent by that much glass. 0 is a thin sheet, which bends and colours
    /// nothing.
    pub thickness: f32,
    /// How far light goes through the body before it has taken on
    /// `attenuation_color`, in the scene's units; infinite for a body that
    /// colours nothing.
    pub attenuation_distance: f32,
    /// The colour white light has after `attenuation_distance` of the body.
    pub attenuation_color: Color,
    /// How far the body splits the colours of what is seen through it: 20 over
    /// the Abbe number of the glass, as glTF's `KHR_materials_dispersion` counts
    /// it. 0 splits nothing, and nothing does without a `thickness`.
    pub dispersion: f32,
}

impl Default for Transmission {
    fn default() -> Self {
        Self {
            factor: 1.0,
            diffuse: 0.0,
            thickness: 0.0,
            attenuation_distance: f32::INFINITY,
            attenuation_color: Color::WHITE,
            dispersion: 0.0,
        }
    }
}

/// Shine drawn out along one direction of a surface. The measures are
/// glTF's `KHR_materials_anisotropy`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Anisotropy {
    /// How far the shine is drawn out, from 0 to 1.
    pub strength: f32,
    /// The direction it is drawn out along, in radians anticlockwise from
    /// the way the surface's texture runs across it.
    pub rotation: f32,
}

/// The soft shine of fibres seen along a surface. The measures are glTF's
/// `KHR_materials_sheen`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Sheen {
    /// The colour of the shine; black is none.
    pub color: Color,
    /// How widely the shine spreads from the edge of what is seen, from 0
    /// to 1.
    pub roughness: f32,
}

/// A film over a surface that is about as thick as a wave of light is long,
/// and so mirrors a colour that turns with the angle it is seen at. The
/// measures are glTF's `KHR_materials_iridescence`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Iridescence {
    /// How much of a film there is, from 0 to 1.
    pub factor: f32,
    /// The film's index of refraction.
    pub ior: f32,
    /// How thick the film is, in nanometres.
    pub thickness: f32,
}

impl Default for Iridescence {
    fn default() -> Self {
        Self {
            factor: 1.0,
            ior: 1.3,
            thickness: 400.0,
        }
    }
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
            layer_texture: None,
            clearcoat_normal_texture: None,
            anisotropy_texture: None,
            sheen_texture: None,
            iridescence_texture: None,
            specular: 1.0,
            specular_color: Color::WHITE,
            ior: 1.5,
            clearcoat: None,
            transmission: None,
            anisotropy: None,
            sheen: None,
            iridescence: None,
            unlit: false,
            double_sided: false,
            alpha: Alpha::Opaque,
        }
    }
}

impl Material {
    /// The names of the textures of colour the material wears.
    pub fn colors(&self) -> impl Iterator<Item = &str> {
        [&self.texture, &self.emissive_texture, &self.sheen_texture].into_iter().flatten().map(String::as_str)
    }

    /// The names of the textures of numbers the material wears.
    pub fn data(&self) -> impl Iterator<Item = &str> {
        [
            &self.surface_texture,
            &self.normal_texture,
            &self.layer_texture,
            &self.clearcoat_normal_texture,
            &self.anisotropy_texture,
            &self.iridescence_texture,
        ]
        .into_iter()
        .flatten()
        .map(String::as_str)
    }

    /// The names of every texture the material wears.
    pub fn textures(&self) -> impl Iterator<Item = &str> {
        self.colors().chain(self.data())
    }

    /// Whether another wears the same textures, read alike.
    pub(crate) fn wears_as(&self, other: &Self) -> bool {
        self.colors().eq(other.colors()) && self.data().eq(other.data())
    }

    /// Whether the material needs to know which way its texture runs across a
    /// surface at every point.
    pub(crate) fn oriented(&self) -> bool {
        self.normal_texture.is_some() || self.clearcoat_normal_texture.is_some() || self.turned()
    }

    /// Whether the material's shine is drawn out along one direction.
    pub(crate) fn turned(&self) -> bool {
        self.anisotropy.is_some_and(|anisotropy| anisotropy.strength > 0.0)
    }

    /// Whether light that falls on the back of a surface of this comes out of
    /// its front.
    pub(crate) fn lit_from_behind(&self) -> bool {
        self.transmission.as_ref().is_some_and(|transmission| transmission.diffuse > 0.0)
    }

    /// Whether the frame behind a surface of this is seen through it.
    pub(crate) fn seen_through(&self) -> bool {
        !self.unlit && self.transmission.as_ref().is_some_and(|transmission| transmission.factor > 0.0)
    }

    /// Whether what is behind a surface of this shows, through it or past
    /// what it covers, so that its bodies are drawn the farthest first.
    pub(crate) fn shows_behind(&self) -> bool {
        self.seen_through() || self.alpha == Alpha::Blend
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
    /// Whether it casts shadows, for whatever light.
    pub cast_shadow: bool,
    /// Whether the shadows of others, and its own, fall on it.
    pub receive_shadow: bool,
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
    /// The surroundings as a picture, which then stand in place of the
    /// ambient light.
    pub environment: Option<Environment>,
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

impl Scene {
    /// All of the scene but what stands in it, its lights and its camera.
    pub fn setting(&self) -> Setting {
        Setting {
            background: self.background,
            ambient: self.ambient.clone(),
            environment: self.environment.clone(),
            exposure: self.exposure,
            bloom: self.bloom,
            tonemap: self.tonemap,
        }
    }

    /// The name of every texture the scene wears, and what it is read as.
    pub fn textures(&self) -> Result<HashMap<String, Texel>, Error> {
        worn(self.objects.iter().map(|object| &object.material), self.environment.as_ref())
    }
}

/// All of a scene but what stands in it, its lights and its camera: what
/// surrounds it and how it is shown. Each of these is what a [`Scene`] has
/// under the same name.
#[derive(Clone, Debug, PartialEq)]
pub struct Setting {
    pub background: Color,
    pub ambient: Ambient,
    pub environment: Option<Environment>,
    pub exposure: f32,
    pub bloom: Option<f32>,
    pub tonemap: Tonemap,
}

impl Default for Setting {
    fn default() -> Self {
        Scene::default().setting()
    }
}

/// The name of every texture some materials and the surroundings of a scene
/// wear, and what it is read as. A texture is read one way.
pub(crate) fn worn<'a>(
    materials: impl Iterator<Item = &'a Material>,
    environment: Option<&Environment>,
) -> Result<HashMap<String, Texel>, Error> {
    let mut texels: HashMap<String, Texel> = HashMap::new();
    let materials = materials.flat_map(|material| {
        let colors = material.colors().map(|name| (name, Texel::Color));
        colors.chain(material.data().map(|name| (name, Texel::Data)))
    });
    for (name, texel) in materials.chain(environment.map(|around| (around.texture.as_str(), Texel::Color))) {
        match texels.get(name) {
            None => {
                let _ = texels.insert(name.to_owned(), texel);
            }
            Some(before) if *before != texel => {
                return Err(Error::Value(format!("the texture '{name}' is worn both as colour and as a map of numbers")));
            }
            Some(_) => {}
        }
    }
    Ok(texels)
}

impl Default for Scene {
    fn default() -> Self {
        Self {
            camera: Camera::default(),
            background: Color::BLACK,
            ambient: Ambient::default(),
            environment: None,
            lights: Vec::new(),
            objects: Vec::new(),
            exposure: 1.0,
            bloom: None,
            tonemap: Tonemap::default(),
        }
    }
}
