use std::fs::File;
use provider::Policy;

fn release(file: &File) -> std::io::Result<()> {
    Policy::unlock(file)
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
