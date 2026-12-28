// Independent adversarial trait-path fixture, privately designed 2026-12-19.
// It is not an upstream Kani test. Rust public API receives no changes.
// kani-flags: -Z stubbing

#![allow(dead_code)]

struct Unit;

trait Alpha {
    type Output;
    const LIMIT: u32;
    fn r#async(&self) -> u32;
    fn café(&self) -> u32;
}

trait Beta {
    fn r#async(&self) -> u32;
}

impl Alpha for Unit {
    type Output = u32;
    const LIMIT: u32 = 7;

    fn r#async(&self) -> u32 {
        11
    }

    fn café(&self) -> u32 {
        31
    }
}

impl Beta for Unit {
    fn r#async(&self) -> u32 {
        23
    }
}

fn stub_alpha(_: &Unit) -> u32 {
    101
}

fn stub_beta(_: &Unit) -> u32 {
    202
}

fn stub_unicode(_: &Unit) -> u32 {
    303
}

#[kani::proof]
#[kani::stub(<Unit as Alpha>::r#async, stub_alpha)]
fn raw_alpha_only() {
    let v = Unit;
    assert_eq!(<Unit as Alpha>::r#async(&v), 101);
    assert_eq!(<Unit as Beta>::r#async(&v), 23);
}

#[kani::proof]
#[kani::stub(<Unit as Beta>::r#async, stub_beta)]
fn raw_beta_only() {
    let v = Unit;
    assert_eq!(<Unit as Alpha>::r#async(&v), 11);
    assert_eq!(<Unit as Beta>::r#async(&v), 202);
}

#[kani::proof]
#[kani::stub(<Unit as Alpha>::café, stub_unicode)]
fn unicode_only() {
    let v = Unit;
    assert_eq!(<Unit as Alpha>::café(&v), 303);
    assert_eq!(<Unit as Alpha>::r#async(&v), 11);
}

#[kani::proof]
fn untouched_items() {
    let v = Unit;
    let _: <Unit as Alpha>::Output = 13u32;
    assert_eq!(<Unit as Alpha>::LIMIT, 7);
    assert_eq!(<Unit as Alpha>::r#async(&v), 11);
    assert_eq!(<Unit as Beta>::r#async(&v), 23);
    assert_eq!(<Unit as Alpha>::café(&v), 31);
}

// Expected FAILURE: replacing Alpha's method must not replace Beta's method.
// If the wrong trait is stubbed to the same value, this false claim could pass.
#[kani::proof]
#[kani::stub(<Unit as Alpha>::r#async, stub_alpha)]
fn wrong_target_leak() {
    let v = Unit;
    assert_eq!(<Unit as Beta>::r#async(&v), 101);
}

// Expected FAILURE: the original Alpha body must no longer determine the call.
#[kani::proof]
#[kani::stub(<Unit as Alpha>::r#async, stub_alpha)]
fn false_original_implementation() {
    let v = Unit;
    assert_eq!(<Unit as Alpha>::r#async(&v), 11);
}
