//! Rendering a part of a frame.

use sigil_core::{Error, Part, Result};

use super::pipeline::Mode;
use super::pool::Target;
use super::retain::{Place, told};
use super::{Compositor, Made, Room, Scope, Size};
use crate::{FORMAT, Frame, Layer, Node, Pass, Surface};

impl Compositor {
    /// Records what `node` has within `part` of the frame into `target`,
    /// which is as large as the part.
    ///
    /// A frame that is one drawing which can draw a part of itself has that
    /// part drawn alone. Any other is composed whole and the part copied out
    /// of it, since a pass may read any pixel of what it is run over.
    #[allow(clippy::too_many_arguments)]
    pub(super) fn compose_part<'a>(
        &mut self,
        node: &Node,
        part: Part,
        room: Room,
        history: &Place,
        target: &wgpu::TextureView,
        frame: &mut Frame<'a>,
        made: &mut Made,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        let within = |from: u32, length: u32, whole: u32| length > 0 && from.checked_add(length).is_some_and(|end| end <= whole);
        let inside = within(part.left, part.width, room.size.0) && within(part.top, part.height, room.size.1);
        if part.whole != room.size || !inside {
            return Err(Error::new(format!("{part:?} is no part of a frame of {} by {} pixels", room.size.0, room.size.1)));
        }
        let size = (part.width, part.height);
        let view = match self.drawn_alone(node, part, room, history, frame, made, encoder)? {
            Some(view) => view,
            None => {
                let whole = self.take_room(room, || "the whole frame, which the part is cut from,".to_owned())?;
                let composed = self.compose(node, room, history.clone(), FORMAT, &whole.view, frame, made, encoder);
                let cut = composed.and_then(|()| self.cut(&whole, part, encoder));
                self.give_back(whole);
                let cut = cut?;
                let view = cut.view.clone();
                made.held.push(cut);
                view
            }
        };
        let scope = Scope {
            size,
            scale: room.scale,
            time: frame.time,
            sources: &Default::default(),
            history,
        };
        self.blit(&Layer::new(Node::Previous), &view, target, Mode::Replace, self.output, &scope, encoder)
    }

    /// The part of the frame's one drawing, or `None` where the frame is
    /// anything else.
    #[allow(clippy::too_many_arguments)]
    fn drawn_alone<'a>(
        &mut self,
        node: &Node,
        part: Part,
        room: Room,
        history: &Place,
        frame: &mut Frame<'a>,
        made: &mut Made,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<Option<wgpu::TextureView>> {
        let Node::Source(name) = node else { return Ok(None) };
        let alone = |surface: &mut Surface<'_>| match surface {
            Surface::Drawn(drawing) => drawing.draws_parts() && drawing.size().is_none() && drawing.extent().is_none(),
            Surface::Texture { .. } | Surface::Composed { .. } => false,
        };
        // It is out of the frame while it is drawn, so that one that is read
        // in the making of itself is refused as it is in a whole frame.
        let Some(mut surface) = frame.surfaces.extract_if(|of, surface| of == name && alone(surface)).next().map(|(_, surface)| surface)
        else {
            return Ok(None);
        };
        let Surface::Drawn(drawing) = &mut surface else { return Ok(None) };
        made.open.push(name.clone());
        let reads = drawing.reads();
        let read = self.surfaces(&reads, room, &drawing.reads_regions(room.scale), frame, made, encoder);
        made.open.pop();
        let drawn = read.and_then(|(read, versions)| {
            let size: Size = (part.width, part.height);
            let version = drawing.version().and_then(|own| told((own, part), room, &reads, &versions));
            let place = (history.0, name.clone(), Some((room.size, room.scale.to_bits(), false)));
            if let Some(region) = self.kept(&place, version, size) {
                return Ok(region.view);
            }
            let target = self.take(size)?;
            let view = target.view.clone();
            let drawn = drawing.draw(&mut Pass {
                target: &view,
                width: size.0,
                height: size.1,
                part: Some(part),
                scale: room.scale,
                time: frame.time,
                surfaces: &read,
                versions: &versions,
                gpu: &self.gpu,
                encoder,
            });
            self.keep(place, version.filter(|_| drawn.is_ok()), target, made);
            drawn.map(|()| view)
        });
        frame.surfaces.insert(name.clone(), surface);
        drawn.map(Some)
    }

    /// The pixels of `whole` within `part`, in a texture of their own.
    fn cut(&mut self, whole: &Target, part: Part, encoder: &mut wgpu::CommandEncoder) -> Result<Target> {
        let cut = self.take((part.width, part.height))?;
        encoder.copy_texture_to_texture(
            wgpu::TexelCopyTextureInfo {
                origin: wgpu::Origin3d { x: part.left, y: part.top, z: 0 },
                ..whole.view.texture().as_image_copy()
            },
            cut.view.texture().as_image_copy(),
            wgpu::Extent3d {
                width: part.width,
                height: part.height,
                depth_or_array_layers: 1,
            },
        );
        Ok(cut)
    }
}
