//! Rendering on a device of the executor's own: a picture drawn with no
//! window and no host, and its pixels read back.

use std::collections::HashMap;

use kurbo::Rect;
use sigil_core::{Color, Error, Part, Result};

use super::{FORMAT, Rasteriser};
use crate::cpu::pixel_size;
use crate::{Image, Picture};

/// A device of this executor's own, for rendering with no window and no
/// host: to a file, or to be compared.
pub struct Headless {
    device: wgpu::Device,
    queue: wgpu::Queue,
    rasteriser: Rasteriser,
    adapter: String,
}

impl std::fmt::Debug for Headless {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        formatter
            .debug_struct("Headless")
            .field("adapter", &self.adapter)
            .finish_non_exhaustive()
    }
}

/// Each surface as the whole of the texture under its name.
fn whole<'a>(
    surfaces: &'a HashMap<String, wgpu::TextureView>,
) -> impl Fn(&str) -> Option<(&'a wgpu::TextureView, Rect)> + 'a {
    move |name| {
        let view = surfaces.get(name)?;
        let texture = view.texture();
        Some((view, Rect::new(0.0, 0.0, f64::from(texture.width()), f64::from(texture.height()))))
    }
}

impl Headless {
    /// Opens the machine's graphics device. A machine with no graphics
    /// adapter at all, not even a software one, is refused with a sentence
    /// saying so; nothing falls back silently.
    pub fn new() -> Result<Self> {
        let instance = wgpu::Instance::default();
        let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions {
            power_preference: wgpu::PowerPreference::HighPerformance,
            ..wgpu::RequestAdapterOptions::default()
        }))
        .map_err(|problem| Error::new(format!("this machine offers no graphics adapter: {problem}")))?;
        let info = adapter.get_info();
        // A device is given the smallest limits every adapter meets unless
        // more is asked for: a picture may be drawn as large as this
        // adapter can make a texture and read one back.
        let offered = adapter.limits();
        let (device, queue) = pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
            label: Some("sigil headless"),
            required_limits: wgpu::Limits {
                max_texture_dimension_2d: offered.max_texture_dimension_2d,
                max_buffer_size: offered.max_buffer_size,
                ..wgpu::Limits::default()
            },
            ..wgpu::DeviceDescriptor::default()
        }))
        .map_err(|problem| {
            Error::new(format!("the graphics adapter '{}' refused a device: {problem}", info.name))
        })?;
        let rasteriser = Rasteriser::new(&device, &queue, FORMAT);
        Ok(Self {
            device,
            queue,
            rasteriser,
            adapter: format!("{} ({:?})", info.name, info.backend),
        })
    }

    /// The adapter's name and the graphics API it is driven through, for a
    /// plate to record what rendered it.
    pub fn adapter(&self) -> &str {
        &self.adapter
    }

    /// Rasterises `picture` onto a surface `width` by `height` picture
    /// units and reads the pixels back.
    pub fn render(
        &mut self,
        picture: &Picture,
        width: f64,
        height: f64,
        scale: f64,
        background: Option<Color>,
    ) -> Result<Image> {
        self.render_showing(picture, width, height, scale, background, &HashMap::new())
    }

    /// [`render`](Self::render), with the textures the picture's surfaces
    /// name.
    fn render_showing(
        &mut self,
        picture: &Picture,
        width: f64,
        height: f64,
        scale: f64,
        background: Option<Color>,
        surfaces: &HashMap<String, wgpu::TextureView>,
    ) -> Result<Image> {
        let (width, height) = pixel_size(width, height, scale)?;
        self.render_part(picture, scale, Part::all(width.into(), height.into()), background, surfaces)
    }

    /// The pixels of a part of what [`render_showing`](Self::render_showing)
    /// answers, with nothing beside it drawn.
    fn render_part(
        &mut self,
        picture: &Picture,
        scale: f64,
        part: Part,
        background: Option<Color>,
        surfaces: &HashMap<String, wgpu::TextureView>,
    ) -> Result<Image> {
        let size = wgpu::Extent3d {
            width: part.width,
            height: part.height,
            depth_or_array_layers: 1,
        };
        let texture = self.device.create_texture(&wgpu::TextureDescriptor {
            label: Some("sigil headless target"),
            size,
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: FORMAT,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC,
            view_formats: &[],
        });
        let view = texture.create_view(&wgpu::TextureViewDescriptor::default());

        let mut encoder = self
            .device
            .create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("sigil draw") });
        self.rasteriser
            .draw(picture, &view, scale, Some(part), background, &whole(surfaces), &mut encoder)?;

        self.read(&texture, encoder)
    }

    /// Submits `encoder` and reads back the pixels it leaves in `texture`.
    fn read(&self, texture: &wgpu::Texture, mut encoder: wgpu::CommandEncoder) -> Result<Image> {
        let size = texture.size();
        // A copy into a buffer lays each row on a 256-byte boundary.
        let row_bytes = size.width * 4;
        let padded_row_bytes = row_bytes.div_ceil(wgpu::COPY_BYTES_PER_ROW_ALIGNMENT)
            * wgpu::COPY_BYTES_PER_ROW_ALIGNMENT;
        let buffer = self.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("sigil readback"),
            size: u64::from(padded_row_bytes) * u64::from(size.height),
            usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
            mapped_at_creation: false,
        });
        encoder.copy_texture_to_buffer(
            texture.as_image_copy(),
            wgpu::TexelCopyBufferInfo {
                buffer: &buffer,
                layout: wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(padded_row_bytes),
                    rows_per_image: Some(size.height),
                },
            },
            size,
        );
        self.queue.submit([encoder.finish()]);

        let slice = buffer.slice(..);
        let (sender, receiver) = std::sync::mpsc::channel();
        slice.map_async(wgpu::MapMode::Read, move |outcome| {
            let _ = sender.send(outcome);
        });
        self.device
            .poll(wgpu::PollType::wait_indefinitely())
            .map_err(|problem| Error::new(format!("the device stopped answering: {problem}")))?;
        receiver
            .recv()
            .map_err(|_| Error::new("the device dropped the read of its own pixels"))?
            .map_err(|problem| Error::new(format!("the pixels could not be read back: {problem}")))?;

        let mut rgba = Vec::with_capacity((row_bytes * size.height) as usize);
        {
            let mapped = slice
                .get_mapped_range()
                .map_err(|problem| Error::new(format!("the pixels could not be read back: {problem}")))?;
            for row in mapped.chunks_exact(padded_row_bytes as usize) {
                rgba.extend_from_slice(&row[..row_bytes as usize]);
            }
        }
        buffer.unmap();
        vello_common::pixmap::unpremultiply_rgba8(&mut rgba);
        Image::from_rgba8(size.width, size.height, rgba)
    }
}

#[cfg(test)]
mod tests {
    use kurbo::{Affine, Circle, Rect, Shape, Stroke};
    use peniko::{Compose, Extend, Fill, ImageQuality};

    use super::*;
    use crate::{Filter, Instances, Layer, Op, Paint, compare, cpu};

    /// A picture that exercises fills, a stroke, a clip, a faded layer, a
    /// blur and an image, so the two executors are held to agreement on
    /// each.
    fn specimen() -> Picture {
        let ink = Color::parse("#f5d66e").unwrap();
        let mut picture = Picture::new();
        picture.fill(&Rect::new(0.0, 0.0, 160.0, 120.0), Color::parse("#152334").unwrap(), Affine::IDENTITY);
        picture.fill(&Circle::new((48.0, 44.0), 26.0), ink, Affine::IDENTITY);
        picture.stroke(
            &Circle::new((48.0, 44.0), 34.0),
            &Stroke::new(3.0),
            Color::parse("#8bd0bd").unwrap(),
            Affine::IDENTITY,
        );
        picture.push(Layer {
            clip: Some(Rect::new(90.0, 16.0, 150.0, 76.0).to_path(0.1)),
            opacity: 0.6,
            ..Layer::default()
        });
        picture.fill(&Circle::new((120.0, 76.0), 40.0), Color::parse("#ff3366").unwrap(), Affine::IDENTITY);
        picture.pop();
        picture.push(Layer {
            filter: Some(Filter::Blur { sigma: 3.0 }),
            ..Layer::default()
        });
        picture.fill(&Rect::new(20.0, 92.0, 80.0, 104.0), Color::WHITE, Affine::IDENTITY);
        picture.pop();

        let checker: Vec<u8> = (0..8 * 8)
            .flat_map(|index| if (index % 8 + index / 8) % 2 == 0 { [255, 255, 255, 255] } else { [20, 20, 20, 255] })
            .collect();
        let image = Image::from_rgba8(8, 8, checker).unwrap();
        picture.image(&image, Affine::translate((100.0, 84.0)) * Affine::scale(3.0), 1.0);
        // One mark at two places, each with a tint of its own.
        let mut mark = Picture::new();
        mark.image(&image, Affine::IDENTITY, 1.0);
        let places = vec![Affine::translate((8.0, 4.0)), Affine::translate((136.0, 86.0)) * Affine::scale(2.0)];
        let tints = vec![Color::rgba(1.0, 0.4, 0.1, 1.0), Color::rgba(0.3, 0.8, 1.0, 0.5)];
        let instances = Instances::new(&mark, places, None, None, Affine::IDENTITY).unwrap();
        picture.record(Op::Instances(instances.with_tints(tints).unwrap()));
        picture
    }

    /// The device executor agrees with the CPU reference: interiors to
    /// within two code values, and antialiased edges to within what two
    /// rasterisers rounding partial coverage differently produce.
    #[test]
    fn the_device_draws_what_the_cpu_reference_draws() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let picture = specimen();
        let reference = cpu::render(
            &picture,
            160.0,
            120.0,
            &cpu::Options {
                precision: cpu::Precision::Reference,
                ..cpu::Options::default()
            },
        )
        .unwrap();
        let device = headless.render(&picture, 160.0, 120.0, 1.0, None).unwrap();

        let comparison = compare(&reference, &device).unwrap();
        assert!(
            comparison.within(48, 3),
            "on {}: {comparison:?}",
            headless.adapter()
        );
        assert!(comparison.content.pixels > 10_000, "the specimen has interiors to compare");
    }

    /// What the device draws differs from the reference by no more than two
    /// rasterisers rounding differently do, over white.
    fn assert_drawn_as_the_reference(headless: &mut Headless, name: &str, picture: &Picture, size: (f64, f64), scale: f64) {
        assert_drawn_within(headless, name, picture, size, scale, 3);
    }

    /// The same, with an interior out by no more than `inside`.
    fn assert_drawn_within(headless: &mut Headless, name: &str, picture: &Picture, size: (f64, f64), scale: f64, inside: u8) {
        let options = cpu::Options {
            scale,
            background: Some(Color::WHITE),
            precision: cpu::Precision::Reference,
            part: None,
        };
        let reference = cpu::render(picture, size.0, size.1, &options).unwrap();
        let device = headless
            .render(picture, size.0, size.1, scale, options.background)
            .unwrap_or_else(|problem| panic!("{name} at {scale}: {problem:?}"));
        let comparison = compare(&reference, &device).unwrap();
        assert!(comparison.within(48, inside), "{name} at {scale}: {comparison:?}");
    }

    /// Lines through the middle of 200 by 120 that all cross one another, each
    /// blended with what is beneath it.
    fn crossing(count: u32, ink: &str, blend: peniko::BlendMode) -> Op {
        let mut mark = Picture::new();
        mark.stroke(&kurbo::Line::new((-90.0, 0.0), (90.0, 0.0)), &Stroke::new(2.0), Color::parse(ink).unwrap(), Affine::IDENTITY);
        let turned = |index: u32| Affine::translate((100.0, 60.0)) * Affine::rotate(f64::from(index) * 0.37);
        let lines = Instances::new(&mark, (0..count).map(turned).collect(), None, None, Affine::IDENTITY).unwrap();
        Op::Instances(lines.with_blend(blend).unwrap())
    }

    /// A device is lost, and draws nothing from then on, once it is handed too
    /// many passes at once, and every mark that overlaps another takes several.
    #[test]
    fn any_number_of_marks_that_overlap_are_blended_each_with_those_before_it() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let plus = peniko::BlendMode::new(peniko::Mix::Normal, Compose::Plus);
        for (name, ink, blend) in [("plus", "#040208", plus), ("screen", "#60308080", peniko::Mix::Screen.into())] {
            let mut picture = Picture::new();
            picture.fill(&Rect::new(20.0, 0.0, 120.0, 120.0), Color::parse("#152334").unwrap(), Affine::IDENTITY);
            picture.record(crossing(1500, ink, blend));
            picture.fill(&Rect::new(0.0, 0.0, 30.0, 30.0), Color::parse("#ff336680").unwrap(), Affine::IDENTITY);
            // Every mark over a pixel is rounded to eight bits before the next.
            assert_drawn_within(&mut headless, name, &picture, (200.0, 120.0), 1.0, 8);
        }
    }

    /// Layers opened one by one, one that filters and one that cuts away
    /// among them, and marks that blend.
    #[test]
    fn a_picture_drawn_in_many_goes_has_the_pixels_of_one_drawn_in_one() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let plus = peniko::BlendMode::new(peniko::Mix::Normal, Compose::Plus);
        let mut picture = Picture::new();
        for index in 0..150_u32 {
            let place = Affine::translate((f64::from(index % 37) * 4.0, f64::from(index % 23) * 4.0));
            let blend = [peniko::Mix::Multiply.into(), peniko::Mix::Difference.into(), Compose::DestIn.into(), plus][index as usize % 4];
            let filter = (index % 50 == 26).then_some(Filter::Blur { sigma: 2.0 });
            let clip = (index % 4 == 2).then(|| Rect::new(10.0, 10.0, 40.0, 70.0).to_path(0.1));
            picture.push(Layer { blend, filter, clip, opacity: 0.8, ..Layer::default() });
            picture.fill(&Circle::new((20.0, 16.0), 14.0), Color::parse("#8a5cd6").unwrap(), place);
            picture.pop();
            picture.fill(&Rect::new(0.0, 0.0, 6.0, 6.0), Color::parse("#5cd68a80").unwrap(), place);
        }
        picture.record(crossing(60, "#30201080", plus));
        for background in [None, Some(Color::WHITE)] {
            let one = headless.render(&picture, 200.0, 120.0, 1.0, background).unwrap();
            let at_once = std::mem::replace(&mut headless.rasteriser.at_once, 40);
            let many = headless.render(&picture, 200.0, 120.0, 1.0, background).unwrap();
            headless.rasteriser.at_once = at_once;
            let comparison = compare(&one, &many).unwrap();
            assert!(comparison.identical(), "{comparison:?}");
        }
    }

    #[test]
    fn pictures_drawn_with_one_encoder_do_not_come_to_more_than_the_device_takes_together() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let mut picture = Picture::new();
        picture.record(crossing(100, "#102030", peniko::Mix::Screen.into()));
        let alone = headless.render(&picture, 200.0, 120.0, 1.0, None).unwrap();
        let texture = headless.rasteriser.textures.apart(200, 120, FORMAT);
        let mut encoder = headless.device.create_command_encoder(&wgpu::CommandEncoderDescriptor::default());
        let mut plain = Picture::new();
        plain.fill(&Rect::new(0.0, 0.0, 9.0, 9.0), Color::WHITE, Affine::IDENTITY);
        for picture in std::iter::repeat_n(&picture, 12).chain(std::iter::repeat_n(&plain, 3000)) {
            headless.rasteriser.draw(picture, &texture, 1.0, None, None, &|_| None, &mut encoder).unwrap();
        }
        headless.queue.submit([encoder.finish()]);
        assert_eq!(headless.render(&picture, 200.0, 120.0, 1.0, None).unwrap(), alone, "the device goes on drawing");
    }

    /// A layer cannot be handed over in the middle, so what is in one that
    /// takes too many passes is drawn into a texture of its own.
    #[test]
    fn a_layer_draws_as_the_reference_does_however_much_it_holds() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let plus = peniko::BlendMode::new(peniko::Mix::Normal, Compose::Plus);
        let round = kurbo::RoundedRect::new(12.0, 8.0, 180.0, 108.0, 20.0).to_path(0.1);
        let shadow = Filter::DropShadow { dx: 30.0, dy: -10.0, sigma: 2.0, color: Color::BLACK };
        let layers = [
            ("faded", Layer { opacity: 0.5, ..Layer::default() }),
            ("clipped", Layer { clip: Some(round), ..Layer::default() }),
            ("blended", Layer { blend: peniko::Mix::Screen.into(), ..Layer::default() }),
            ("blurred", Layer { filter: Some(Filter::Blur { sigma: 3.0 }), ..Layer::default() }),
            ("with a shadow", Layer { filter: Some(shadow), ..Layer::default() }),
        ];
        for (name, layer) in &layers {
            let mut picture = Picture::new();
            picture.fill(&Rect::new(20.0, 0.0, 120.0, 120.0), Color::parse("#152334").unwrap(), Affine::IDENTITY);
            picture.push(layer.clone());
            picture.record(crossing(900, "#0a060c", plus));
            // One inside it that holds as much, partly off the target.
            picture.push(Layer { opacity: 0.8, ..Layer::default() });
            picture.record(crossing(900, "#040a0c", plus).at(Affine::translate((-60.0, 20.0))));
            picture.pop();
            picture.pop();
            for scale in [1.0, 1.5] {
                assert_drawn_within(&mut headless, name, &picture, (200.0, 120.0), scale, 8);
            }
        }
        // In a target drawn in pieces, since the blur does not fit beside it.
        let mut picture = Picture::new();
        picture.push(layers[3].1.clone());
        picture.record(crossing(900, "#0a060c", plus));
        picture.pop();
        let largest = f64::from(headless.device.limits().max_texture_dimension_2d.min(16_384));
        assert_drawn_within(&mut headless, "in pieces", &picture, (largest, 120.0), 1.0, 8);
    }

    /// A wide blur takes many more passes than a narrow one.
    #[test]
    fn a_layer_holds_any_number_of_wide_blurs_and_the_device_goes_on_drawing() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let blurs = |count: u32| {
            let mut picture = Picture::new();
            picture.push(Layer { opacity: 0.5, ..Layer::default() });
            for index in 0..count {
                picture.push(Layer { filter: Some(Filter::Blur { sigma: 600.0 }), ..Layer::default() });
                picture.fill(&Circle::new((f64::from(index), 60.0), 300.0), Color::WHITE, Affine::IDENTITY);
                picture.pop();
            }
            picture.pop();
            picture
        };
        let alpha = |picture: &Picture, headless: &mut Headless| {
            let drawn = headless.render(picture, 200.0, 120.0, 1.0, None).unwrap_or_else(|problem| panic!("{problem:?}"));
            drawn.rgba8()[3]
        };
        let one = alpha(&blurs(1), &mut headless);
        assert!(one > 0);
        assert!(alpha(&blurs(130), &mut headless) > 120, "a hundred and thirty of them cover what one hardly does");
        assert_eq!(alpha(&blurs(1), &mut headless), one);
    }

    /// Whole layers in the middle of a picture, one that is clipped and one
    /// that is filtered among them, each with layers of its own.
    #[test]
    fn what_a_layer_holds_has_the_same_pixels_in_a_texture_of_its_own() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let plus = peniko::BlendMode::new(peniko::Mix::Normal, Compose::Plus);
        let mut picture = Picture::new();
        picture.fill(&Rect::new(10.0, 5.0, 150.0, 90.0), Color::parse("#5c3a1e").unwrap(), Affine::IDENTITY);
        for (index, filter) in [None, Some(Filter::Blur { sigma: 2.0 }), None].into_iter().enumerate() {
            let place = Affine::translate((f64::from(index as u32) * 45.0, 10.0)) * Affine::rotate(0.2);
            let clip = (index != 1).then(|| Rect::new(5.0, 5.0, 90.0, 70.0).to_path(0.1));
            let blend = if index == 2 { peniko::Mix::Multiply.into() } else { peniko::BlendMode::default() };
            picture.push(Layer { clip, filter, blend, opacity: 0.7, transform: place, ..Layer::default() });
            for inner in 0..30_u32 {
                picture.push(Layer { blend: plus, ..Layer::default() });
                picture.fill(&Circle::new((f64::from(inner) * 3.0, 30.0), 14.0), Color::parse("#1a0c2080").unwrap(), place);
                picture.pop();
            }
            picture.pop();
        }
        // Left open, it is closed at the end.
        picture.push(Layer { opacity: 0.6, ..Layer::default() });
        picture.record(crossing(30, "#30201080", plus));
        for scale in [1.0, 1.75] {
            let one = headless.render(&picture, 200.0, 120.0, scale, None).unwrap();
            let at_once = std::mem::replace(&mut headless.rasteriser.at_once, 60);
            let many = headless.render(&picture, 200.0, 120.0, scale, None).unwrap();
            headless.rasteriser.at_once = at_once;
            let comparison = compare(&one, &many).unwrap();
            assert!(comparison.identical(), "at {scale}: {comparison:?}");
        }
    }

    /// A part of an image, whole pixels of it or not, one sampled by its
    /// nearest pixel, and paints that repeat and reflect.
    #[test]
    fn parts_of_images_and_paints_that_go_on_are_drawn_as_the_reference_draws_them() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let pixels = (0..64_u8).flat_map(|index| [index * 4, 255 - (index % 8) * 30, (index / 8) * 30, 255]).collect();
        let image = Image::from_rgba8(8, 8, pixels).unwrap();
        let mut picture = Picture::new();
        for (index, quality) in [ImageQuality::Medium, ImageQuality::Low].into_iter().enumerate() {
            let left = 60.0 * index as f64;
            for (row, part) in [Rect::new(2.0, 1.0, 6.0, 4.0), Rect::new(1.25, 5.0, 5.25, 9.5)].into_iter().enumerate() {
                let placed = Affine::translate((left, 40.0 * row as f64)) * Affine::scale(10.0);
                picture.image_part(&image, Some(part), quality, placed, 1.0);
            }
            for (row, extend) in [Extend::Repeat, Extend::Reflect].into_iter().enumerate() {
                let paint = Paint::Image { image: image.clone(), extend, quality };
                let place = Affine::translate((left, 90.0 + 40.0 * row as f64)) * Affine::scale(2.0);
                picture.fill(&Rect::new(0.0, 0.0, 25.0, 15.0), paint, place);
                let stops = [(0.0, peniko::Color::BLACK), (1.0, peniko::Color::WHITE)];
                let gradient = [
                    peniko::Gradient::new_linear((0.0, 0.0), (20.0, 5.0)),
                    peniko::Gradient::new_radial((25.0, 15.0), 8.0),
                ][index]
                    .clone()
                    .with_extend(extend)
                    .with_stops(stops);
                picture.fill(&Rect::new(0.0, 0.0, 50.0, 30.0), gradient, Affine::translate((130.0 + left, 90.0 + 40.0 * row as f64)));
            }
        }
        assert_drawn_as_the_reference(&mut headless, "parts and paints", &picture, (250.0, 170.0), 1.0);
    }

    /// A filtered layer is drawn however much more than its target it
    /// takes: past the size the renderer gives a texture unasked, past the
    /// largest the device can make, and where it holds nothing and what it
    /// is composited with is everything around it.
    #[test]
    fn a_filtered_layer_larger_than_its_target_is_drawn() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let ink = Color::parse("#2f6f8f").unwrap();
        let blur = Some(Filter::Blur { sigma: 2.0 });
        let shadow = Some(Filter::DropShadow {
            dx: 6.0,
            dy: 3.0,
            sigma: 1.5,
            color: Color::BLACK,
        });
        // Marks along a band, so that a part left out or laid elsewhere is
        // told from its neighbours.
        let band = |width: f64, height: f64, filter| {
            let mut picture = Picture::new();
            picture.push(Layer { filter, ..Layer::default() });
            picture.fill(&Rect::new(0.0, 0.0, width, height * 0.6), ink, Affine::IDENTITY);
            let mut across = 0.0;
            while across < width {
                picture.fill(&Rect::new(across, 0.0, across + 9.0 + across / 90.0, height), Color::BLACK, Affine::IDENTITY);
                across += 97.0;
            }
            picture.pop();
            picture
        };
        for filter in [blur, shadow] {
            for scale in [1.0, 2.0, 3.0] {
                assert_drawn_as_the_reference(&mut headless, "a band", &band(2100.0, 24.0, filter), (2100.0, 24.0), scale);
            }
            let largest = f64::from(headless.device.limits().max_texture_dimension_2d.min(16_384));
            assert_drawn_as_the_reference(&mut headless, "the widest band", &band(largest, 12.0, filter), (largest, 12.0), 1.0);
        }

        for compose in [Compose::Clear, Compose::Copy, Compose::SrcIn, Compose::DestIn, Compose::SrcOut, Compose::DestAtop] {
            let mut picture = Picture::new();
            picture.fill(&Rect::new(0.0, 0.0, 700.0, 520.0), ink, Affine::IDENTITY);
            picture.push(Layer {
                clip: Some(Rect::new(0.0, 0.0, 700.0, 510.0).to_path(0.1)),
                blend: peniko::BlendMode::new(peniko::Mix::Normal, compose),
                filter: blur,
                ..Layer::default()
            });
            // Nothing of what it holds is on the target.
            picture.fill(&Rect::new(-900.0, 0.0, -800.0, 100.0), ink, Affine::IDENTITY);
            picture.pop();
            assert_drawn_as_the_reference(&mut headless, &format!("nothing under {compose:?}"), &picture, (700.0, 520.0), 1.0);
            assert_eq!(headless.rasteriser.drawn, 3, "the fill, the layer and its end, drawn whole");
        }
    }

    /// A layer that is clipped and blended is drawn where none of what it
    /// holds is inside the clip, whatever it stands in.
    #[test]
    fn a_blended_layer_its_clip_leaves_nothing_of_is_drawn() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let ink = Color::parse("#cf6f2f").unwrap();
        let mut wedge = kurbo::BezPath::new();
        wedge.move_to((0.0, 119.0));
        wedge.line_to((119.0, 119.0));
        wedge.line_to((119.0, 0.0));
        wedge.close_path();
        let corner = Rect::new(1.0, 1.0, 6.0, 6.0);
        let modes = [Compose::SrcOver, Compose::Xor, Compose::DestOut, Compose::Clear, Compose::SrcIn, Compose::DestAtop];
        // The corner stands in the hole the even-odd rule leaves of these.
        let mut squares = Rect::new(-9.0, -9.0, 119.0, 119.0).to_path(0.1);
        squares.extend(Rect::new(-5.0, -5.0, 60.0, 60.0).to_path(0.1));
        let round = Circle::new((60.0, 60.0), 58.0).to_path(0.1);
        for (clip, clip_rule) in [(round, Fill::NonZero), (wedge, Fill::NonZero), (squares, Fill::EvenOdd)] {
            for compose in modes {
                for filter in [None, Some(Filter::Blur { sigma: 1.5 })] {
                    for nested in [false, true] {
                        let mut picture = Picture::new();
                        picture.fill(&Rect::new(0.0, 0.0, 120.0, 120.0), Color::WHITE, Affine::IDENTITY);
                        if nested {
                            picture.push(Layer { opacity: 0.5, ..Layer::default() });
                            picture.fill(&corner, ink, Affine::IDENTITY);
                        }
                        picture.push(Layer {
                            clip: Some(clip.clone()),
                            clip_rule,
                            blend: peniko::BlendMode::new(peniko::Mix::Multiply, compose),
                            filter,
                            ..Layer::default()
                        });
                        picture.fill(&corner, ink, Affine::IDENTITY);
                        picture.pop();
                        if nested {
                            picture.pop();
                        }
                        let name = format!("{compose:?}, filtered {}, nested {nested}", filter.is_some());
                        assert_drawn_as_the_reference(&mut headless, &name, &picture, (120.0, 120.0), 1.0);
                    }
                }
            }
        }
    }

    /// A shadow cast far aside brings onto the target what lies on one side
    /// of it and nothing from the other, and a clipped and blended layer in
    /// it is drawn wherever its clip stands to the two.
    #[test]
    fn a_blended_layer_in_a_shadow_cast_far_aside_is_drawn_wherever_it_stands() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let ink = Color::parse("#cf6f2f").unwrap();
        let mut clip = kurbo::BezPath::new();
        clip.move_to((100.0, 200.0));
        clip.line_to((150.0, 250.0));
        clip.line_to((150.0, 159.0));
        clip.quad_to((-50.0, 200.0), (100.0, 200.0));
        clip.close_path();
        for (x, y) in (-23..=23).flat_map(|x| (-15..=15).map(move |y| (f64::from(x) * 10.0, f64::from(y) * 10.0))) {
            let moved = Affine::translate((x, y));
            let mut picture = Picture::new();
            picture.push(Layer {
                filter: Some(Filter::DropShadow { dx: 250.0, dy: -10.0, sigma: 3.0, color: Color::BLACK }),
                ..Layer::default()
            });
            picture.push(Layer {
                clip: Some(clip.clone()),
                blend: peniko::BlendMode::new(peniko::Mix::Multiply, Compose::SrcOver),
                transform: moved,
                ..Layer::default()
            });
            picture.fill(&Circle::new((100.0, 160.0), 2.0), ink, moved);
            picture.fill(&Circle::new((0.0, -50.0), 2.0), ink, moved);
            picture.pop();
            picture.pop();
            assert_drawn_as_the_reference(&mut headless, &format!("moved by {x}, {y}"), &picture, (200.0, 150.0), 1.0);
        }
    }

    /// A run in a font with no table of its measures is left out on both
    /// executors, and what stands around it is drawn.
    #[test]
    fn a_run_in_a_font_that_does_not_say_its_measures_is_left_out() {
        let ink = Color::parse("#cf6f2f").unwrap();
        let around = |run: bool| {
            let mut picture = Picture::new();
            picture.fill(&Rect::new(10.0, 10.0, 50.0, 40.0), ink, Affine::IDENTITY);
            if run {
                picture.glyphs(crate::test_fonts::run(&crate::test_fonts::without(b"head"), 24.0, Affine::IDENTITY, None));
            }
            picture.fill(&Rect::new(60.0, 50.0, 90.0, 80.0), ink, Affine::IDENTITY);
            picture
        };
        let options = cpu::Options::default();
        let drawn = |picture: &Picture| cpu::render(picture, 120.0, 90.0, &options).unwrap();
        assert_eq!(drawn(&around(true)), drawn(&around(false)));
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let mut drawn = |picture: &Picture| headless.render(picture, 120.0, 90.0, 1.0, None).unwrap();
        assert_eq!(drawn(&around(true)), drawn(&around(false)));
    }

    /// A picture that hands the device little is drawn by a renderer that
    /// never saw one that hands it much, however many pixels its target
    /// has.
    #[test]
    fn a_light_picture_is_never_drawn_by_the_renderer_of_heavy_ones() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let ink = Color::parse("#8bd0bd").unwrap();
        let marks = |count: usize, size: f64| {
            let mut picture = Picture::new();
            for index in 0..count {
                let place = Affine::translate(((index % 80) as f64 * 24.0, (index / 80) as f64 * 24.0));
                picture.fill(&Circle::new((12.0, 12.0), size), ink, place);
            }
            picture
        };
        for (name, picture, light) in [
            ("marks by the thousand", marks(8000, 11.0), false),
            ("a panel as large, of a few shapes", marks(12, 300.0), true),
            ("nothing", Picture::new(), true),
        ] {
            headless.render(&picture, 1920.0, 1080.0, 2.0, None).unwrap();
            assert_eq!(headless.rasteriser.drew_light, light, "{name}");
        }
    }

    /// As on the CPU, no number a picture can hold keeps the rest of it from
    /// being drawn.
    #[test]
    fn a_picture_of_numbers_past_what_a_rasteriser_holds_is_drawn_on_the_device() {
        use crate::test_extremes::{extremes, unseen};
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let mut broken = Vec::new();
        for (name, picture, seen) in extremes() {
            match headless.render(&picture, 100.0, 100.0, 1.0, None) {
                Ok(image) if unseen(&image, &seen).is_empty() => {}
                Ok(image) => broken.push(format!("{name}: {:?}", unseen(&image, &seen))),
                Err(problem) => broken.push(format!("{name}: {problem:?}")),
            }
        }
        assert!(broken.is_empty(), "{}", broken.join("\n"));
    }

    /// A texture of the headless device holding these premultiplied pixels.
    fn texture(headless: &Headless, width: u32, height: u32, rgba: &[u8]) -> wgpu::TextureView {
        let size = wgpu::Extent3d {
            width,
            height,
            depth_or_array_layers: 1,
        };
        let texture = headless.device.create_texture(&wgpu::TextureDescriptor {
            label: Some("a surface made elsewhere"),
            size,
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: FORMAT,
            usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
            view_formats: &[],
        });
        headless.queue.write_texture(
            texture.as_image_copy(),
            rgba,
            wgpu::TexelCopyBufferLayout {
                offset: 0,
                bytes_per_row: Some(width * 4),
                rows_per_image: Some(height),
            },
            size,
        );
        texture.create_view(&wgpu::TextureViewDescriptor::default())
    }

    /// A surface is the texture handed over under its name, laid over the
    /// rectangle the picture gives it whatever the texture's size, and
    /// drawn like anything else: placed, clipped, faded.
    #[test]
    fn a_surface_is_the_texture_handed_over_under_its_name() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        // Two texels: the left one red, the right one blue.
        let halves = texture(&headless, 2, 1, &[255, 0, 0, 255, 0, 0, 255, 255]);
        let surfaces = HashMap::from([("halves".to_owned(), halves)]);

        let mut picture = Picture::new();
        picture.fill(&Rect::new(0.0, 0.0, 80.0, 40.0), Color::WHITE, Affine::IDENTITY);
        picture.push(Layer {
            clip: Some(Rect::new(0.0, 0.0, 80.0, 20.0).to_path(0.1)),
            ..Layer::default()
        });
        picture.surface("halves", 40.0, 20.0, Affine::translate((20.0, 10.0)), 1.0);
        picture.pop();

        let drawn = headless
            .render_showing(&picture, 80.0, 40.0, 1.0, None, &surfaces)
            .unwrap();
        assert_eq!(drawn.pixel(25, 15), [255, 0, 0, 255], "the left texel, stretched");
        assert_eq!(drawn.pixel(55, 15), [0, 0, 255, 255], "the right texel, stretched");
        assert_eq!(drawn.pixel(10, 15), [255, 255, 255, 255], "left of the surface");
        assert_eq!(drawn.pixel(25, 25), [255, 255, 255, 255], "cut off by the layer's clip");

        // As a paint it is laid from the origin of what it paints over the
        // size the paint states, and a shape or an outline is a window
        // onto it.
        let paint = || Paint::Surface {
            name: "halves".to_owned(),
            width: 80.0,
            height: 40.0,
        };
        let mut painted = Picture::new();
        painted.fill(&Rect::new(0.0, 0.0, 80.0, 40.0), Color::WHITE, Affine::IDENTITY);
        painted.fill(&Rect::new(5.0, 5.0, 75.0, 15.0), paint(), Affine::IDENTITY);
        let line = kurbo::Line::new((0.0, 30.0), (80.0, 30.0));
        painted.stroke(&line, &Stroke::new(6.0), paint(), Affine::IDENTITY);
        let drawn = headless
            .render_showing(&painted, 80.0, 40.0, 1.0, None, &surfaces)
            .unwrap();
        assert_eq!(drawn.pixel(10, 10), [255, 0, 0, 255], "the shape's left, in the paint's left half");
        assert_eq!(drawn.pixel(70, 10), [0, 0, 255, 255], "the shape's right, in the paint's right half");
        assert_eq!(drawn.pixel(2, 10), [255, 255, 255, 255], "outside the shape");
        assert_eq!(drawn.pixel(10, 30), [255, 0, 0, 255], "the outline's left");
        assert_eq!(drawn.pixel(70, 30), [0, 0, 255, 255], "the outline's right");

        let refusal = headless.render(&picture, 80.0, 40.0, 1.0, None).unwrap_err();
        assert!(refusal.message().contains("'halves'"), "{refusal:?}");
        let refusal = cpu::render(&picture, 80.0, 40.0, &cpu::Options::default()).unwrap_err();
        assert!(refusal.message().contains("only a device draws it"), "{refusal:?}");
    }

    /// The device draws a glyph the font keeps as a picture, as painted
    /// layers or as neither as the CPU does, at every size and turn, and
    /// one whose picture neither reads as its outline.
    #[test]
    fn the_device_draws_every_kind_of_colour_glyph_as_the_cpu_does() {
        use crate::test_fonts::{fonts, run};
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let slant = Affine::new([1.0, 0.0, -0.3, 1.0, 0.0, 0.0]);
        let kinds = fonts();
        let outlined = &kinds.last().unwrap().1;
        let mut broken = Vec::new();
        for (name, font) in &kinds {
            for (size, transform, glyph_transform) in [
                (18.0, Affine::IDENTITY, None),
                (44.0, Affine::translate((3.3, 8.6)), None),
                (30.0, Affine::rotate_about(0.4, (60.0, 60.0)), None),
                (36.0, Affine::scale(1.2), Some(slant)),
                (30.0, Affine::new([1.0, 0.0, 0.0, -1.0, 0.0, 110.0]), None),
            ] {
                for scale in [1.0, 2.0, 0.75] {
                    let text = |font| {
                        let mut picture = Picture::new();
                        picture.record(crate::Op::Glyphs(run(font, size, transform, glyph_transform)));
                        picture
                    };
                    let options = cpu::Options {
                        precision: cpu::Precision::Reference,
                        scale,
                        background: Some(Color::WHITE),
                        part: None,
                    };
                    let draw = |picture: &Picture| cpu::render(picture, 160.0, 120.0, &options).unwrap();
                    let reference = draw(&text(font));
                    let outlined_too = ["sbix holding a PNG that breaks off", "CBDT holding raw pixels", "SVG"];
                    let pictured = !outlined_too.contains(name);
                    assert_eq!(reference != draw(&text(outlined)), pictured, "{name} is read as it is meant");
                    let device = headless.render(&text(font), 160.0, 120.0, scale, options.background).unwrap();
                    let comparison = compare(&reference, &device).unwrap();
                    if !comparison.within(48, 3) {
                        broken.push(format!("{name}, {size} under {transform:?} at {scale}: {comparison:?}"));
                    }
                }
            }
        }
        assert!(broken.is_empty(), "on {}:\n{}", headless.adapter(), broken.join("\n"));
    }

    /// The picture of a glyph is decoded and uploaded once however often it
    /// is drawn, a second one only for a size drawn from another picture.
    #[test]
    fn a_glyphs_picture_is_uploaded_once() {
        use crate::test_fonts::{fonts, run};
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let (_, font) = fonts().remove(0);
        let uploads = [16.0, 18.0, 18.0, 44.0, 60.0, 18.0].map(|size| {
            let mut picture = Picture::new();
            picture.record(crate::Op::Glyphs(run(&font, size, Affine::IDENTITY, None)));
            headless.render(&picture, 160.0, 120.0, 1.0, None).unwrap();
            headless.rasteriser.images()
        });
        assert_eq!(uploads, [1, 1, 1, 2, 2, 2], "drawn small, then large, then small again");
    }

    /// An image is uploaded once however many draws show it, and its
    /// upload is let go once no copy of the image is left.
    #[test]
    fn an_upload_lives_as_long_as_its_image() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let shown = |images: &[&Image]| {
            let mut picture = Picture::new();
            for image in images {
                picture.image(image, Affine::IDENTITY, 1.0);
            }
            picture
        };
        let kept = Image::from_rgba8(4, 4, vec![255; 64]).unwrap();
        for index in 0..200u32 {
            let fresh = Image::from_rgba8(4, 4, vec![(index % 256) as u8; 64]).unwrap();
            headless.render(&shown(&[&kept, &fresh]), 4.0, 4.0, 1.0, None).unwrap();
        }
        // The last fresh image is let go at the draw after its own.
        assert_eq!(headless.rasteriser.images(), 2, "the image still held and the last one drawn");
        headless.render(&shown(&[&kept]), 4.0, 4.0, 1.0, None).unwrap();
        assert_eq!(headless.rasteriser.images(), 1, "only the image still held");
    }

    /// A strip longer than the device's largest texture is drawn where the
    /// part of it that is shown fits one, and left out where it does not.
    #[test]
    fn an_image_larger_than_a_texture_is_drawn_part_by_part() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let width = headless.rasteriser.device().limits().max_texture_dimension_2d + 1;
        if width > u32::from(u16::MAX) {
            return;
        }
        let pixels = (0..width).flat_map(|x| [(x % 251) as u8, 90, 200, 255]).collect();
        let strip = Image::from_rgba8(width, 1, pixels).unwrap();
        let placed = Affine::scale_non_uniform(4.0, 16.0);
        let mut picture = Picture::new();
        picture.image_part(&strip, Some(Rect::new(300.0, 0.0, 304.0, 1.0)), ImageQuality::Low, placed, 1.0);
        let options = cpu::Options { precision: cpu::Precision::Reference, ..cpu::Options::default() };
        let expected = cpu::render(&picture, 16.0, 16.0, &options).unwrap();
        for _ in 0..2 {
            assert_eq!(headless.render(&picture, 16.0, 16.0, 1.0, None).unwrap(), expected);
            assert_eq!(headless.rasteriser.images(), 1);
        }
        let mut whole = Picture::new();
        whole.image(&strip, placed, 1.0);
        let drawn = headless.render(&whole, 16.0, 16.0, 1.0, None).unwrap();
        assert!(drawn.rgba8().iter().all(|byte| *byte == 0));
    }

    #[test]
    fn the_device_draws_the_same_bytes_every_time() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let picture = specimen();
        let first = headless.render(&picture, 160.0, 120.0, 2.0, Some(Color::BLACK)).unwrap();
        assert_eq!((first.width(), first.height()), (320, 240));
        for _ in 0..3 {
            let again = headless.render(&picture, 160.0, 120.0, 2.0, Some(Color::BLACK)).unwrap();
            assert_eq!(again, first);
        }
    }

    /// The device's ink lies inside the rectangle each operation answers,
    /// as the CPU's does, surfaces included, drawn with nothing left out.
    #[test]
    fn every_operation_inks_only_inside_its_rectangle_on_the_device() {
        use crate::ink::tests::{HEIGHT, SCALES, SURFACE, WIDTH, breaches, specimens};
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        headless.rasteriser.leaves_out = false;
        let glow: Vec<u8> = (0..4 * 4).flat_map(|index| [index * 16, 255 - index * 16, 128, 200]).collect();
        let surfaces = HashMap::from([(SURFACE.to_owned(), texture(&headless, 4, 4, &glow))]);
        let mut broken = Vec::new();
        for (name, picture) in specimens() {
            for scale in SCALES {
                let mut render = |picture: &Picture| {
                    headless
                        .render_showing(picture, WIDTH, HEIGHT, scale, None, &surfaces)
                        .unwrap()
                };
                for breach in breaches(&picture, scale, &mut render) {
                    broken.push(format!("{name} at {scale}: {breach}"));
                }
            }
        }
        assert!(broken.is_empty(), "on {}:\n{}", headless.adapter(), broken.join("\n"));
    }

    /// What lies wholly outside the target is left out, a layer with
    /// everything in it, and the pixels are those of drawing everything.
    #[test]
    fn what_misses_the_target_is_left_out_and_changes_no_pixel() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let sans = crate::Font::new(
            peniko::Blob::from(include_bytes!("../../../../assets/fonts/Sans.ttf").to_vec()),
            0,
        );
        let words = |x: f32, y: f32| crate::GlyphRun {
            font: sans.clone(),
            size: 20.0,
            coords: Vec::new(),
            glyphs: (0..6).map(|index| crate::Glyph { id: 40 + index, x: x + 12.0 * index as f32, y }).collect(),
            paint: Paint::Solid(Color::WHITE),
            paint_transform: None,
            transform: Affine::IDENTITY,
            glyph_transform: None,
            embolden: 0.0,
            stroke: None,
            antialias: true,
        };
        let ink = Color::parse("#f5d66e").unwrap();
        let clip = |rect: Rect| Some(rect.to_path(0.1));
        let mut picture = Picture::new();
        // Drawn: the ground the rest lies on.
        picture.fill(&Rect::new(0.0, 0.0, 160.0, 120.0), Color::parse("#152334").unwrap(), Affine::IDENTITY);
        // Left out: wholly to the left, above, below and to the right.
        picture.fill(&Circle::new((-40.0, 60.0), 20.0), ink, Affine::IDENTITY);
        picture.stroke(&kurbo::Line::new((0.0, -30.0), (160.0, -30.0)), &Stroke::new(4.0), ink, Affine::IDENTITY);
        picture.glyphs(words(10.0, 200.0));
        let checker = Image::from_rgba8(2, 2, vec![255, 255, 255, 255, 0, 0, 0, 255, 0, 0, 0, 255, 255, 255, 255, 255]).unwrap();
        picture.image(&checker, Affine::translate((200.0, 40.0)) * Affine::scale(8.0), 1.0);
        picture.surface("glow", 30.0, 30.0, Affine::translate((170.0, 10.0)), 1.0);
        // Drawn, with the part of it that lies outside left out.
        picture.push(Layer {
            clip: clip(Rect::new(0.0, 0.0, 80.0, 60.0)),
            ..Layer::default()
        });
        picture.fill(&Rect::new(10.0, 10.0, 50.0, 50.0), ink, Affine::IDENTITY);
        picture.fill(&Rect::new(-50.0, -50.0, -10.0, -10.0), ink, Affine::IDENTITY);
        picture.pop();
        // Left out whole: a blurred layer that lies outside even blurred.
        picture.push(Layer {
            filter: Some(Filter::Blur { sigma: 4.0 }),
            ..Layer::default()
        });
        picture.fill(&Rect::new(-80.0, 20.0, -50.0, 90.0), ink, Affine::IDENTITY);
        picture.glyphs(words(-140.0, 60.0));
        picture.pop();
        // Drawn: outside, but its blur reaches in.
        picture.push(Layer {
            filter: Some(Filter::Blur { sigma: 3.0 }),
            ..Layer::default()
        });
        picture.fill(&Rect::new(-10.0, 30.0, -2.0, 90.0), Color::WHITE, Affine::IDENTITY);
        picture.pop();
        // Drawn: a layer that replaces what lies beneath it inside its
        // clip, holding only what lies outside, which is left out.
        picture.push(Layer {
            clip: clip(Rect::new(100.0, 80.0, 160.0, 120.0)),
            blend: peniko::BlendMode::new(peniko::Mix::Normal, peniko::Compose::Copy),
            ..Layer::default()
        });
        picture.fill(&Rect::new(200.0, 80.0, 220.0, 120.0), ink, Affine::IDENTITY);
        picture.pop();
        // Left out whole: what it holds lies inside, its clip outside.
        picture.push(Layer {
            clip: clip(Rect::new(200.0, 0.0, 260.0, 120.0)),
            ..Layer::default()
        });
        picture.fill(&Rect::new(10.0, 70.0, 60.0, 110.0), ink, Affine::IDENTITY);
        picture.pop();
        // Left out: a fill by the even-odd rule, then drawn: a layer whose
        // clip, two squares one inside the other, is filled by the
        // non-zero rule whatever was filled before it.
        picture.fill_with(&Rect::new(200.0, 0.0, 220.0, 20.0), peniko::Fill::EvenOdd, ink, Affine::IDENTITY);
        let mut squares = Rect::new(100.0, 10.0, 140.0, 50.0).to_path(0.1);
        squares.extend(Rect::new(110.0, 20.0, 130.0, 40.0).to_path(0.1));
        picture.push(Layer {
            clip: Some(squares),
            ..Layer::default()
        });
        picture.fill(&Rect::new(100.0, 10.0, 140.0, 50.0), ink, Affine::IDENTITY);
        picture.pop();
        // Drawn: across the target's edge.
        picture.fill(&Rect::new(150.0, 100.0, 170.0, 130.0), ink, Affine::IDENTITY);
        assert_eq!(picture.len(), 28);

        let glow = texture(&headless, 1, 1, &[255, 0, 255, 255]);
        let surfaces = HashMap::from([("glow".to_owned(), glow)]);
        for scale in [1.0, 2.0, 0.75] {
            headless.rasteriser.leaves_out = false;
            let everything = headless
                .render_showing(&picture, 160.0, 120.0, scale, None, &surfaces)
                .unwrap();
            assert_eq!(headless.rasteriser.drawn, 28, "at {scale}, with nothing left out");
            headless.rasteriser.leaves_out = true;
            let left_out = headless
                .render_showing(&picture, 160.0, 120.0, scale, None, &surfaces)
                .unwrap();
            assert_eq!(headless.rasteriser.drawn, 13, "at {scale}, what misses the target is left out");
            assert!(left_out == everything, "at {scale} the pixels differ: {:?}", compare(&everything, &left_out));
        }
    }

    /// A picture drawn by the rectangles the recordings it holds worked out has
    /// the pixels of one drawn with nothing left out, whatever they hold
    /// and however they are placed, and it leaves some of them out.
    #[test]
    fn a_recording_drawn_by_the_rectangles_it_worked_out_changes_no_pixel() {
        use crate::ink::tests::{HEIGHT, SURFACE, WIDTH, specimens};
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let glow: Vec<u8> = (0..4 * 4).flat_map(|index| [index * 16, 255 - index * 16, 128, 200]).collect();
        let surfaces = HashMap::from([(SURFACE.to_owned(), texture(&headless, 4, 4, &glow))]);
        for (name, recording) in specimens() {
            let mut picture = Picture::new();
            for step in [-1.0, 0.0, 1.0, 2.0] {
                picture.append(&recording, Affine::translate((step * 110.0, step * 35.0)));
                picture.push(Layer {
                    clip: Some(Rect::new(20.0, 10.0, 120.0, 100.0).to_path(0.1)),
                    filter: Some(Filter::Blur { sigma: 1.5 }),
                    ..Layer::default()
                });
                picture.append(&recording, Affine::translate((step * 90.0, -step * 60.0)) * Affine::rotate(0.3 * step));
                picture.pop();
            }
            let mut placed = Picture::new();
            placed.append(&picture, Affine::translate((12.0, -9.0)) * Affine::scale(0.8));
            for picture in [picture, placed] {
                let mut draw = |leaves_out: bool| {
                    headless.rasteriser.leaves_out = leaves_out;
                    let image = headless
                        .render_showing(&picture, WIDTH, HEIGHT, 1.0, None, &surfaces)
                        .unwrap();
                    (image, headless.rasteriser.drawn)
                };
                let ((everything, all), (left_out, some)) = (draw(false), draw(true));
                assert!(some < all, "{name}: {some} of {all} operations were drawn");
                assert!(left_out == everything, "{name}: {:?}", compare(&everything, &left_out));
            }
        }
    }

    /// A picture that holds others is drawn by the rectangles they worked
    /// out as one they are copied into is drawn with nothing left out, and
    /// hands the device as much.
    #[test]
    fn a_picture_that_holds_another_is_drawn_as_one_it_is_copied_into() {
        use crate::gpu::uploads;
        use crate::test_sharing::{HEIGHT, SURFACES, WIDTH, pairs};
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let pixels = |by: u8| (0..4 * 4).flat_map(|index| [index * by, 255 - index * by, 128, 200]).collect::<Vec<u8>>();
        let surfaces: HashMap<String, wgpu::TextureView> = SURFACES
            .into_iter()
            .zip([16, 9, 5])
            .map(|(name, by)| (name.to_owned(), texture(&headless, 4, 4, &pixels(by))))
            .collect();
        let (mut passed_over, mut inked) = (0, 0);
        for (picture, flat) in pairs(true) {
            let mut draw = |picture: &Picture, leaves_out: bool, scale: f64| {
                headless.rasteriser.leaves_out = leaves_out;
                let image = headless.render_showing(picture, WIDTH, HEIGHT, scale, None, &surfaces).unwrap();
                (image, headless.rasteriser.drawn)
            };
            for scale in [1.0, 1.5] {
                let (everything, all) = draw(&flat, false, scale);
                for leaves_out in [false, true] {
                    let (drawn, some) = draw(&picture, leaves_out, scale);
                    assert!(drawn == everything, "{:?}\n{}", compare(&everything, &drawn), picture.transcript());
                    assert!(if leaves_out { some <= all } else { some == all }, "{some} of {all}");
                    passed_over += all - some;
                }
                inked += usize::from(everything.rgba8().iter().any(|channel| *channel != 0));
            }
            for most in [10.0, 1e3, 1e4, 1e5] {
                let light = |picture| uploads::at_most(picture, Affine::scale(1.5), (WIDTH, HEIGHT), most);
                assert_eq!(light(&picture), light(&flat));
            }
        }
        assert!(passed_over > 200 && inked > 150, "{passed_over} passed over, {inked} drew something");
    }

    /// A part of a target is drawn alone with the pixels it has in the whole,
    /// wherever it begins.
    #[test]
    fn a_part_has_the_pixels_of_the_whole() {
        use crate::test_sharing::{HEIGHT, SURFACES, WIDTH, assert_parts_are_of_the_whole};
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let pixels: Vec<u8> = (0..4 * 4).flat_map(|index| [index * 16, 255 - index * 16, 128, 200]).collect();
        let surfaces: HashMap<String, wgpu::TextureView> =
            SURFACES.into_iter().map(|name| (name.to_owned(), texture(&headless, 4, 4, &pixels))).collect();
        assert_parts_are_of_the_whole(true, |picture, part| match part {
            Some(part) => headless.render_part(picture, 3.0, part, None, &surfaces).unwrap(),
            None => headless.render_showing(picture, WIDTH, HEIGHT, 3.0, None, &surfaces).unwrap(),
        });
    }

    /// A surface that lies beside others in one texture is drawn as from a
    /// texture of its own: with the same pixels on whole pixels, and to
    /// within the rounding of its sampling between them, turned and as a
    /// paint. Nothing beside it shows.
    #[test]
    fn a_surface_beside_others_is_drawn_as_one_in_a_texture_of_its_own() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let alone: Vec<u8> = (0..12 * 9_u32)
            .flat_map(|index| [(index * 2) as u8, (index * 37 % 200) as u8, 90, 220])
            .collect();
        // The page is full of a colour the surface has nowhere.
        let mut beside = [0, 255, 0, 255].repeat(64 * 32);
        let (left, top) = (21, 6);
        for (row, pixels) in alone.as_chunks::<{ 12 * 4 }>().0.iter().enumerate() {
            let from = ((top + row) * 64 + left) * 4;
            beside[from..from + pixels.len()].copy_from_slice(pixels);
        }
        let own = texture(&headless, 12, 9, &alone);
        let page = texture(&headless, 64, 32, &beside);
        let corner = kurbo::Point::new(left as f64, top as f64);
        let mut draw = |picture: &Picture, view: &wgpu::TextureView, pixels: Rect| {
            let target = headless.device.create_texture(&wgpu::TextureDescriptor {
                label: Some("a target to be read"),
                size: wgpu::Extent3d {
                    width: 80,
                    height: 60,
                    depth_or_array_layers: 1,
                },
                mip_level_count: 1,
                sample_count: 1,
                dimension: wgpu::TextureDimension::D2,
                format: FORMAT,
                usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC,
                view_formats: &[],
            });
            let target_view = target.create_view(&wgpu::TextureViewDescriptor::default());
            let mut encoder = headless.device.create_command_encoder(&wgpu::CommandEncoderDescriptor::default());
            let surface = |_: &str| Some((view, pixels));
            headless
                .rasteriser
                .draw(picture, &target_view, 1.0, None, None, &surface, &mut encoder)
                .map(|()| headless.read(&target, encoder).unwrap())
        };
        let whole = Rect::new(0.0, 0.0, 12.0, 9.0);
        let paint = Paint::Surface {
            name: "part".to_owned(),
            width: 30.0,
            height: 20.0,
        };
        let shown = |transform: Affine| {
            let mut picture = Picture::new();
            picture.surface("part", 12.0, 9.0, transform, 1.0);
            picture
        };
        let mut painted = Picture::new();
        painted.fill(&Circle::new((40.0, 30.0), 25.0), paint, Affine::IDENTITY);
        let cases = [
            ("on whole pixels", shown(Affine::translate((7.0, 5.0))), 0),
            ("between pixels", shown(Affine::translate((7.5, 5.25))), 4),
            ("turned and larger", shown(Affine::translate((30.0, 5.0)) * Affine::rotate(0.5) * Affine::scale(3.3)), 4),
            ("as a paint", painted, 4),
        ];
        for (case, picture, most) in cases {
            let alone = draw(&picture, &own, whole).unwrap();
            let beside = draw(&picture, &page, Rect::from_origin_size(corner, (12.0, 9.0))).unwrap();
            let comparison = compare(&alone, &beside).unwrap();
            assert!(comparison.within(most, most), "{case}: {comparison:?}");
        }
        let outside = Rect::from_origin_size(corner, (60.0, 9.0));
        let refused = draw(&shown(Affine::IDENTITY), &page, outside).err().unwrap();
        assert!(refused.message().contains("'part'"), "{refused:?}");
    }
}
