// Handwritten Rust input strategy for the four chord development proofs.
// Shared assertion instrumentation is outside this comparator.
fn native_bytes<const N: usize>(seed: u16, decimal: bool, chord: bool) -> [u8; N] {
    let mut x = u32::from(seed) + 1;
    let mut bytes = ::core::array::from_fn(|_| {
        x = x.wrapping_mul(1664525).wrapping_add(1013904223);
        let b = (x >> 24) as u8;
        if decimal { b'0' + b % 10 } else { b }
    });
    if chord {
        let n = 1 + usize::from(seed) % N;
        match seed % 7 {
            0 => bytes[..n].fill(b'+'),
            1 => bytes[n-1] = b'+',
            2 if n > 1 => bytes[n-2..n].fill(b'+'),
            3 if n > 1 => bytes[0] = b'+',
            _ => {}
        }
    }
    bytes
}
