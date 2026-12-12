use std::cell::Cell;
use std::time::{Duration, Instant};

use objc2::msg_send;
use objc2::rc::{Allocated, Retained, autoreleasepool};
use objc2::runtime::{AnyObject, ProtocolObject};
use objc2_foundation::NSString;
use objc2_metal::{MTLDevice, MTLPixelFormat, MTLTexture, MTLTextureType};
use sigil_core::{Error, Result};
use wgpu::hal::api::Metal;

use crate::directory::{self, Description, Publication};
use crate::framework::{self, not_metal};

/// Which publication a client reads.
#[derive(Debug)]
enum Sought {
    /// The one the directory lists under this identity.
    Identified(Retained<NSString>),
    /// The first the directory lists under this name, from this program;
    /// either left empty is any.
    Named { name: String, application: String },
    /// The one described, without asking the directory.
    Described(Description),
}

/// How long a publication is waited on for its first frame before another
/// that is also what was asked for is tried. A client learns where a
/// publication's frames are a moment after it opens onto it, so one that
/// has frames has none to give at first.
const PATIENCE: Duration = Duration::from_millis(500);

/// How long a publication gives no new frame before it is asked whether
/// it still stands, and how long before it is asked again. A publication
/// that holds one picture still is quiet for as long as it stands, so the
/// asking goes on while the quiet does.
const QUIET: Duration = Duration::from_secs(3);

/// A publication a client is open onto.
#[derive(Debug)]
struct Attached {
    raw: Retained<AnyObject>,
    description: Description,
}

/// A client of one publication, which gives its frames as the publication
/// holds them.
///
/// The publication need not be there yet: asking for a frame is also what
/// attaches, so a reader that asks every frame finds it when it comes,
/// and finds it again when it has left and come back.
#[derive(Debug)]
pub struct Client {
    sought: Sought,
    attached: Option<Attached>,
    /// The publication being waited on for a frame, by its identity, and
    /// since when.
    waited: Option<(String, Instant)>,
    /// The identities of publications that were what is sought and had no
    /// frame, while another that is what is sought stood beside them.
    passed: Vec<String>,
    /// When the publication last had a new frame, or was opened onto.
    news: Cell<Instant>,
    /// When the publication was last asked whether it stands.
    asked: Cell<Instant>,
}

// SAFETY: a client is not tied to the thread it was made on, the framework
// itself calling into it from another, and every use of one here is through
// a reference only one thread holds at a time.
unsafe impl Send for Client {}

impl Client {
    /// A reader of the publication whose
    /// [`Server::identity`](crate::Server::identity) is `identity`, in
    /// this program or another.
    ///
    /// Programs learn of one another's publications by notifications
    /// between processes, which arrive on the main thread's run loop: a
    /// program with a window turns it as part of running, and one without
    /// calls [`turn`](crate::turn).
    pub fn identified(identity: &str) -> Result<Self> {
        framework::load()?;
        if framework::constant(c"SyphonServerDescriptionUUIDKey").is_none() {
            return Err(Error::new("this Syphon framework gives a publication no identity"));
        }
        framework::listen();
        Ok(Self {
            sought: Sought::Identified(NSString::from_str(identity)),
            attached: None,
            waited: None,
            passed: Vec::new(),
            news: Cell::new(Instant::now()),
            asked: Cell::new(Instant::now()),
        })
    }

    /// A reader of the publication a person picks: one offered under
    /// `name` by the program called `application`. Either left empty is
    /// any, so both empty is whatever is published. Where several are
    /// what was asked for, it is the first of them that has a frame: a
    /// publisher that was killed leaves its publication listed, and a
    /// program started again offers another under the same name.
    ///
    /// It hears of publications as [`Client::identified`] does, on the
    /// main thread's run loop.
    pub fn named(name: &str, application: &str) -> Result<Self> {
        framework::load()?;
        framework::listen();
        Ok(Self {
            sought: Sought::Named {
                name: name.to_owned(),
                application: application.to_owned(),
            },
            attached: None,
            waited: None,
            passed: Vec::new(),
            news: Cell::new(Instant::now()),
            asked: Cell::new(Instant::now()),
        })
    }

    /// A reader of the publication `description` describes, attached
    /// without asking the directory.
    pub fn onto(description: Description) -> Result<Self> {
        framework::load()?;
        Ok(Self {
            sought: Sought::Described(description),
            attached: None,
            waited: None,
            passed: Vec::new(),
            news: Cell::new(Instant::now()),
            asked: Cell::new(Instant::now()),
        })
    }

    /// Whether frames can arrive: a publication was found and still
    /// stands.
    ///
    /// A publication that has gone quiet is also asked here whether it
    /// stands, so a reader that asks this every frame stops being attached
    /// some seconds after a publisher dies without a word.
    pub fn attached(&self) -> bool {
        autoreleasepool(|_| {
            let standing = self.standing();
            if standing {
                self.ask();
            }
            standing
        })
    }

    /// The publication frames arrive from, while one stands.
    pub fn publication(&self) -> Option<Publication> {
        autoreleasepool(|_| {
            self.attached
                .as_ref()
                .filter(|_| self.standing())
                .map(|attached| attached.description.publication())
        })
    }

    /// Whether the publication has a frame newer than the one last taken
    /// with [`Client::frame`].
    pub fn has_new_frame(&self) -> bool {
        let new = self.attached.as_ref().is_some_and(|attached| {
            // SAFETY: `hasNewFrame` takes nothing and returns a BOOL.
            unsafe { msg_send![&*attached.raw, hasNewFrame] }
        });
        if new {
            self.news.set(Instant::now());
        }
        new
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
                self.pass();
                return Ok(None);
            };
            // SAFETY: `newFrameImage` takes nothing and returns a Metal
            // texture the caller owns, or nil.
            let texture: Option<Retained<ProtocolObject<dyn MTLTexture>>> =
                unsafe { msg_send![&*attached.raw, newFrameImage] };
            let Some(texture) = texture else {
                self.ask();
                self.pass();
                return Ok(None);
            };
            self.passed.clear();
            self.waited = None;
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
    /// onto frames that never come. The directory finds out once every
    /// publication has been asked to say that it stands: it drops what
    /// does not answer, so a publication it no longer lists is one to stop
    /// waiting on.
    fn standing(&self) -> bool {
        let Some(attached) = &self.attached else {
            return false;
        };
        // SAFETY: `isValid` takes nothing and returns a BOOL.
        let valid: bool = unsafe { msg_send![&*attached.raw, isValid] };
        valid
            && match &self.sought {
                Sought::Described(_) => true,
                Sought::Identified(_) | Sought::Named { .. } => attached
                    .description
                    .identity()
                    .is_some_and(|identity| directory::identified(&identity).is_some()),
            }
    }

    /// Asks every publication whether it stands, when the one this client
    /// found in the directory has been quiet for a while and has not been
    /// asked for as long.
    fn ask(&self) {
        let looked_up = !matches!(self.sought, Sought::Described(_));
        if looked_up && self.news.get().elapsed() >= QUIET && self.asked.get().elapsed() >= QUIET {
            self.asked.set(Instant::now());
            framework::ask();
        }
    }

    /// Every publication the directory lists that is what a person asked
    /// for by name, in the directory's order.
    fn asked_for(&self) -> Vec<Description> {
        let Sought::Named { name, application } = &self.sought else {
            return Vec::new();
        };
        let mut listed = directory::listed();
        listed.retain(|listed| {
            let offered = listed.publication();
            (name.is_empty() || offered.name == *name)
                && (application.is_empty() || offered.application == *application)
        });
        listed
    }

    /// The publication sought, if it is there. Of several a person asked
    /// for by name it is the first not yet passed over, and the first of
    /// all once every one has been.
    fn found(&mut self) -> Option<Description> {
        match &self.sought {
            Sought::Described(description) => Some(description.clone()),
            Sought::Identified(identity) => directory::identified(identity),
            Sought::Named { .. } => {
                let named = self.asked_for();
                let untried = |listed: &Description| !self.passed.contains(&listed.publication().identity);
                if !named.iter().any(untried) {
                    self.passed.clear();
                }
                named
                    .into_iter()
                    .find(|listed| !self.passed.contains(&listed.publication().identity))
            }
        }
    }

    /// Leaves a publication that has had no frame for as long as one is
    /// waited on, when another stands that is what was asked for by name,
    /// so that the next ask opens onto that one. The only one there is is
    /// waited on for as long as it stands.
    fn pass(&mut self) {
        let patient = self.waited.as_ref().is_none_or(|(_, since)| since.elapsed() < PATIENCE);
        if patient || self.asked_for().len() < 2 {
            return;
        }
        if let Some((identity, _)) = self.waited.take() {
            self.passed.push(identity);
        }
        self.detach();
    }

    /// Attaches to the publication sought, if it is there.
    fn attach(&mut self, device: &ProtocolObject<dyn MTLDevice>) -> Result<()> {
        self.detach();
        let class = framework::class(c"SyphonMetalClient")?;
        let Some(description) = self.found() else {
            return Ok(());
        };
        // A publication opened onto again is still the one being waited on.
        let identity = description.publication().identity;
        if !self.waited.as_ref().is_some_and(|(waited, _)| *waited == identity) {
            self.waited = Some((identity, Instant::now()));
        }
        // SAFETY: `initWithServerDescription:device:options:newFrameHandler:`
        // takes a dictionary, a Metal device, a dictionary or nil and a
        // block or nil, and returns the client or nil, as the framework
        // declares it.
        let raw: Option<Retained<AnyObject>> = unsafe {
            let allocated: Allocated<AnyObject> = msg_send![class, alloc];
            msg_send![
                allocated,
                initWithServerDescription: &*description.0,
                device: device,
                options: None::<&AnyObject>,
                newFrameHandler: std::ptr::null::<AnyObject>()
            ]
        };
        self.attached = raw.map(|raw| Attached { raw, description });
        self.news.set(Instant::now());
        Ok(())
    }

    fn detach(&mut self) {
        if let Some(attached) = self.attached.take() {
            // Letting go of the client would stop it; stopping it says
            // when, so the publisher sees its reader leave now.
            //
            // SAFETY: `stop` takes nothing and returns nothing.
            unsafe {
                let _: () = msg_send![&*attached.raw, stop];
            }
        }
    }
}

impl Drop for Client {
    fn drop(&mut self) {
        self.detach();
    }
}

#[cfg(test)]
mod tests {
    use std::time::{Duration, Instant};

    use sigil_compositor::Gpu;

    use super::*;
    use crate::Server;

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
