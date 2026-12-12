use std::ffi::CStr;
use std::path::PathBuf;
use std::sync::OnceLock;

use objc2::rc::{Retained, autoreleasepool};
use objc2::runtime::{AnyClass, AnyObject};
use objc2::{class, msg_send};
use objc2_core_foundation::{CFRunLoop, kCFRunLoopDefaultMode};
use objc2_foundation::NSString;
use sigil_core::{Error, Result};

/// The environment variable that names the `Syphon.framework` to load in
/// place of one found in the machine's framework folders.
pub const FRAMEWORK: &str = "SIGIL_SYPHON";

/// Loads the Syphon framework, once.
///
/// It is loaded as a bundle from where it stands: the framework draws
/// with a shader library it finds beside its own code.
pub(crate) fn load() -> Result<()> {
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
pub(crate) fn class(name: &CStr) -> Result<&'static AnyClass> {
    load()?;
    AnyClass::get(name)
        .ok_or_else(|| Error::new(format!("the Syphon framework has no class {}", name.to_string_lossy())))
}

/// A text constant the framework exports under `symbol`, where it exports
/// one: the keys a publication's description is read by are such
/// constants.
pub(crate) fn constant(symbol: &CStr) -> Option<&'static NSString> {
    // SAFETY: the symbol is a global `NSString *` the framework exports and
    // never changes, so it is read once it is found and lives as long as
    // the framework, which is never unloaded.
    unsafe {
        libc::dlsym(libc::RTLD_DEFAULT, symbol.as_ptr())
            .cast::<*const NSString>()
            .as_ref()
            .and_then(|key| key.as_ref())
    }
}

/// Lets what other programs have said reach this one: the calling
/// thread's run loop is turned once and not waited on.
///
/// Programs find one another's publications by notifications between
/// processes, which arrive on the main thread's run loop. A program with
/// a window turns its run loop as part of running. One without calls this
/// on its main thread from time to time, or a program started after it
/// never finds what it publishes, and it never hears of what another
/// publishes.
pub fn turn() {
    // SAFETY: the mode is a constant Core Foundation exports.
    CFRunLoop::run_in_mode(unsafe { kCFRunLoopDefaultMode }, 0.0, false);
}

/// Has this program hear what others say of their publications while it
/// is not the one in front.
///
/// What one program says to another is held back from one that is not in
/// front, and a reader of another program's picture is by definition
/// behind the one drawing it, so it is told to listen anyway.
pub(crate) fn listen() {
    // SAFETY: `defaultCenter` returns the centre and `setSuspended:` takes
    // a BOOL, as Foundation declares them.
    autoreleasepool(|_| unsafe {
        let centre: Retained<AnyObject> = msg_send![class!(NSDistributedNotificationCenter), defaultCenter];
        let _: () = msg_send![&*centre, setSuspended: false];
    });
}

/// Asks every publication on the machine to say that it stands.
///
/// The framework's directory drops a publication once it has not answered
/// such a request for some seconds, and that is the only way it learns of
/// a publisher that died without a word.
pub(crate) fn ask() {
    // workaround: the framework asks only once, when a program first looks
    // at its directory, and gives no call to ask again, so the request is
    // posted here under the name the framework listens for.
    // SAFETY: `defaultCenter` returns the centre, and
    // `postNotificationName:object:userInfo:deliverImmediately:` takes a
    // string, an object or nil, a dictionary or nil and a BOOL, as
    // Foundation declares them.
    autoreleasepool(|_| unsafe {
        let centre: Retained<AnyObject> = msg_send![class!(NSDistributedNotificationCenter), defaultCenter];
        let request = NSString::from_str("info.v002.Syphon.ServerAnnounceRequest");
        let _: () = msg_send![
            &*centre,
            postNotificationName: &*request,
            object: None::<&AnyObject>,
            userInfo: None::<&AnyObject>,
            deliverImmediately: true
        ];
    });
}

pub(crate) fn not_metal() -> Error {
    Error::new("Syphon shares Metal textures, and this graphics device is not driven through Metal")
}
