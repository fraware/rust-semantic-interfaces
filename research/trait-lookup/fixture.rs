//! Fixture for one independently documented Kani resolution task.
#![allow(dead_code)]
pub trait Alpha {
    type Output;
    const LIMIT: usize;
    fn execute(&self);
    fn generic<T>(&self, x: T) -> T { x }
    fn r#async(&self) {}
    fn café(&self) {}
}
pub trait Beta { fn execute(&self); }
pub trait Empty {}
pub trait Parametric<T> {
    type Value;
    fn transform(&self, x: T) -> T;
}
impl Alpha for () {
    type Output = ();
    const LIMIT: usize = 7;
    fn execute(&self) {}
}
impl Beta for () { fn execute(&self) {} }
impl Empty for () {}
impl Parametric<u8> for () {
    type Value = u8;
    fn transform(&self, x: u8) -> u8 { x }
}

// Explicit dependency on the external trait under test.
pub fn require_iterator<I: core::iter::Iterator>(_value: I) {}
