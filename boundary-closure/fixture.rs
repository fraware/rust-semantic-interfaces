#![allow(dead_code)]
extern crate a3_dep;
pub struct Tuple<T>(pub T);
pub enum Variant<T> { Item(T), Unit }
pub const TRIVIAL: usize = 4;
pub const COMPUTED: usize = 2 + 3;
pub static STATIC: usize = 7;
pub trait Missing { fn absent(); }
pub trait Defaulted { fn defaulted<const N: usize>() { const { assert!(N > 0); } } }
pub fn clean<const N: usize>() {}
pub fn guarded<const N: usize>() { const { assert!(N > 0); } }
pub fn hidden<const N: usize>() { if false { const { assert!(N > 0); } } }
pub fn repeated<const N: usize>() { const { assert!(N > 0); } const { assert!(N > 1); } }
pub fn closure<const N: usize>() { let f = || { const { assert!(N > 0); } }; f(); }
pub async fn future<const N: usize>() { const { assert!(N > 0); } }
pub fn cross<const N: usize>() { a3_dep::dep_guarded::<N>(); }
pub fn lengths(_: [u8; 4], _: [u8; { 3 }]) {}
