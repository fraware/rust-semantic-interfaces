#![allow(dead_code)]
pub const A: usize = 4;
pub const B: bool = true;
pub struct Holder;
impl Holder { pub const C: usize = 2; }
pub fn lengths(_: [u8; 4], _: [u8; { 3 }]) {}
pub fn bound<const N: usize>() { let _ = [0u8; N]; }
pub fn guarded<const N: usize>() { const { assert!(N >= 4); } }
pub trait Missing { fn absent(); }

pub fn clean<const N: usize>() {}
