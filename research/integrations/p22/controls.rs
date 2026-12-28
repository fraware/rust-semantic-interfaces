trait Pick { fn stamp(&self) -> u8; }
struct A;
struct B;
impl Pick for A { fn stamp(&self) -> u8 { 1 } }
impl Pick for B { fn stamp(&self) -> u8 { 2 } }

#[cfg(not(changed))] type Left = A;
#[cfg(changed)] type Left = B;
#[cfg(not(changed))] type Right = B;
#[cfg(changed)] type Right = A;

fn swapped(left: Left, right: Right) -> (u8,u8) { (left.stamp(), right.stamp()) }
fn generic<T: Pick>(x: &T) -> u8 { x.stamp() }
fn dynamic(x: &dyn Pick) -> u8 { x.stamp() }
fn stable() -> u8 { A.stamp() }
macro_rules! pick { ($e:expr) => { $e.stamp() } }
macro_rules! pair { ($a:expr, $b:expr) => { ($a.stamp(), $b.stamp()) } }
fn repeated(a: Left, b: Right) -> (u8,u8) { (pick!(a),pick!(b)) }
fn grouped(a: Left, b: Right) -> (u8,u8) { pair!(a,b) }

trait Legacy { fn identify(&self) -> u8; }
struct X;
impl Legacy for X { fn identify(&self) -> u8 { 3 } }
#[cfg(changed)]
impl X { fn identify(&self) -> u8 { 4 } }
fn redirect(x: X) -> (u8,u8) { (x.identify(), x.identify()) }

fn main() {
    #[cfg(not(changed))] let args = || (A,B);
    #[cfg(changed)] let args = || (B,A);
    let (a,b) = args();
    println!("{:?} {:?} {:?} {} {} {} {:?}", swapped(a,b), repeated(args().0,args().1),
             grouped(args().0,args().1), generic(&A), dynamic(&B), stable(), redirect(X));
}
