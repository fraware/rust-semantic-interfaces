#![allow(dead_code)]
#[derive(Clone, Copy)]
pub struct Good;
pub struct Bad;
pub struct Left;
pub trait Relation<Rhs> {}
impl Relation<u32> for Left {}
pub trait Has { type Item; }
impl Has for Left { type Item = u32; }
pub fn copy_bound<T: Copy>() {}
pub fn relation_bound<T: Relation<U>, U>() {}
pub fn assoc_bound<T: Has<Item = U>, U>() {}
