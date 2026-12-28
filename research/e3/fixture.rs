#![allow(dead_code)]
#[derive(Copy, Clone)]
pub struct Good;
pub struct Bad;
pub struct Wrapper<T>(T);
impl<T: Copy> Wrapper<T> {
    pub fn inherited() {}
}
pub trait Mark<const N: usize> {}
impl Mark<3> for Good {}
pub fn const_bound<T: Mark<N>, const N: usize>() {}
pub fn guard<const N: usize>() {
    const { assert!(N >= 4, "E3 guard requires N >= 4"); }
}
pub fn static_bound<T: 'static>() {}
