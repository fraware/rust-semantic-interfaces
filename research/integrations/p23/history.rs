#![feature(specialization)]
#![allow(incomplete_features, dead_code)]
use std::fs::File;

struct Left;
struct Right;
struct Hub;
#[cfg(not(changed))] use Left as Selected;
#[cfg(changed)] use Right as Selected;
#[cfg(not(changed))] const N: usize = 2;
#[cfg(changed)] const N: usize = 3;

trait Dispatch<T> {
    const ID: u8;
    type Output;
    fn inherited(&self, _: T) -> u8 { Self::ID }
    fn associated(&self, tag: T) -> Self::Output;
}
impl Dispatch<Left> for Hub {
    const ID: u8 = 1;
    type Output = u8;
    fn associated(&self, _: Left) -> u8 { 1 }
}
impl Dispatch<Right> for Hub {
    const ID: u8 = 2;
    type Output = u16;
    fn associated(&self, _: Right) -> u16 { 2 }
}

trait Width<const K: usize> {
    fn width(&self, _: [u8; K]) -> usize { K }
}
impl Width<2> for Hub {}
impl Width<3> for Hub {}

trait Special { fn special(&self) -> u8; }
impl<T> Special for T { default fn special(&self) -> u8 { 1 } }
impl Special for Right { fn special(&self) -> u8 { 2 } }

#[inline(never)]
fn monomorphic<T: Special>(x: T) -> u8 { x.special() }

trait Legacy { fn unlock(&self) -> u8; }
impl Legacy for File {
    fn unlock(&self) -> u8 { eprintln!("LOCAL"); 0 }
}

fn main() {
    let file = File::open("case.rs").unwrap();
    let _ = file.unlock();
    let x = Hub.inherited(Selected);
    let y = Hub.associated(Selected);
    let z = Hub.width([0; N]);
    let s = Selected.special();
    let m = monomorphic(Selected);
    let a = monomorphic(Left);
    let b = monomorphic(Right);
    println!("{} {} {} {} {} {} {}", x, std::mem::size_of_val(&y), z, s, m, a, b);
}
