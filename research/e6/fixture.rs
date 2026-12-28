#![allow(dead_code)]
pub struct Good;
pub trait Flag { const FLAG: usize; }
impl Flag for Good { const FLAG: usize = 7; }
pub fn clean<const N: usize>() {}
pub fn direct<const N: usize>() { const { assert!(N >= 4); } }
pub fn hidden<const N: usize>() { if false { const { assert!(N >= 4); } } }
pub fn type_guard<T>() { const { assert!(std::mem::size_of::<T>() >= 4); } }
pub fn mixed<T, const N: usize>() { const { assert!(std::mem::size_of::<T>() >= N); } }
pub fn associated<T: Flag>() -> usize { T::FLAG }
pub fn wrapper<const N: usize>() { direct::<N>(); }
pub fn nested<T, const N: usize>() { type_guard::<[T; N]>(); }
pub fn nongeneric() { const { assert!(true); } }
pub trait Missing { fn absent(); }
