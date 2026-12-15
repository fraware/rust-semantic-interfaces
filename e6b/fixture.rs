#![allow(dead_code)]
pub fn clean<const N: usize>() {}
pub fn direct<const N: usize>() { const { assert!(N >= 4); } }
pub fn hidden<const N: usize>() { if false { const { assert!(N >= 4); } } }
pub fn wrapper<const N: usize>() { direct::<N>(); }
pub fn type_guard<T>() { const { assert!(std::mem::size_of::<T>() >= 4); } }
pub fn nested<T, const N: usize>() { type_guard::<[T; N]>(); }
pub fn closure_guard<const N: usize>() -> impl Fn() {
    move || { const { assert!(N >= 4); } }
}
pub fn closure_clean<const N: usize>() -> impl Fn() { move || {} }
pub fn async_guard<const N: usize>() -> impl std::future::Future<Output=()> {
    async move { const { assert!(N >= 4); } }
}
pub fn async_clean<const N: usize>() -> impl std::future::Future<Output=()> { async move {} }
pub trait Missing { fn absent(); }
pub struct NonBody;
