// Revised provider with equivalent implementation.
use std::fs::File;
pub trait Policy {
    fn unlock(&self) -> std::io::Result<()>;
}
impl Policy for File {
    fn unlock(&self) -> std::io::Result<()> {
        Err(std::io::ErrorKind::PermissionDenied.into())
    }
}
