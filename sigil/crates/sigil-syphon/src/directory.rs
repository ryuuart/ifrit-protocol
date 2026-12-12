use std::ffi::CStr;

use objc2::msg_send;
use objc2::rc::{Retained, autoreleasepool};
use objc2::runtime::AnyObject;
use objc2_foundation::NSString;
use sigil_core::Result;

use crate::framework;

/// What a publication is, as the framework describes it to a client.
#[derive(Clone, Debug)]
pub struct Description(pub(crate) Retained<AnyObject>);

impl Description {
    /// The text the description holds under the key the framework exports
    /// as `symbol`. None where the framework has no such key or the
    /// description no such text.
    fn text(&self, symbol: &CStr) -> Option<Retained<NSString>> {
        // SAFETY: the description is a dictionary, whose value under each
        // of the framework's text keys is a string.
        framework::constant(symbol).and_then(|key| unsafe { msg_send![&*self.0, objectForKey: key] })
    }

    /// Which publication this is: what tells it from every other, of the
    /// same name or not.
    pub(crate) fn identity(&self) -> Option<Retained<NSString>> {
        self.text(c"SyphonServerDescriptionUUIDKey")
    }

    /// The publication as a person knows it.
    pub fn publication(&self) -> Publication {
        let text = |symbol| self.text(symbol).map(|text| text.to_string()).unwrap_or_default();
        Publication {
            name: text(c"SyphonServerDescriptionNameKey"),
            application: text(c"SyphonServerDescriptionAppNameKey"),
            identity: text(c"SyphonServerDescriptionUUIDKey"),
        }
    }
}

/// A publication as a person knows it: what it is called, and the
/// program it is drawn in.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Publication {
    /// The name it is offered under. A program that offers one picture
    /// often leaves it empty.
    pub name: String,
    /// The name of the program that offers it.
    pub application: String,
    /// What tells it from every other publication, of the same name or
    /// not.
    pub identity: String,
}

/// Every publication this program has heard of, on this machine.
///
/// A program hears of publications on its main thread's run loop, so one
/// that has only just asked, and one that never turns that loop (see
/// [`turn`](crate::turn)), is told of none.
pub fn publications() -> Result<Vec<Publication>> {
    framework::load()?;
    framework::listen();
    Ok(autoreleasepool(|_| listed().iter().map(Description::publication).collect()))
}

/// What the framework's directory lists now.
pub(crate) fn listed() -> Vec<Description> {
    let Ok(directory) = framework::class(c"SyphonServerDirectory") else {
        return Vec::new();
    };
    // SAFETY: `sharedDirectory` returns the directory, `servers` an array
    // of dictionaries, `count` its length and `objectAtIndex:` one of them.
    unsafe {
        let directory: Retained<AnyObject> = msg_send![directory, sharedDirectory];
        let servers: Retained<AnyObject> = msg_send![&*directory, servers];
        let count: usize = msg_send![&*servers, count];
        (0..count)
            .map(|index| Description(msg_send![&*servers, objectAtIndex: index]))
            .collect()
    }
}

/// The publication the directory lists under `identity`, if it lists one.
pub(crate) fn identified(identity: &NSString) -> Option<Description> {
    listed().into_iter().find(|listed| {
        listed
            .identity()
            // SAFETY: `isEqualToString:` takes a string and returns a BOOL.
            .is_some_and(|found| unsafe { msg_send![&*found, isEqualToString: identity] })
    })
}
