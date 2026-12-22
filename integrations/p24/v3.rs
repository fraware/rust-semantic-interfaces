use std::fs::File;
pub trait Policy {
    fn unlock(&self) -> std::io::Result<()>;
}
impl Policy for File {
    fn unlock(&self) -> std::io::Result<()> {
        Ok(())
    }
}
