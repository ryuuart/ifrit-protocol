use cssparser::{Parser, Token};

use crate::{Error, Result};

/// Reads a length of time written as CSS writes one, `300ms` or `1.5s`, and
/// returns it in seconds.
///
/// Seconds as a float is the one unit time travels in. Text is accepted
/// only with its unit: a bare number in text does not say which of the two
/// it means, so it is refused instead of guessed at.
pub fn parse_duration(text: &str) -> Result<f64> {
    let refuse = || {
        Error::new(format!(
            "'{text}' is not a length of time: write a number with its unit, such as 300ms or 1.5s"
        ))
    };
    let mut parser = Parser::new(text);
    let seconds = match parser.next() {
        Ok(Token::Dimension { value, unit, .. }) if unit.eq_ignore_ascii_case("s") => {
            f64::from(*value)
        }
        Ok(Token::Dimension { value, unit, .. }) if unit.eq_ignore_ascii_case("ms") => {
            f64::from(*value) / 1000.0
        }
        _ => return Err(refuse()),
    };
    if !parser.is_exhausted() || !seconds.is_finite() {
        return Err(refuse());
    }
    Ok(seconds)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn time_is_read_as_css_writes_it_and_a_bare_number_is_refused() {
        for (text, seconds) in [("300ms", 0.3), ("1.5s", 1.5), (" 2S ", 2.0), ("0s", 0.0), (".25s", 0.25)] {
            let read = parse_duration(text).unwrap();
            assert!((read - seconds).abs() < 1e-6, "{text} read as {read}");
        }
        for text in ["300", "", "fast", "1.5 s", "2s later", "3min"] {
            let refused = parse_duration(text).unwrap_err();
            assert!(refused.message().contains("is not a length of time"), "{text}");
        }
    }
}
