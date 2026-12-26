//! Frames as rows of bytes, for a coder that is no part of the system.

use std::io;
use std::sync::mpsc::channel;

use crate::Error;
use crate::coding::Plan;
use crate::deliver::{Alpha, Deliver, FORMAT, lay};
use crate::encoder::wait;

/// Makes the bytes of frames, which is what a pipe takes.
#[derive(Debug)]
pub(crate) struct Intake {
    width: u32,
    height: u32,
    alpha: Alpha,
}

/// The pixels of a frame, in rows of blue, green, red and alpha.
#[derive(Debug)]
pub(crate) enum Drawn {
    Bytes(Vec<u8>),
    /// Rows the device lays into `buffer`, `row` bytes from one to the next,
    /// of which `width` count.
    Copied {
        device: wgpu::Device,
        submitted: wgpu::SubmissionIndex,
        buffer: wgpu::Buffer,
        row: usize,
        width: usize,
    },
}

impl Drawn {
    /// Waits for the device to have drawn the frame and hands over its rows
    /// from the top, some at a time with nothing between them, until one
    /// is not taken.
    pub(crate) fn rows(&self, mut hand_over: impl FnMut(&[u8]) -> io::Result<()>) -> Result<io::Result<()>, Error> {
        let (device, submitted, buffer, row, width) = match self {
            Self::Bytes(rows) => return Ok(hand_over(rows)),
            Self::Copied { device, submitted, buffer, row, width } => (device, submitted, buffer, *row, *width),
        };
        let refused = |reason: String| Error::Device { reason };
        let (answer, mapped) = channel();
        buffer.map_async(wgpu::MapMode::Read, .., move |outcome| drop(answer.send(outcome)));
        wait(device, submitted)?;
        mapped
            .recv()
            .map_err(|_| refused("it dropped the read of a frame".to_owned()))?
            .map_err(|problem| refused(format!("a frame could not be read back: {problem}")))?;
        let rows = buffer
            .get_mapped_range(..)
            .map_err(|problem| refused(format!("a frame could not be read back: {problem}")))?;
        if row == width {
            return Ok(hand_over(&rows));
        }
        Ok(rows.chunks_exact(row).try_for_each(|row| hand_over(&row[..width])))
    }
}

impl Intake {
    pub(crate) fn new(plan: &Plan) -> Self {
        Self {
            width: plan.width,
            height: plan.height,
            alpha: plan.alpha,
        }
    }

    pub(crate) fn pixels(&self, rgba: &[u8]) -> Drawn {
        let mut rows = vec![0; rgba.len()];
        lay(rgba, self.width, self.alpha, &mut rows, self.width as usize * 4);
        Drawn::Bytes(rows)
    }

    pub(crate) fn texture(&self, deliver: &Deliver, queue: &wgpu::Queue, frame: &wgpu::Texture) -> Drawn {
        let device = &deliver.device;
        let size = wgpu::Extent3d {
            width: self.width,
            height: self.height,
            depth_or_array_layers: 1,
        };
        let drawn = device.create_texture(&wgpu::TextureDescriptor {
            label: Some("video written"),
            size,
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: FORMAT,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC,
            view_formats: &[],
        });
        let width = self.width * 4;
        let row = width.next_multiple_of(wgpu::COPY_BYTES_PER_ROW_ALIGNMENT);
        let buffer = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("video written"),
            size: u64::from(row) * u64::from(self.height),
            usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
            mapped_at_creation: false,
        });
        let mut encoder =
            device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("video written") });
        deliver.draw(frame, &drawn, &mut encoder);
        encoder.copy_texture_to_buffer(
            drawn.as_image_copy(),
            wgpu::TexelCopyBufferInfo {
                buffer: &buffer,
                layout: wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(row),
                    rows_per_image: None,
                },
            },
            size,
        );
        Drawn::Copied {
            device: device.clone(),
            submitted: queue.submit([encoder.finish()]),
            buffer,
            row: row as usize,
            width: width as usize,
        }
    }
}
