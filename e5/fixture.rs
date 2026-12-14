#![allow(dead_code)]
pub fn clean<const N: usize>() {}
pub fn direct<const N: usize>() { const { assert!(N >= 4); } }
pub fn hidden<const N: usize>() { if false { const { assert!(N >= 4); } } }
pub fn wrapper<const N: usize>() { direct::<N>(); }
pub fn type_guard<T>() { const { assert!(std::mem::size_of::<T>() >= 4); } }
pub trait Missing { fn absent(); }
