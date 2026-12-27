//! How the renderer goes through its systems in a frame.

use bevy::app::{MainScheduleOrder, RunFixedMainLoop};
use bevy::ecs::message::{MessageRegistry, ShouldUpdateMessages};
use bevy::ecs::schedule::{ScheduleLabel, Schedules, SingleThreadedExecutor};
use bevy::prelude::*;
use bevy::render::{ExtractSchedule, RenderApp};

/// Has every system of the renderer run on the thread that asks for a frame,
/// one after another, and leaves out the steps of a fixed length of time.
///
/// The renderer's own way is to hand each system to another thread and wait. There
/// are hundreds of them in a frame, and most have next to nothing to do in a scene
/// of a few bodies, less than it takes to hand them over, which a page of many
/// worlds pays for each. A system that goes through every body still shares that
/// out among threads itself.
///
/// Nothing here goes by steps of a fixed length. The renderer drops messages
/// nobody will read any more once such a step was taken, so with none it is told
/// to drop them in each frame.
///
/// It is for a renderer that has all its plugins and has not run yet.
pub(super) fn on_one_thread(app: &mut App) {
    let fixed = RunFixedMainLoop.intern();
    let world = app.world_mut();
    world.resource_mut::<MainScheduleOrder>().labels.retain(|label| *label != fixed);
    world.resource_mut::<MessageRegistry>().should_update = ShouldUpdateMessages::Always;
    in_turn(world);
    in_turn(app.sub_app_mut(RenderApp).world_mut());
}

fn in_turn(world: &mut World) {
    let extracts = ExtractSchedule.intern();
    for (_, schedule) in world.resource_mut::<Schedules>().iter_mut() {
        let _ = schedule.set_executor(SingleThreadedExecutor::new());
        // What is brought over to be drawn is asked for in one schedule and
        // put in place by the next, which has the world to itself. That is told
        // to an executor, so a new one is told again.
        if schedule.label() == extracts {
            let _ = schedule.set_apply_final_deferred(false);
        }
    }
}

#[cfg(test)]
mod tests {
    use std::collections::HashSet;
    use std::sync::{Arc, Mutex};
    use std::thread::{ThreadId, current};

    use bevy::app::{AppLabel, FixedUpdate};
    use bevy::core_pipeline::Core3d;
    use bevy::ecs::schedule::InternedScheduleLabel;
    use bevy::render::Render;

    use super::*;
    use crate::scene::Scene;
    use crate::world::on_a_device;

    type Ran = Arc<Mutex<HashSet<(InternedScheduleLabel, ThreadId)>>>;

    /// Has a system in each schedule tell that it ran and on which thread. One
    /// that needs nothing of the world is the first the renderer would hand to
    /// another thread.
    fn tell(world: &mut World, ran: &Ran) {
        for (_, schedule) in world.resource_mut::<Schedules>().iter_mut() {
            let (label, ran) = (schedule.label(), ran.clone());
            let _ = schedule.add_systems(move || {
                let _ = ran.lock().unwrap().insert((label, current().id()));
            });
        }
    }

    #[test]
    fn a_frame_is_made_on_the_thread_that_asks_for_it_and_takes_no_fixed_steps() {
        let Some(mut world) = on_a_device() else { return };
        let ran = Ran::default();
        let main = world.apps.main.world_mut();
        let _ = main.resource_mut::<Schedules>().entry(FixedUpdate);
        tell(main, &ran);
        let render = world.apps.sub_apps.get_mut(&RenderApp.intern()).unwrap();
        tell(render.world_mut(), &ran);
        for _ in 0..4 {
            let _ = world.render(&Scene::default()).unwrap();
            // Longer than a step of a fixed length.
            std::thread::sleep(std::time::Duration::from_millis(20));
        }
        let ran = ran.lock().unwrap();
        let elsewhere: Vec<_> = ran.iter().filter(|(_, thread)| *thread != current().id()).collect();
        assert!(elsewhere.is_empty(), "these ran on a thread of the renderer's own: {elsewhere:?}");
        let ran: HashSet<_> = ran.iter().map(|(label, _)| *label).collect();
        let drawn = [First.intern(), Update.intern(), PostUpdate.intern(), ExtractSchedule.intern(), Render.intern(), Core3d.intern()];
        for label in drawn {
            assert!(ran.contains(&label), "{label:?} did not run");
        }
        for label in [RunFixedMainLoop.intern(), FixedUpdate.intern()] {
            assert!(!ran.contains(&label), "{label:?} ran");
        }
    }

    #[test]
    fn messages_nobody_will_read_any_more_are_dropped_in_every_frame() {
        #[derive(Message)]
        struct Said;

        let Some(mut world) = on_a_device() else { return };
        let main = world.apps.main.world_mut();
        MessageRegistry::register_message::<Said>(main);
        for _ in 0..8 {
            let _ = world.apps.main.world_mut().write_message(Said);
            let _ = world.render(&Scene::default()).unwrap();
        }
        // One is there for the frame it was written in and the one after.
        assert!(world.apps.main.world().resource::<Messages<Said>>().len() <= 2);
    }
}
