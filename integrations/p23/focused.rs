#![allow(dead_code)]
struct Hub;
struct Red;
struct Alias;
struct Blue;
trait Approved { fn approved(&self) -> bool; }
impl Approved for Red { fn approved(&self) -> bool { true } }
impl Approved for Alias { fn approved(&self) -> bool { false } }
impl Approved for Blue { fn approved(&self) -> bool { false } }
trait Rule<K> {
    const CODE: u8;
    fn evaluate(&self, _: K) -> u8 { Self::CODE }
}
impl Rule<Red> for Hub { const CODE: u8 = 7; }
impl Rule<Alias> for Hub { const CODE: u8 = 7; }
impl Rule<Blue> for Hub { const CODE: u8 = 8; }

#[cfg(native_guard)]
fn expected<T: 'static>(_: &T) -> bool {
    std::any::TypeId::of::<T>() == std::any::TypeId::of::<Red>()
}

fn reference(verify_policy: bool) -> u8 {
    let tag = Red;
    #[cfg(native_guard)]
    assert!(expected(&tag), "wrong policy");
    if verify_policy { assert!(tag.approved(), "wrong implementation tag"); }
    Hub.evaluate(tag)
}
#[cfg_attr(kani, kani::proof)]
fn broad_reference() { assert!(reference(false) <= 8); }
#[cfg_attr(kani, kani::proof)]
fn exact_reference() { assert!(reference(false) == 7); }

fn same(verify_policy: bool) -> u8 {
    let tag = Red;
    #[cfg(native_guard)]
    assert!(expected(&tag), "wrong policy");
    if verify_policy { assert!(tag.approved(), "wrong implementation tag"); }
    Hub.evaluate(tag)
}
#[cfg_attr(kani, kani::proof)]
fn broad_same() { assert!(same(false) <= 8); }
#[cfg_attr(kani, kani::proof)]
fn exact_same() { assert!(same(false) == 7); }

fn equivalent(verify_policy: bool) -> u8 {
    let tag = Alias;
    #[cfg(native_guard)]
    assert!(expected(&tag), "wrong policy");
    if verify_policy { assert!(tag.approved(), "wrong implementation tag"); }
    Hub.evaluate(tag)
}
#[cfg_attr(kani, kani::proof)]
fn broad_equivalent() { assert!(equivalent(false) <= 8); }
#[cfg_attr(kani, kani::proof)]
fn exact_equivalent() { assert!(equivalent(false) == 7); }

fn different(verify_policy: bool) -> u8 {
    let tag = Blue;
    #[cfg(native_guard)]
    assert!(expected(&tag), "wrong policy");
    if verify_policy { assert!(tag.approved(), "wrong implementation tag"); }
    Hub.evaluate(tag)
}
#[cfg_attr(kani, kani::proof)]
fn broad_different() { assert!(different(false) <= 8); }
#[cfg_attr(kani, kani::proof)]
fn exact_different() { assert!(different(false) == 7); }

#[cfg(native_guard)]
fn main() {
    match std::env::args().nth(1).unwrap().as_str() {
        "reference" => { reference(false); }
        "same" => { same(false); }
        "equivalent" => { equivalent(false); }
        "different" => { different(false); }
        _ => panic!("bad case"),
    }
}
#[cfg(lint_control)]
fn deliberate(v: &[u8]) -> bool { v.len() == 0 }

#[cfg_attr(kani, kani::proof)]
fn policy_reference() { reference(true); }

#[cfg_attr(kani, kani::proof)]
fn policy_same() { same(true); }

#[cfg_attr(kani, kani::proof)]
fn policy_equivalent() { equivalent(true); }

#[cfg_attr(kani, kani::proof)]
fn policy_different() { different(true); }
