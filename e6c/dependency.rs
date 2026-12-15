#![allow(dead_code)]
pub fn clean<const N: usize>() {}
pub fn direct<const N: usize>() { const { assert!(N >= 4); } }
pub fn hidden<const N: usize>() { if false { const { assert!(N >= 4); } } }
pub fn wrapper<const N: usize>() { direct::<N>(); }
pub fn closure_guard<const N: usize>() -> impl Fn() { move || { const { assert!(N >= 4); } } }
pub fn async_guard<const N: usize>() -> impl std::future::Future<Output=()> { async move { const { assert!(N >= 4); } } }
pub fn ordinary() -> u32 { 42 }
pub trait Missing { fn absent(); }
pub struct NonBody;
