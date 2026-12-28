struct Lens;
trait Width<const N: usize> {
    fn width(&self, _: [u8; N]) -> usize { N }
}
impl Width<2> for Lens {}
impl Width<3> for Lens {}
#[cfg(changed)] const K: usize = 3;
#[cfg(not(changed))] const K: usize = 2;
fn main() { println!("{} {}", Lens.width([0; K]), Lens.width([0; 2])); }
