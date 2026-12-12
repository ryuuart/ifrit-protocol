use std::ffi::CStr;
use std::path::PathBuf;
use std::sync::OnceLock;

use objc2::rc::{Allocated, Retained, autoreleasepool};
use objc2::runtime::{AnyClass, AnyObject, ProtocolObject};
use objc2::{class, msg_send};
use objc2_core_foundation::{CFRunLoop, kCFRunLoopDefaultMode};
use objc2_foundation::{NSPoint, NSRect, NSSize, NSString};
use objc2_metal::{MTLCommandBuffer, MTLCommandQueue, MTLDevice, MTLPixelFormat, MTLTexture, MTLTextureType};
use sigil_core::{Error, Result};
use wgpu::hal::api::Metal;

/// The environment variable that names the `Syphon.framework` to load in
/// place of one found in the machine's framework folders.
pub const FRAMEWORK: &str = "SIGIL_SYPHON";

/// Loads the Syphon framework, once.
///
/// It is loaded as a bundle from where it stands: the framework draws
/// with a shader library it finds beside its own code.
fn load() -> Result<()> {
    static LOADED: OnceLock<std::result::Result<(), String>> = OnceLock::new();
    LOADED
        .get_or_init(|| {
            let named = std::env::var_os(FRAMEWORK).map(PathBuf::from);
            let candidates = match &named {
                Some(path) => vec![path.clone()],
                None => std::env::var_os("HOME")
                    .map(|home| PathBuf::from(home).join("Library/Frameworks/Syphon.framework"))
                    .into_iter()
                    .chain([PathBuf::from("/Library/Frameworks/Syphon.framework")])
                    .collect(),
            };
            for path in candidates.iter().filter(|path| path.is_dir()) {
                let loaded = autoreleasepool(|_| {
                    let path = NSString::from_str(&path.to_string_lossy());
                    // SAFETY: `bundleWithPath:` takes a string and returns a
                    // bundle or nil, and `load` takes nothing and returns a
                    // BOOL, as declared by Foundation.
                    unsafe {
                        let bundle: Option<Retained<AnyObject>> = msg_send![class!(NSBundle), bundleWithPath: &*path];
                        bundle.is_some_and(|bundle| msg_send![&*bundle, load])
                    }
                });
                if loaded && AnyClass::get(c"SyphonMetalServer").is_some() {
                    return Ok(());
                }
            }
            Err(match named {
                Some(path) => format!(
                    "the Syphon framework {FRAMEWORK} names, {}, could not be loaded",
                    path.display()
                ),
                None => format!(
                    "Syphon is not on this machine: there is no Syphon.framework in ~/Library/Frameworks \
                     or /Library/Frameworks, and {FRAMEWORK} names none"
                ),
            })
        })
        .clone()
        .map_err(Error::new)
}

/// Whether Syphon is on this machine: whether a server or a client can be
/// made at all.
pub fn available() -> bool {
    load().is_ok()
}

/// A class of the framework's, by name.
fn framework_class(name: &CStr) -> Result<&'static AnyClass> {
    load()?;
    AnyClass::get(name)
        .ok_or_else(|| Error::new(format!("the Syphon framework has no class {}", name.to_string_lossy())))
}

/// The key a publication's description holds its identity under: the one
/// thing that tells a publication from another of the same name.
fn identity_key() -> Option<&'static NSString> {
    // SAFETY: the symbol is a global `NSString *` the framework exports and
    // never changes, so it is read once it is found and lives as long as
    // the framework, which is never unloaded.
    unsafe {
        let symbol = libc::dlsym(libc::RTLD_DEFAULT, c"SyphonServerDescriptionUUIDKey".as_ptr());
        symbol.cast::<*const NSString>().as_ref().and_then(|key| key.as_ref())
    }
}

/// Lets what other programs have said reach this one: the calling
/// thread's run loop is turned once and not waited on.
///
/// Programs find one another's publications by notifications between
/// processes, which arrive on the main thread's run loop. A program with
/// a window turns its run loop as part of running. One without calls this
/// on its main thread from time to time, or a program started after it
/// never finds what it publishes.
pub fn turn() {
    // SAFETY: the mode is a constant Core Foundation exports.
    CFRunLoop::run_in_mode(unsafe { kCFRunLoopDefaultMode }, 0.0, false);
}

/// What a publication is, as the framework describes it to a client.
#[derive(Debug)]
pub struct Description(Retained<AnyObject>);

impl Description {
    /// Which publication this is: what tells it from every other, of the
    /// same name or not. None where the framework gives it none.
    fn identity(&self) -> Option<Retained<NSString>> {
        // SAFETY: the description is a dictionary, whose value under this
        // key is a string.
        identity_key().and_then(|key| unsafe { msg_send![&*self.0, objectForKey: key] })
    }
}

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
        let class = framework_class(c"SyphonMetalServer")?;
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
    /// it by with [`Client::identified`]: text that tells it from every
    /// other publication, of the same name or not.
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

/// Which publication a client reads.
#[derive(Debug)]
enum Sought {
    /// The one the directory lists under this identity.
    Identified(Retained<NSString>),
    /// The one described, without asking the directory.
    Described(Description),
}

/// A reader of one publication.
///
/// The publication need not be there yet: asking for a frame is also what
/// attaches, so a reader that asks every frame finds it when it comes.
#[derive(Debug)]
pub struct Client {
    sought: Sought,
    attached: Option<Retained<AnyObject>>,
}

// SAFETY: a client is not tied to the thread it was made on, the framework
// itself calling into it from another, and every use of one here is through
// a reference only one thread holds at a time.
unsafe impl Send for Client {}

impl Client {
    /// A reader of the publication whose [`Server::identity`] is
    /// `identity`, in this program or another.
    ///
    /// Programs learn of one another's publications by notifications
    /// between processes, which arrive on the main thread's run loop: a
    /// program with a window turns it as part of running, and one without
    /// calls [`turn`].
    pub fn identified(identity: &str) -> Result<Self> {
        load()?;
        if identity_key().is_none() {
            return Err(Error::new("this Syphon framework gives a publication no identity"));
        }
        // What one program says to another is held back from one that is
        // not in front, and a reader of another program's picture is by
        // definition behind the one drawing it, so it is told to listen
        // anyway.
        //
        // SAFETY: `defaultCenter` returns the centre and `setSuspended:`
        // takes a BOOL, as Foundation declares them.
        autoreleasepool(|_| unsafe {
            let centre: Retained<AnyObject> = msg_send![class!(NSDistributedNotificationCenter), defaultCenter];
            let _: () = msg_send![&*centre, setSuspended: false];
        });
        Ok(Self {
            sought: Sought::Identified(NSString::from_str(identity)),
            attached: None,
        })
    }

    /// A reader of the publication `description` describes, attached
    /// without asking the directory.
    pub fn onto(description: Description) -> Result<Self> {
        load()?;
        Ok(Self {
            sought: Sought::Described(description),
            attached: None,
        })
    }

    /// Whether frames can arrive: a publication was found and still
    /// stands.
    pub fn attached(&self) -> bool {
        autoreleasepool(|_| self.standing())
    }

    /// Whether the publication has a frame newer than the one last taken
    /// with [`Client::frame`].
    pub fn has_new_frame(&self) -> bool {
        self.attached.as_ref().is_some_and(|attached| {
            // SAFETY: `hasNewFrame` takes nothing and returns a BOOL.
            unsafe { msg_send![&**attached, hasNewFrame] }
        })
    }

    /// The publication's frame as it stands, as a texture on `device`, or
    /// none while the publication is not there or has published nothing
    /// yet.
    ///
    /// The texture's first row is the picture's bottom, and its colour is
    /// in the order blue, green, red, alpha. It is the frame's for a short
    /// while: the publication may draw on it again, so it is read or
    /// copied at once and asked for again for the next frame.
    pub fn frame(&mut self, device: &wgpu::Device) -> Result<Option<wgpu::Texture>> {
        autoreleasepool(|_| {
            // SAFETY: the Metal device is only borrowed for the call.
            let metal = unsafe { device.as_hal::<Metal>() }.ok_or_else(not_metal)?;
            if !self.standing() {
                self.attach(metal.raw_device())?;
            }
            let Some(attached) = &self.attached else {
                return Ok(None);
            };
            // SAFETY: `newFrameImage` takes nothing and returns a Metal
            // texture the caller owns, or nil.
            let texture: Option<Retained<ProtocolObject<dyn MTLTexture>>> =
                unsafe { msg_send![&**attached, newFrameImage] };
            let Some(texture) = texture else {
                return Ok(None);
            };
            let format = match texture.pixelFormat() {
                MTLPixelFormat::BGRA8Unorm => wgpu::TextureFormat::Bgra8Unorm,
                MTLPixelFormat::BGRA8Unorm_sRGB => wgpu::TextureFormat::Bgra8UnormSrgb,
                other => {
                    return Err(Error::new(format!(
                        "the publication's frame is in a pixel format this reader does not take: {other:?}"
                    )));
                }
            };
            let size = wgpu::Extent3d {
                width: texture.width() as u32,
                height: texture.height() as u32,
                depth_or_array_layers: 1,
            };
            // SAFETY: the texture was made on this device's Metal device,
            // which the client was attached with; it is a plain 2D texture
            // of one level as described; and it holds a frame, so it is
            // initialised.
            let texture = unsafe {
                let texture = wgpu::hal::metal::Device::texture_from_raw(
                    texture,
                    format,
                    MTLTextureType::Type2D,
                    1,
                    1,
                    wgpu::hal::CopyExtent {
                        width: size.width,
                        height: size.height,
                        depth: 1,
                    },
                    None,
                );
                device.create_texture_from_hal::<Metal>(
                    texture,
                    &wgpu::TextureDescriptor {
                        label: Some("syphon frame"),
                        size,
                        mip_level_count: 1,
                        sample_count: 1,
                        dimension: wgpu::TextureDimension::D2,
                        format,
                        usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_SRC,
                        view_formats: &[],
                    },
                    wgpu::TextureUses::RESOURCE,
                )
            };
            Ok(Some(texture))
        })
    }

    /// Whether what is attached can still bring frames.
    ///
    /// A publisher that died says nothing, so a client of it stays open
    /// onto frames that never come. The directory finds out anyway: it
    /// asks every publication to announce itself whenever a program starts
    /// looking and drops what does not answer, so a publication it no
    /// longer lists is one to stop waiting on.
    fn standing(&self) -> bool {
        let Some(attached) = &self.attached else {
            return false;
        };
        // SAFETY: `isValid` takes nothing and returns a BOOL.
        let valid: bool = unsafe { msg_send![&**attached, isValid] };
        valid
            && match &self.sought {
                Sought::Identified(identity) => listed(identity).is_some(),
                Sought::Described(_) => true,
            }
    }

    /// Attaches to the publication sought, if it is there.
    fn attach(&mut self, device: &ProtocolObject<dyn MTLDevice>) -> Result<()> {
        self.detach();
        let class = framework_class(c"SyphonMetalClient")?;
        let description = match &self.sought {
            Sought::Described(Description(description)) => description.clone(),
            Sought::Identified(identity) => match listed(identity) {
                Some(Description(description)) => description,
                None => return Ok(()),
            },
        };
        // SAFETY: `initWithServerDescription:device:options:newFrameHandler:`
        // takes a dictionary, a Metal device, a dictionary or nil and a
        // block or nil, and returns the client or nil, as the framework
        // declares it.
        self.attached = unsafe {
            let allocated: Allocated<AnyObject> = msg_send![class, alloc];
            msg_send![
                allocated,
                initWithServerDescription: &*description,
                device: device,
                options: None::<&AnyObject>,
                newFrameHandler: std::ptr::null::<AnyObject>()
            ]
        };
        Ok(())
    }

    fn detach(&mut self) {
        if let Some(attached) = self.attached.take() {
            // Letting go of the client would stop it; stopping it says
            // when, so the publisher sees its reader leave now.
            //
            // SAFETY: `stop` takes nothing and returns nothing.
            unsafe {
                let _: () = msg_send![&*attached, stop];
            }
        }
    }
}

impl Drop for Client {
    fn drop(&mut self) {
        self.detach();
    }
}

/// The publication the directory lists under `identity`, if it lists one.
fn listed(identity: &NSString) -> Option<Description> {
    let directory = framework_class(c"SyphonServerDirectory").ok()?;
    // SAFETY: `sharedDirectory` returns the directory, `servers` an array
    // of dictionaries, `count` its length and `objectAtIndex:` one of them.
    unsafe {
        let directory: Retained<AnyObject> = msg_send![directory, sharedDirectory];
        let servers: Retained<AnyObject> = msg_send![&*directory, servers];
        let count: usize = msg_send![&*servers, count];
        (0..count)
            .map(|index| {
                let server: Retained<AnyObject> = msg_send![&*servers, objectAtIndex: index];
                Description(server)
            })
            .find(|server| {
                server
                    .identity()
                    .is_some_and(|found| msg_send![&*found, isEqualToString: identity])
            })
    }
}

fn not_metal() -> Error {
    Error::new("Syphon shares Metal textures, and this graphics device is not driven through Metal")
}

#[cfg(test)]
mod tests {
    use std::time::{Duration, Instant};

    use sigil_compositor::Gpu;

    use super::*;

    /// A frame published is the frame a client reads, turned over, with
    /// no pixel leaving the device on the way.
    #[test]
    fn a_published_frame_is_the_frame_a_client_reads() {
        let Ok(gpu) = Gpu::headless() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let server = match Server::new(&gpu.device, "sigil-syphon test") {
            Ok(server) => server,
            Err(problem) => {
                eprintln!("skipped: {}", problem.message());
                return;
            }
        };
        // Two rows of two: red and green above, blue and white below.
        let frame = gpu
            .upload(
                2,
                2,
                &[
                    255, 0, 0, 255, 0, 255, 0, 255, //
                    0, 0, 255, 255, 255, 255, 255, 255,
                ],
            )
            .unwrap();
        // The pixels written reach the texture when the queue is next submitted to.
        gpu.queue.submit([]);
        server.publish(&gpu.queue, &frame).unwrap();

        let mut client = Client::onto(server.description()).unwrap();
        let started = Instant::now();
        let read = loop {
            if let Some(read) = client.frame(&gpu.device).unwrap() {
                break read;
            }
            assert!(started.elapsed() < Duration::from_secs(5), "no frame reached the client");
            std::thread::sleep(Duration::from_millis(10));
        };
        assert!(client.attached() && server.has_clients());
        assert!(!server.identity().unwrap().is_empty());
        assert_eq!((read.width(), read.height()), (2, 2));
        assert_eq!(read.format(), wgpu::TextureFormat::Bgra8Unorm);
        // The bottom row comes first, and each pixel is blue, green, red, alpha.
        assert_eq!(
            gpu.read(&read).unwrap(),
            [
                255, 0, 0, 255, 255, 255, 255, 255, //
                0, 0, 255, 255, 0, 255, 0, 255,
            ]
        );
    }
}
