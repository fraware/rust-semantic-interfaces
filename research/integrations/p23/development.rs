trait Route<T> { const ID: u8; fn read_id(&self, _: T) -> u8 { Self::ID } }
struct A;
struct B;
struct Hub;
impl Route<A> for Hub { const ID: u8 = 1; }
impl Route<B> for Hub { const ID: u8 = 2; }
fn run() -> u8 { Hub.read_id(A) }
fn main() { assert_eq!(run(), 1); }
