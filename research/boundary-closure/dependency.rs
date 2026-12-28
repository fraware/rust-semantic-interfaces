#![allow(dead_code)]
pub struct DepTuple<T>(pub T);
pub trait DepMissing { fn dep_absent(); }
pub fn dep_clean<const N: usize>() {}
pub fn dep_guarded<const N: usize>() { const { assert!(N > 0); } }
