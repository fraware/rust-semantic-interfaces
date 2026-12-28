// Real rustc smoke fixture. This checks selected trait dispatch behavior;
// it is NOT itself a standalone rustc_public analyzer or correctness proof.
#![allow(dead_code)]

struct Unit;

trait Alpha {
    fn r#async(&self) -> u32;
    fn café(&self) -> u32;
}
trait Beta {
    fn r#async(&self) -> u32;
}
impl Alpha for Unit {
    fn r#async(&self) -> u32 { 11 }
    fn café(&self) -> u32 { 31 }
}
impl Beta for Unit {
    fn r#async(&self) -> u32 { 23 }
}
fn main() {
    let v = Unit;
    println!(
        "{{\"schema_version\":1,\"decisions\":{{\"Alpha::r#async\":{},\"Beta::r#async\":{},\"Alpha::café\":{}}},\"unsupported\":[]}}",
        <Unit as Alpha>::r#async(&v),
        <Unit as Beta>::r#async(&v),
        <Unit as Alpha>::café(&v),
    );
}
