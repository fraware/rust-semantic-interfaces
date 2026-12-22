pub trait Choose { fn choose(&self) -> u8; }
impl Choose for u8 { fn choose(&self) -> u8 { *self } }
pub fn generic<T: Choose>(x: T) -> u8 { x.choose() }
pub fn dynamic(x: &dyn Choose) -> u8 { x.choose() }
pub fn concrete(x: u8) -> u8 { x.choose() + Choose::choose(&x) }
macro_rules! pick { ($x:expr) => { $x.choose() } }
pub fn expanded(x: u8) -> u8 { pick!(x) }
