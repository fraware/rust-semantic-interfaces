#![allow(dead_code, unused_imports)]
trait DivisorPolicy {
    fn is_multiple_of(self, d: u8) -> bool;
}
impl DivisorPolicy for u8 {
    fn is_multiple_of(self, d: u8) -> bool { rule(self, d) }
}

#[cfg_attr(kani, kani::requires(d == 0))]
#[cfg_attr(kani, kani::ensures(|result| !*result))]
fn policy(n: u8, d: u8) -> bool { d != 0 && n % d == 0 }
fn rule(n: u8, d: u8) -> bool { policy(n, d) }
fn model(_: u8, _: u8) -> bool { false }
fn tripwire(_: u8, _: u8) -> bool { panic!("entered divisor model") }
fn dispatch(n: u8) -> bool { n.is_multiple_of(0) }
fn repaired(n: u8) -> bool { DivisorPolicy::is_multiple_of(n, 0) }

type Nested = Result<Result<u8,u8>,u8>;
trait ErrorPolicy { fn flatten(self) -> Result<u8,u8>; }
impl ErrorPolicy for Nested {
    fn flatten(self) -> Result<u8,u8> { normalize(self) }
}
fn normalize(input: Nested) -> Result<u8,u8> {
    match input { Ok(v) => v, Err(_) => Err(1) }
}
fn error_model(_: Nested) -> Result<u8,u8> { Err(1) }
fn error_tripwire(_: Nested) -> Result<u8,u8> { panic!("entered error model") }
fn collapse(code: u8) -> Result<u8,u8> { Nested::Err(code).flatten() }
fn restore(code: u8) -> Result<u8,u8> { ErrorPolicy::flatten(Nested::Err(code)) }

#[cfg(kani)]
#[kani::proof]
#[kani::stub(rule, model)]
fn weak() { let n: u8 = kani::any(); assert!(!dispatch(n) || n == 0); }
#[cfg(kani)]
#[kani::proof]
#[kani::stub(rule, tripwire)]
fn reach() { let n: u8 = kani::any(); assert!(!dispatch(n) || n == 0); }
#[cfg(kani)]
#[kani::proof]
fn strict() { assert!(!dispatch(kani::any()), "zero divisor forbidden"); }
#[cfg(kani)]
#[kani::proof]
fn fixed() { assert!(!repaired(kani::any())); }
#[cfg(kani)]
#[kani::proof]
#[kani::stub(rule, tripwire)]
fn fixed_reach() { assert!(!repaired(1)); }
#[cfg(kani)]
#[kani::proof_for_contract(policy)]
fn contract() { policy(kani::any(), kani::any()); }
#[cfg(kani)]
#[kani::proof]
#[kani::stub_verified(policy)]
fn caller_contract() { assert!(!dispatch(kani::any()), "caller lost contract"); }

#[cfg(kani)]
#[kani::proof]
#[kani::stub(normalize, error_model)]
fn weak_error() { assert!(collapse(kani::any()).is_err()); }
#[cfg(kani)]
#[kani::proof]
#[kani::stub(normalize, error_tripwire)]
fn reach_error() { assert!(collapse(kani::any()).is_err()); }
#[cfg(kani)]
#[kani::proof]
fn strict_error() { assert!(collapse(kani::any()) == Err(1), "error normalization lost"); }
#[cfg(kani)]
#[kani::proof]
fn fixed_error() { assert!(restore(kani::any()) == Err(1)); }
#[cfg(kani)]
#[kani::proof]
#[kani::stub(normalize, error_tripwire)]
fn fixed_reach_error() { assert!(restore(2).is_err()); }

#[cfg(not(kani))]
fn main() {
    for n in 0..=u8::MAX {
        println!("{} {} {} {} {}", n,dispatch(n),repaired(n),collapse(n).unwrap_err(),restore(n).unwrap_err());
    }
}
