#![allow(unused_variables)]
use std::{cell::Cell, marker::PhantomPinned};
#[repr(align(32))]
pub struct Aligned;
pub struct Pinned { value: u32, pin: PhantomPinned }

pub fn abi_probe<'a>(shared: &'a u32, cell: &Cell<u32>, raw_const: *const u32,
    unique: &mut u32, pinned: &mut Pinned, raw_mut: *mut u32,
    nullable: Option<&u32>, slice: &[u32], slice_mut: &mut [u32],
    zst: &Aligned, indirect: [u64;32]) -> &'a u32 { shared }
