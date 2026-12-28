struct Hub;
struct Red;
struct Blue;
#[cfg(not(changed))] use Red as Tag;
#[cfg(changed)] use Blue as Tag;
trait Route<T> {
    const ID: u8;
    fn explicit(&self, tag: T) -> u8;
    fn inherited(&self, _tag: T) -> u8 { Self::ID }
}
impl Route<Red> for Hub {
    const ID: u8 = 1;
    fn explicit(&self, _: Red) -> u8 { 1 }
}
impl Route<Blue> for Hub {
    const ID: u8 = 2;
    fn explicit(&self, _: Blue) -> u8 { 2 }
}
fn main() { println!("{} {}", Hub.explicit(Tag), Hub.inherited(Tag)); }
