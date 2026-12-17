#![allow(dead_code)]
pub fn clean<T>() {}
pub fn type_guard<T>() { const { assert!(std::mem::size_of::<T>() >= 4); } }
pub fn const_guard<const N: usize>() { const { assert!(N >= 4); } }
pub fn type_forward<const N: usize>() { type_guard::<[u8;N]>(); }
pub fn concrete_forward<T>() { type_guard::<u64>(); }
pub fn mixed<T,const N:usize>() { const { assert!(N >= std::mem::size_of::<T>()); } }
