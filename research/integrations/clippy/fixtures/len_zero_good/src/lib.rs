#![warn(clippy::len_zero)]

/// Negative control: equivalent intent expressed using the approved idiom.
pub fn has_elements(input: &[u8]) -> bool {
    !input.is_empty()
}
