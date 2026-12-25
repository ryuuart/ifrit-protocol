//! The order in which the bodies that show what is behind them are drawn.

use std::collections::HashMap;

use bevy::asset::AssetId;
use bevy::core_pipeline::core_3d::{Transparent3d, TransparentSortingInfo3d};
use bevy::pbr::Transmissive3d;
use bevy::prelude::*;
use bevy::render::mesh::RenderMesh;
use bevy::render::render_asset::RenderAssets;
use bevy::render::render_phase::{SortedPhaseItem, ViewSortedRenderPhases};
use bevy::render::sync_world::MainEntity;
use bevy::render::{Extract, ExtractSchedule, Render, RenderApp, RenderSystems};

/// Every body of the scene that shows what is behind it, in the scene's order.
#[derive(Resource, Default)]
pub(super) struct Turns(pub(super) Vec<Entity>);

/// Has the bodies that show what is behind them drawn the farthest first, and
/// those as far off as each other in the scene's order.
///
/// workaround: the renderer keeps the list of these bodies from frame to
/// frame and notes where one is only when its mesh or its material is new, so
/// one that moves keeps its turn, and one that is painted anew loses its place
/// among those as far off. A body named in the renderer's
/// `DirtySpecializations` would have it noted anew, at the cost of the pipeline
/// of every body that moved being looked up again in every frame, and those as
/// far off would be in the order of a hash. So each frame the bodies are told
/// here where they are and are put in the scene's order, which the renderer's
/// sort leaves among bodies as far off as each other. The camera has the
/// renderer's `NoIndirectDrawing`, without which the device puts the bodies of
/// one draw in an order of its own.
pub(super) struct TurnsPlugin;

impl Plugin for TurnsPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<Turns>();
        if let Some(renderer) = app.get_sub_app_mut(RenderApp) {
            let sorting = (take_turns::<Transparent3d>, take_turns::<Transmissive3d>);
            renderer
                .init_resource::<Placed>()
                .add_systems(ExtractSchedule, place)
                .add_systems(Render, sorting.after(RenderSystems::Queue).before(RenderSystems::PhaseSort));
        }
    }
}

/// Where a body is in the frame that is being drawn.
struct Place {
    turn: usize,
    stands: GlobalTransform,
    mesh: AssetId<Mesh>,
}

#[derive(Resource, Default)]
struct Placed(HashMap<MainEntity, Place>);

fn place(mut placed: ResMut<Placed>, turns: Extract<Res<Turns>>, bodies: Extract<Query<(&GlobalTransform, &Mesh3d)>>) {
    placed.0.clear();
    for (turn, entity) in turns.0.iter().enumerate() {
        if let Ok((stands, mesh)) = bodies.get(*entity) {
            let _ = placed.0.insert((*entity).into(), Place { turn, stands: *stands, mesh: mesh.id() });
        }
    }
}

fn take_turns<Item: Sorted>(
    placed: Res<Placed>,
    meshes: Res<RenderAssets<RenderMesh>>,
    mut phases: ResMut<ViewSortedRenderPhases<Item>>,
) {
    for phase in phases.values_mut() {
        for ((_, entity), item) in &mut phase.items {
            if let Some(place) = placed.0.get(entity)
                && let Some(mesh) = meshes.get(place.mesh)
                && let TransparentSortingInfo3d::Sorted { mesh_center, .. } = item.sorting()
            {
                *mesh_center = place.stands.transform_point(mesh.aabb_center);
            }
        }
        phase.items.sort_by_key(|(_, entity), _| placed.0.get(entity).map_or(usize::MAX, |place| place.turn));
    }
}

/// What the renderer keeps in a list sorted by how far off it is.
trait Sorted: SortedPhaseItem {
    fn sorting(&mut self) -> &mut TransparentSortingInfo3d;
}

impl Sorted for Transparent3d {
    fn sorting(&mut self) -> &mut TransparentSortingInfo3d {
        &mut self.sorting_info
    }
}

impl Sorted for Transmissive3d {
    fn sorting(&mut self) -> &mut TransparentSortingInfo3d {
        &mut self.sorting_info
    }
}
