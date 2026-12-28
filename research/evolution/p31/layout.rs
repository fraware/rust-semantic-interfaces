// Disclosed diagnostic for model-checking/kani#5077 on x86_64 Linux.
// Each invocation selects one obligation, including during code generation.
#[derive(Clone, Copy)]
#[repr(C)]
enum Probe {
    Data(u8),
    Empty,
}

#[cfg_attr(kani, kani::proof)]
fn probe() {
    #[cfg(not(kani))]
    println!("size={} align={}", std::mem::size_of::<Probe>(), std::mem::align_of::<Probe>());
    #[cfg(second)]
    {
        let a = [Probe::Empty, Probe::Data(9)];
        // SAFETY: index 1 is initialized and inside the same array.
        let e = unsafe { *a.as_ptr().add(1) };
        assert!(matches!(e, Probe::Data(9)), "second_value");
    }
    #[cfg(third)]
    {
        let a = [Probe::Empty, Probe::Empty, Probe::Empty, Probe::Data(0), Probe::Data(1)];
        // SAFETY: index 2 is initialized and inside the same array.
        let e = unsafe { *a.as_ptr().add(2) };
        assert!(!matches!(e, Probe::Empty), "third_false");
    }
    #[cfg(roundtrip)]
    {
        let m = std::mem::MaybeUninit::new(Probe::Data(3));
        // SAFETY: new initialized the entire value.
        let e = unsafe { m.assume_init() };
        assert!(matches!(e, Probe::Data(3)), "roundtrip_value");
    }
}
#[cfg(not(kani))]
fn main() { probe() }
