//! How the shadows of a scene's lights are set, so that they come out the
//! same whatever unit the scene's lengths are in.
//!
//! The renderer's own settings are lengths that suit a scene in metres.
//! Those here are counted in what grows with the scene: the texels of a
//! shadow map where it falls, how far the camera is from what it looks at
//! and how far back the scene goes.

use bevy::camera::CameraUpdateSystems;
use bevy::camera::visibility::VisibilitySystems;
use bevy::light::cluster::{ClusterConfig, ClusterFarZMode, ClusterZConfig};
use bevy::light::{
    CascadeShadowConfig, CascadeShadowConfigBuilder, Cascades, DirectionalLightShadowMap, PointLightShadowMap,
    SimulationLightSystems,
};
use bevy::math::Vec3A;
use bevy::math::Vec4Swizzles;
use bevy::prelude::*;

use super::lights::ENDLESS;
use crate::Instances;
use crate::scene::{Camera, Light, Shadows};

/// How far the renderer brings a surface toward the light, along with lifting
/// it off itself: a length, which the lift leaves nothing for.
///
/// workaround: the renderer hands a surface's shader nothing of a light that
/// is a scene's own to say, and this is the one number of a light's shadows
/// that is not used otherwise. So it holds how many samples the shadow of a
/// light with a size has, as many times too small as the shader takes it for:
/// a length no scene could show.
///
/// In a frame that is `finer` than what it is shown as, each point has half as
/// many, for four points make a pixel.
pub(super) fn nudge(shadows: Shadows, sized: bool, finer: bool) -> f32 {
    const COUNTED: f32 = (1u64 << 40) as f32;
    let samples = if finer { shadows.samples.div_ceil(2) } else { shadows.samples };
    if sized { samples as f32 / COUNTED } else { 0.0 }
}

/// How many texels of a light's map a surface is lifted off itself before it is
/// asked what shades it, where that is not said.
pub(super) fn lift(shadows: Shadows, sized: bool) -> f32 {
    // The renderer blurs the shadow of a light with no size over as many
    // texels as that, and so no texel of a surface shades its neighbour.
    shadows.normal_bias.unwrap_or(if sized { 0.5 } else { 1.8 })
}

/// How far off the near side is of a map a lamp or a spot sees through, which
/// is `half_angle` wide from its middle to its side: as far as leaves the ball
/// the light comes from before the map, but for its corners, which lie on it.
/// The shader of what casts shadows, `cast.wesl`, tells how large the ball is by
/// this and leaves out the rest of it.
///
/// A body casts its shadow however close it is to a light with no size: closer
/// than anything in a scene. A map holds how near a body is as a fraction of
/// this, in numbers as fine for a small one as for a large.
pub(super) fn nearest(radius: f32, half_angle: f32) -> f32 {
    const CLOSEST: f32 = 1.0e-6;
    (radius / (1.0 + 2.0 * half_angle.tan().powi(2)).sqrt()).max(CLOSEST)
}

/// Has the shadow maps of these lights be of their full size, and those that none
/// of them casts a shadow in of the least there can be.
///
/// The renderer has a map for the lamps, of six sides, and one for the suns and
/// the spots whether or not a light casts anything, and they take more of the
/// device than all else in a small frame. A rectangle and a disc of light have
/// the map of a lamp. How fine a map is goes into how far a light lifts a surface
/// off itself, which the renderer works out for a light when it is written, so this
/// comes before the light that is the first to cast shadows is.
pub(super) fn keep_maps<'light>(world: &mut World, lights: impl Iterator<Item = &'light Light>) {
    let [mut lamps, mut others] = [LEAST; 2];
    for light in lights.filter(|light| light.shadows().is_some()) {
        match light {
            Light::Point { .. } | Light::Rect { .. } | Light::Disk { .. } => lamps = PointLightShadowMap::default().size,
            Light::Directional { .. } | Light::Spot { .. } => others = DirectionalLightShadowMap::default().size,
        }
    }
    if world.resource::<PointLightShadowMap>().size != lamps {
        world.insert_resource(PointLightShadowMap { size: lamps });
    }
    if world.resource::<DirectionalLightShadowMap>().size != others {
        world.insert_resource(DirectionalLightShadowMap { size: others });
    }
}

/// How many texels wide a map is that nothing is drawn into. The renderer hands
/// every surface's shader a map of each kind, so there is always one.
const LEAST: usize = 1;

/// The furthest a scene is counted as going back, beyond which numbers this
/// size leave a renderer nothing to divide.
const FURTHEST: f32 = 1.0e7;

/// How far a body, with all its places, reaches from its own origin before
/// it is scaled.
#[derive(Component, Clone, Copy, Debug, PartialEq)]
pub(super) struct Reach(f32);

impl Reach {
    /// Of a body whose mesh reaches as far as `radius`.
    pub(super) fn of(radius: f32, instances: Option<&Instances>) -> Self {
        let Some(instances) = instances else { return Self(radius) };
        let reach = instances.places().iter().map(|place| {
            Vec3::from(place.translation).length() + radius * Vec3::from(place.scale).abs().max_element()
        });
        Self(reach.fold(0.0, f32::max))
    }
}

/// For whom the depth of a scene is worked out.
#[derive(Resource, Default)]
pub(super) struct Sight {
    /// The camera, where it is in the scene itself, once there was a frame.
    pub(super) camera: Option<Camera>,
    /// Whether there is a light that asks how deep the scene is.
    pub(super) deep: bool,
    /// Whether there is a light that reaches only a part of the scene: any but a sun.
    pub(super) reaching: bool,
}

/// How many times the depth of a scene was worked out.
#[derive(Resource, Default)]
pub(super) struct Measured(pub(super) u64);

/// Has the shadows of a sun, and the parts of the frame that are each lit by
/// the lights that reach them, lie as deep as the scene does.
///
/// Where a body is in the world is told by all it is in, which the renderer
/// works out for what moved, so this comes right after that and before
/// anything reads how deep the scene is. It looks at the bodies only when one
/// of them moved, came, went, or was hidden or shown, or the camera is another,
/// or a sun came. One that is hidden is no part of the scene.
pub(super) struct DepthPlugin;

impl Plugin for DepthPlugin {
    fn build(&self, app: &mut App) {
        // The renderer's first step is taken before there is a light.
        keep_maps(app.world_mut(), std::iter::empty());
        app.init_resource::<Sight>().init_resource::<Measured>().add_systems(
            PostUpdate,
            (
                measure
                    .after(TransformSystems::Propagate)
                    .after(VisibilitySystems::VisibilityPropagate)
                    .after(CameraUpdateSystems)
                    .before(VisibilitySystems::UpdateFrusta)
                    .before(SimulationLightSystems::UpdateDirectionalLightCascades)
                    .before(SimulationLightSystems::AssignLightsToClusters),
                raise
                    .after(SimulationLightSystems::UpdateDirectionalLightCascades)
                    .before(SimulationLightSystems::UpdateLightFrusta),
            ),
        );
    }
}

/// Bodies that stand elsewhere in the world than they did, reach further or
/// less far, or were hidden or shown, the new ones among them.
type Moved = (With<Reach>, Or<(Changed<GlobalTransform>, Changed<Reach>, Changed<InheritedVisibility>)>);

/// Every body, and whether it is there to see.
type Reaching = (&'static GlobalTransform, &'static Reach, &'static InheritedVisibility);

/// Where the bodies that are there to see are, and how far each reaches.
fn seen<'a>(bodies: &'a Query<Reaching>) -> impl Iterator<Item = (&'a GlobalTransform, &'a Reach)> {
    bodies.iter().filter(|(.., visible)| visible.get()).map(|(stands, reach, _)| (stands, reach))
}

fn measure(
    sight: Res<Sight>,
    moved: Query<(), Moved>,
    mut gone: RemovedComponents<Reach>,
    bodies: Query<Reaching>,
    mut views: Query<(&mut ClusterConfig, &mut Projection)>,
    mut suns: Query<(&mut CascadeShadowConfig, Ref<DirectionalLight>)>,
    mut measured: ResMut<Measured>,
) {
    // Those gone are read whatever else there is, or they would be found again in the next frame.
    let fewer = gone.read().count() > 0;
    let Some(camera) = sight.camera.as_ref().filter(|_| sight.deep) else { return };
    let risen = suns.iter().any(|(_, sun)| sun.is_added());
    if !(sight.is_changed() || fewer || risen || !moved.is_empty()) {
        return;
    }
    measured.0 += 1;
    let depth = Depth::of(camera, seen(&bodies));
    let far = depth.deepest.max(camera.far);
    for (mut parts, mut projection) in &mut views {
        if sight.reaching {
            *parts = lit_parts(far);
        }
        // With a perspective this cuts nothing off, and leaves out the lights
        // whose reach begins beyond it.
        if let Projection::Perspective(perspective) = &mut *projection {
            perspective.far = far;
        }
    }
    let cascades = depth.cascades();
    for (mut shared, _) in &mut suns {
        *shared = cascades.clone();
    }
}

/// Has the maps of a sun that has a size reach up to the highest of the bodies
/// between it and what is lit.
///
/// workaround: the renderer has each map of a sun begin at the part of the
/// view it is for, and lays what is before that flat on its near side. A body
/// so laid is in the way, which is all a sharp shadow asks, but how far off
/// it is, by which a soft one widens, is lost.
fn raise(mut suns: Query<(&DirectionalLight, &mut Cascades)>, bodies: Query<Reaching>) {
    for (_, mut maps) in suns.iter_mut().filter(|(sun, _)| sun.shadow_maps_enabled && sun.shadow_depth_bias > 0.0) {
        for map in maps.cascades.values_mut().flatten() {
            let (toward, near) = (map.world_from_cascade.z_axis.xyz(), map.world_from_cascade.w_axis.xyz());
            let above = seen(&bodies)
                .map(|(stands, reach)| (stands.translation() - near).dot(toward) + reach.0 * stretch(stands))
                .fold(0.0, f32::max);
            // Depth is 1 on the near side of a map and 0 on its far side, which stays.
            let deep = map.clip_from_cascade.z_axis.z.recip();
            let share = deep / (deep + above);
            map.world_from_cascade.w_axis += (toward * above).extend(0.0);
            map.clip_from_cascade.z_axis.z *= share;
            let squeezed = Mat4::from_scale(Vec3::new(1.0, 1.0, share));
            map.clip_from_world = squeezed * map.clip_from_world;
        }
    }
}

/// How many times as long as it was a length may come to be under a
/// transform, or a little more than that where it leans.
fn stretch(stands: &GlobalTransform) -> f32 {
    let matrix = stands.affine().matrix3;
    let squared = matrix.transpose() * matrix;
    let row = |row: Vec3A| row.abs().element_sum();
    row(squared.x_axis).max(row(squared.y_axis)).max(row(squared.z_axis)).sqrt()
}

/// How far before the camera a scene goes.
struct Depth {
    /// How far off what the camera looks at is.
    looked_at: f32,
    /// How far off the furthest of what the camera sees is, or a little more.
    deepest: f32,
}

impl Depth {
    /// The depth of what stands in the world, as far as the camera sees it. One with
    /// no perspective sees nothing past its far, and one that has sees
    /// whatever is before it.
    fn of<'a>(camera: &Camera, bodies: impl Iterator<Item = (&'a GlobalTransform, &'a Reach)>) -> Self {
        let position = Vec3::from(camera.position);
        let sight = Vec3::from(camera.target) - position;
        let (ahead, looked_at) = (sight.normalize_or_zero(), sight.length());
        let deepest = bodies
            .map(|(stands, reach)| (stands.translation() - position).dot(ahead) + reach.0 * stretch(stands))
            .fold(0.0, f32::max);
        let looked_at = if looked_at > 0.0 { looked_at } else { deepest.max(1.0) };
        // The scene's depth is counted in doublings, so that the maps hold still
        // while something in it moves.
        let doublings = (deepest / looked_at).max(f32::MIN_POSITIVE).log2().ceil();
        let seen = if camera.orthographic.is_some() { camera.far } else { camera.far.max(FURTHEST) };
        Self { looked_at, deepest: (looked_at * doublings.exp2()).min(seen) }
    }

    /// How the shadows of a sun are shared out over it: the first of its maps
    /// as deep as what the camera looks at, or half as deep as the scene where
    /// that is less, and the last as deep as the scene.
    fn cascades(&self) -> CascadeShadowConfig {
        CascadeShadowConfigBuilder {
            minimum_distance: 0.0,
            first_cascade_far_bound: self.looked_at.min(self.deepest / 2.0),
            maximum_distance: self.deepest,
            ..CascadeShadowConfigBuilder::default()
        }
        .build()
    }
}

/// The parts of a view that are each lit by the lights that reach them, as
/// many as the renderer makes of its own accord. They lie as deep as the
/// view and the scene do, and not as deep as the lights of the frame before
/// reached. One that no lamp, spot, rectangle or disc of light shines in is all
/// one part, since the renderer goes through the parts of every view in each frame.
fn lit_parts(far: f32) -> ClusterConfig {
    let far = far.min(ENDLESS);
    ClusterConfig::FixedZ {
        total: 4096,
        z_slices: 24,
        z_config: ClusterZConfig {
            first_slice_depth: far / 200.0,
            far_z_mode: ClusterFarZMode::Constant(far),
        },
        dynamic_resizing: true,
    }
}

#[cfg(test)]
mod tests {
    use bevy::app::AppLabel;
    use bevy::light::cluster::Clusters;
    use bevy::pbr::ViewShadowBindings;
    use bevy::render::RenderApp;
    use sigil_core::Color;

    use crate::scene::{Light, Object, Scene, Shadows};
    use crate::world::{World, on_a_device};
    use crate::{Camera, Material, Mesh};

    /// How wide the maps are that the last frame was drawn with, that of the
    /// lamps and that of the suns and the spots.
    fn maps(world: &mut World) -> [u32; 2] {
        let renderer = world.apps.sub_apps.get_mut(&RenderApp.intern()).unwrap().world_mut();
        let mut views = renderer.query::<&ViewShadowBindings>();
        let widths: Vec<_> = views
            .iter(renderer)
            .map(|maps| [maps.point_light_depth_texture.width(), maps.directional_light_depth_texture.width()])
            .collect();
        assert!(!widths.is_empty() && widths.iter().all(|width| *width == widths[0]), "{widths:?}");
        widths[0]
    }

    /// A ball over a floor, under one light.
    fn under(light: Light) -> Scene {
        let object = |key: &str, mesh, height| Object {
            key: key.to_owned(),
            mesh,
            material: Material::default(),
            translation: [0.0, height, 0.0],
            rotation: [0.0, 0.0, 0.0, 1.0],
            scale: [1.0; 3],
            instances: None,
            cast_shadow: true,
            receive_shadow: true,
        };
        Scene {
            camera: Camera { position: [0.0, 3.0, 4.0], ..Camera::default() },
            lights: vec![light],
            objects: vec![
                object("ball", Mesh::Sphere { radius: 0.5 }, 0.8),
                object("floor", Mesh::Box { size: [6.0, 0.1, 6.0], radius: 0.0 }, 0.0),
            ],
            ..Scene::default()
        }
    }

    /// A light of a kind, with such shadows or none.
    type Shining = fn(Option<Shadows>) -> Light;

    /// One of each kind, and how wide the maps are of a world that it casts shadows in.
    const KINDS: [(Shining, [u32; 2]); 5] = {
        const COLOR: Color = Color::WHITE;
        const TARGET: [f32; 3] = [0.0; 3];
        const POSITION: [f32; 3] = [1.0, 3.0, 1.0];
        const INTENSITY: f32 = 90_000.0;
        [
            (|shadows| Light::Directional { direction: [-1.0, -3.0, -1.0], color: COLOR, illuminance: 9_000.0, angular_size: 0.0, shadows }, [1, 2048]),
            (|shadows| Light::Point { position: POSITION, color: COLOR, intensity: INTENSITY, range: None, radius: 0.0, shadows }, [1024, 1]),
            (
                |shadows| {
                    let [inner_cone_angle, outer_cone_angle] = [0.4, 0.7];
                    Light::Spot { position: POSITION, target: TARGET, color: COLOR, intensity: INTENSITY, range: None, inner_cone_angle, outer_cone_angle, radius: 0.0, shadows }
                },
                [1, 2048],
            ),
            (|shadows| Light::Rect { position: POSITION, target: TARGET, width: 1.0, height: 0.5, color: COLOR, intensity: INTENSITY, range: None, shadows }, [1024, 1]),
            (|shadows| Light::Disk { position: POSITION, target: TARGET, radius: 0.4, color: COLOR, intensity: INTENSITY, range: None, shadows }, [1024, 1]),
        ]
    };

    /// A world whose frames are large enough to tell a shadow in.
    fn world() -> Option<World> {
        let mut world = on_a_device()?;
        world.resize(64, 64).unwrap();
        Some(world)
    }

    #[test]
    fn a_world_has_the_shadow_maps_its_lights_cast_into_and_a_shadow_asked_for_later_is_as_one_from_the_start() {
        let Some(mut kept) = world() else { return };
        for (light, casting) in KINDS {
            let (bare, shaded) = (under(light(None)), under(light(Some(Shadows::default()))));
            let lit = kept.render(&bare).unwrap();
            assert_eq!(maps(&mut kept), [1, 1], "{:?}", bare.lights);
            let cast = kept.render(&shaded).unwrap();
            assert_eq!(maps(&mut kept), casting, "{:?}", shaded.lights);
            assert_ne!(lit, cast, "nothing is shaded by {:?}", shaded.lights);
            assert_eq!(cast, world().unwrap().render(&shaded).unwrap(), "{:?}", shaded.lights);
            assert_eq!(kept.render(&bare).unwrap(), lit);
            assert_eq!(maps(&mut kept), [1, 1], "{:?}", bare.lights);
        }
    }

    #[test]
    fn a_view_is_in_parts_only_while_a_light_that_reaches_some_of_it_shines_and_is_lit_as_one_that_was_from_the_start() {
        let Some(mut kept) = world() else { return };
        let parts = |world: &World| world.apps.main.world().get::<Clusters>(world.camera).unwrap().dimensions.element_product();
        let (sun, _) = KINDS[0];
        for (light, _) in KINDS {
            let (sunlit, mut both) = (under(sun(None)), under(sun(None)));
            both.lights.push(light(None));
            let before = kept.render(&sunlit).unwrap();
            assert_eq!(parts(&kept), 1);
            let after = kept.render(&both).unwrap();
            assert_eq!(parts(&kept) > 1, !both.lights[1].is_sun(), "{:?}", both.lights[1]);
            assert_ne!(before, after, "nothing is lit by {:?}", both.lights[1]);
            assert_eq!(after, world().unwrap().render(&both).unwrap(), "{:?}", both.lights[1]);
            assert_eq!(kept.render(&sunlit).unwrap(), before);
            assert_eq!(parts(&kept), 1);
        }
    }
}
