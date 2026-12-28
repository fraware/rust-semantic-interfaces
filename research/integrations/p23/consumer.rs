#![allow(dead_code)]
struct Hub;
struct Red;
struct Alias;
struct Blue;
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

fn reference() -> u8 {
    let tag = Red;
    #[cfg(native_guard)]
    assert!(expected(&tag), "wrong policy");
    Hub.evaluate(tag)
}
#[cfg_attr(kani, kani::proof)]
fn broad_reference() { assert!(reference() <= 8); }
#[cfg_attr(kani, kani::proof)]
fn exact_reference() { assert!(reference() == 7); }

fn same() -> u8 {
    let tag = Red;
    #[cfg(native_guard)]
    assert!(expected(&tag), "wrong policy");
    Hub.evaluate(tag)
}
#[cfg_attr(kani, kani::proof)]
fn broad_same() { assert!(same() <= 8); }
#[cfg_attr(kani, kani::proof)]
fn exact_same() { assert!(same() == 7); }

fn equivalent() -> u8 {
    let tag = Alias;
    #[cfg(native_guard)]
    assert!(expected(&tag), "wrong policy");
    Hub.evaluate(tag)
}
#[cfg_attr(kani, kani::proof)]
fn broad_equivalent() { assert!(equivalent() <= 8); }
#[cfg_attr(kani, kani::proof)]
fn exact_equivalent() { assert!(equivalent() == 7); }

fn different() -> u8 {
    let tag = Blue;
    #[cfg(native_guard)]
    assert!(expected(&tag), "wrong policy");
    Hub.evaluate(tag)
}
#[cfg_attr(kani, kani::proof)]
fn broad_different() { assert!(different() <= 8); }
#[cfg_attr(kani, kani::proof)]
fn exact_different() { assert!(different() == 7); }

#[cfg(native_guard)]
fn main() {
    match std::env::args().nth(1).unwrap().as_str() {
        "reference" => { reference(); }
        "same" => { same(); }
        "equivalent" => { equivalent(); }
        "different" => { different(); }
        _ => panic!("bad case"),
    }
}
#[cfg(lint_control)]
fn deliberate(v: &[u8]) -> bool { v.len() == 0 }
