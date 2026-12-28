fn first(x: u8) -> u8 {
    if x > 0 {
        if x == 2 { 2 } else { x }
    } else { 0 }
}

struct Second;
impl Second {
    fn apply(x: u8) -> u8 {
        if x == 3 { 3 } else { x }
    }
}

#[kani::proof]
fn later_call() {
    assert_eq!(first(0), 0);
    assert_eq!(first(2), 2);
    assert_eq!(Second::apply(1), 1);
}

#[kani::proof]
#[kani::unwind(6)]
fn later_iteration() {
    let n: u8 = kani::any();
    kani::assume(n <= 4);
    let mut i = 0;
    while i < n {
        assert_eq!(first(0), 0);
        assert_eq!(Second::apply(i), i);
        i += 1;
    }
}

#[kani::proof]
#[kani::unwind(6)]
fn restricted() {
    let n: u8 = kani::any();
    kani::assume(n <= 2);
    let mut i = 0;
    while i < n {
        assert_eq!(first(i), i);
        assert_eq!(Second::apply(i), i);
        i += 1;
    }
}
