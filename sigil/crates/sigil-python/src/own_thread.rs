//! What may be used only on the thread that made it, held by a Python object
//! that any thread may let go of.

use std::any::Any;
use std::ops::{Deref, DerefMut};
use std::sync::mpsc::{Receiver, Sender, channel};

use send_wrapper::SendWrapper;

/// Something that was let go of on another thread than its own.
type Returned = Box<dyn Any + Send>;

thread_local! {
    /// What other threads let go of and this one made. What is still in it
    /// when the thread ends is freed then, on the thread.
    static RETURNED: (Sender<Returned>, Receiver<Returned>) = channel();
}

/// A value that is used only on the thread that made it and freed there too,
/// wherever it is let go of: Python frees an object on whichever thread
/// dropped the last name for it or ran the collector. Let go of on another
/// thread it is handed back, and freed when its own next makes one of these,
/// draws a frame on a device, or ends. Where its own has ended there is nowhere to free it, and it is
/// left as it is.
///
/// Reading it on another thread panics, which Python sees as an exception.
pub(crate) struct OwnThread<T: 'static> {
    value: Option<SendWrapper<T>>,
    home: Sender<Returned>,
}

/// Frees what this thread made and others let go of since it last did.
pub(crate) fn free_returned() {
    // One freed may hand back another, which waits for the next time.
    let returned: Vec<Returned> = RETURNED.with(|(_, returned)| returned.try_iter().collect());
    drop(returned);
}

impl<T: 'static> OwnThread<T> {
    pub(crate) fn new(value: T) -> Self {
        free_returned();
        Self { value: Some(SendWrapper::new(value)), home: RETURNED.with(|(home, _)| home.clone()) }
    }

    const ELSEWHERE: &str = "used on another thread than the one that made it";
}

impl<T: 'static> Deref for OwnThread<T> {
    type Target = T;

    fn deref(&self) -> &T {
        let value = self.value.as_ref().filter(|value| value.valid());
        value.unwrap_or_else(|| panic!("a {} is {}", std::any::type_name::<T>(), Self::ELSEWHERE))
    }
}

impl<T: 'static> DerefMut for OwnThread<T> {
    fn deref_mut(&mut self) -> &mut T {
        let value = self.value.as_mut().filter(|value| value.valid());
        value.unwrap_or_else(|| panic!("a {} is {}", std::any::type_name::<T>(), Self::ELSEWHERE))
    }
}

impl<T: 'static> Drop for OwnThread<T> {
    fn drop(&mut self) {
        let Some(value) = self.value.take().filter(|value| !value.valid()) else { return };
        if let Err(unreturned) = self.home.send(Box::new(value)) {
            std::mem::forget(unreturned);
        }
    }
}
