#![warn(clippy::len_zero)]

/// A deliberately unidiomatic length check for a real Clippy diagnostic.
pub fn has_elements(input: &[u8]) -> bool {
    input.len() > 0
}
