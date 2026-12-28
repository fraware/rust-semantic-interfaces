pub mod ext {
    pub trait Check {
        fn is_multiple_of<T: Into<u32>>(&self, x: T) -> bool;
    }
    impl Check for u32 {
        fn is_multiple_of<T: Into<u32>>(&self, x: T) -> bool { *self % x.into() != 0 }
    }
}
use ext::Check;
macro_rules! check { ($x:expr) => { assert_eq!($x.is_multiple_of::<u8>(2), false) } }
pub fn evaluate(x: u32) -> bool {
    check!(x);
    let first = x.is_multiple_of::<u8>(2);
    let second = std::convert::identity::<u32>(x).is_multiple_of::<u8>(u8::min(3, 5));
    first || second
}
#[test]
fn contract() { assert!(evaluate(4)); assert!(!evaluate(6)); }
