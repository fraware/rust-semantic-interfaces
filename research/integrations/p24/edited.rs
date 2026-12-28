// Shift every token and rename the argument.
use std::fs::File;
use provider::Policy;

fn release(handle: &File) -> std::io::Result<()> {
    handle.unlock()
}
fn transaction() -> std::io::Result<()> {
    let file = File::open("libprovider.rlib").unwrap();
    release(&file)
}
#[test]
fn smoke() {
    let _ = transaction();
}
#[test]
fn obligation() {
    let result = transaction();
    assert_eq!(result.unwrap_err().kind(), std::io::ErrorKind::PermissionDenied);
}
#[test]
fn unrelated() { assert_eq!(2 + 2, 4); }
