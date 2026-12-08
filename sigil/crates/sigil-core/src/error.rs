use std::fmt;

/// The one error a Sigil library returns: a sentence a person can act on.
///
/// A door that can refuse returns this and never a silent default. Colour
/// text that does not parse is an error, never black; a time with no unit is
/// an error, never seconds by assumption.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Error {
    message: String,
}

pub type Result<T> = std::result::Result<T, Error>;

impl Error {
    pub fn new(message: impl Into<String>) -> Self {
        Self {
            message: message.into(),
        }
    }

    pub fn message(&self) -> &str {
        &self.message
    }
}

impl fmt::Display for Error {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(&self.message)
    }
}

impl std::error::Error for Error {}
