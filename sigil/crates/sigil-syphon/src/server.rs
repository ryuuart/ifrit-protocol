use objc2::msg_send;
use objc2::rc::{Allocated, Retained, autoreleasepool};
use objc2::runtime::{AnyObject, ProtocolObject};
use objc2_foundation::{NSPoint, NSRect, NSSize, NSString};
use objc2_metal::{MTLCommandBuffer, MTLCommandQueue, MTLDevice, MTLTexture};
use sigil_core::{Error, Result};
use wgpu::hal::api::Metal;

use crate::directory::Description;
use crate::framework::{self, not_metal};

/// A publication: frames offered under a name to every program on this
/// machine that reads Syphon.
///
/// The framework keeps the last frame published, so a client that
/// attaches later has it at once.
#[derive(Debug)]
pub struct Server {
    raw: Retained<AnyObject>,
}

// SAFETY: the framework states that a server is safe to use across threads.
unsafe impl Send for Server {}

impl Server {
    /// Starts publishing under `name` from the Metal device `device` is
    /// driven on. The name need not be unique; it is what a person picks
    /// the publication by in another program.
    pub fn new(device: &wgpu::Device, name: &str) -> Result<Self> {
        let class = framework::class(c"SyphonMetalServer")?;
        autoreleasepool(|_| {
            // SAFETY: the Metal device is only borrowed for the call, and
            // nothing of wgpu's is destroyed through it.
            let metal = unsafe { device.as_hal::<Metal>() }.ok_or_else(not_metal)?;
            let metal_device: &ProtocolObject<dyn MTLDevice> = metal.raw_device();
            let name = NSString::from_str(name);
            // SAFETY: `initWithName:device:options:` takes a string, a Metal
            // device and a dictionary or nil, and returns the server or nil,
            // as the framework declares it.
            let raw: Option<Retained<AnyObject>> = unsafe {
                let allocated: Allocated<AnyObject> = msg_send![class, alloc];
                msg_send![allocated, initWithName: &*name, device: metal_device, options: None::<&AnyObject>]
            };
            raw.map(|raw| Self { raw })
                .ok_or_else(|| Error::new("Syphon could not start a publication on this device"))
        })
    }

    /// Publishes `frame`, a texture on the device the server was started
    /// on whose first row is the top of the picture. What draws it must
    /// have been submitted to `queue` already. The texture is copied, so it
    /// is the caller's to draw on again as soon as this returns.
    pub fn publish(&self, queue: &wgpu::Queue, frame: &wgpu::Texture) -> Result<()> {
        autoreleasepool(|_| {
            // SAFETY: both are only borrowed for the call, and nothing of
            // wgpu's is destroyed through them.
            let metal_queue = unsafe { queue.as_hal::<Metal>() }.ok_or_else(not_metal)?;
            let metal_texture = unsafe { frame.as_hal::<Metal>() }.ok_or_else(not_metal)?;
            let texture: &ProtocolObject<dyn MTLTexture> = metal_texture.raw_handle();
            // The copy goes on the queue the frame's own commands went on,
            // after them, so it copies the frame they drew.
            let commands = metal_queue
                .as_raw()
                .commandBuffer()
                .ok_or_else(|| Error::new("Metal gave no command buffer to publish a frame on"))?;
            let region = NSRect::new(
                NSPoint::new(0.0, 0.0),
                NSSize::new(f64::from(frame.width()), f64::from(frame.height())),
            );
            // The surface a publication is carried on holds its first row
            // at the picture's bottom, and every program that reads one
            // reads it that way round, so a texture whose first row is the
            // top is turned over on the way across.
            //
            // SAFETY: `publishFrameTexture:onCommandBuffer:imageRegion:flipped:`
            // takes a Metal texture, a Metal command buffer, a rectangle
            // and a BOOL and returns nothing, as the framework declares it.
            unsafe {
                let _: () = msg_send![
                    &*self.raw,
                    publishFrameTexture: texture,
                    onCommandBuffer: &*commands,
                    imageRegion: region,
                    flipped: true
                ];
            }
            commands.commit();
            Ok(())
        })
    }

    /// Whether any program is reading the publication now.
    pub fn has_clients(&self) -> bool {
        // SAFETY: `hasClients` takes nothing and returns a BOOL.
        unsafe { msg_send![&*self.raw, hasClients] }
    }

    /// What a client is given to attach to this publication without
    /// looking it up.
    pub fn description(&self) -> Description {
        // SAFETY: `serverDescription` takes nothing and returns a dictionary.
        Description(unsafe { msg_send![&*self.raw, serverDescription] })
    }

    /// Which publication this is, for a reader in another program to find
    /// it by with [`Client::identified`](crate::Client::identified): text
    /// that tells it from every other publication, of the same name or
    /// not.
    pub fn identity(&self) -> Result<String> {
        autoreleasepool(|_| {
            self.description()
                .identity()
                .map(|identity| identity.to_string())
                .ok_or_else(|| Error::new("this Syphon framework gives a publication no identity"))
        })
    }
}

impl Drop for Server {
    fn drop(&mut self) {
        // Letting go of the server would stop it; stopping it says when,
        // so whoever reads it sees it leave now.
        //
        // SAFETY: `stop` takes nothing and returns nothing.
        unsafe {
            let _: () = msg_send![&*self.raw, stop];
        }
    }
}
