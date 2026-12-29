//! Measure one observation per prefix, including the empty iterator.
//! The iterator stays live until after the first destructor count is read.
use std::rc::Rc;
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};

struct Ticket<'a>(&'a AtomicUsize, i32);
impl Drop for Ticket<'_> {
    fn drop(&mut self) {
        self.0.fetch_add(1, Ordering::SeqCst);
    }
}

macro_rules! experiment {
    ($name:ident, $ty:ident) => {
        fn $name(n: usize, k: usize, other: usize, weak: usize, edit: bool) {
            let drops = AtomicUsize::new(0);
            let seed = $ty::new(Ticket(&drops, 7));
            let aliases: Vec<_> = (0..other).map(|_| seed.clone()).collect();
            let watchers: Vec<_> = (0..weak).map(|_| $ty::downgrade(&seed)).collect();
            let mut it: Box<dyn Iterator<Item = _> + '_> = if edit {
                Box::new(std::iter::repeat_n(seed, n))
            } else {
                Box::new(std::iter::repeat(seed).take(n))
            };
            let (mut value, mut recover, mut borrow, mut strong, mut observed_weak) = (0,0,0,0,0);
            for _ in 0..k {
                let mut item = it.next().unwrap();
                value += item.1;
                strong = $ty::strong_count(&item);
                observed_weak = $ty::weak_count(&item);
                borrow += usize::from($ty::get_mut(&mut item).is_some());
                recover += usize::from($ty::try_unwrap(item).is_ok());
            }
            let early = drops.load(Ordering::SeqCst);
            drop(it);
            let late = drops.load(Ordering::SeqCst);
            drop(watchers);
            drop(aliases);
            assert_eq!(drops.load(Ordering::SeqCst), 1);
            println!("{},{n},{k},{other},{weak},{},{value},{strong},{observed_weak},{recover},{borrow},{early},{late}",
                     stringify!($ty), usize::from(edit));
        }
    };
}

experiment!(rc, Rc);
experiment!(arc, Arc);

fn main() {
    for n in [0, 1, 2, 4, 7] {
        for k in 0..=n {
            for other in 0..=2 {
                for weak in 0..=2 {
                    for edit in [false, true] {
                        rc(n, k, other, weak, edit);
                        arc(n, k, other, weak, edit);
                    }
                }
            }
        }
    }
}
