// Calibration only. These types have no handwritten sampler or manual Arbitrary impl.
#[cfg_attr(kani, derive(kani::Arbitrary))]
enum Mode {
    Off,
    Value(u8),
    Channel { id: u16 },
}

#[cfg_attr(kani, derive(kani::Arbitrary))]
struct Request {
    mode: Mode,
    alternate: Option<u8>,
}

fn choose(request: Request) -> u16 {
    match request.mode {
        Mode::Off => u16::from(request.alternate.unwrap_or(0)),
        Mode::Value(x) => u16::from(x),
        Mode::Channel { id } => id,
    }
}

#[cfg(kani)]
#[kani::proof]
#[kani::unwind(6)]
fn property() {
    let request: Request = kani::any();
    let data = kani::vec::any_vec::<u8, 3>();
    if let Mode::Channel { id } = request.mode {
        assert_eq!(choose(request), id);
    } else {
        assert!(choose(request) <= 255);
    }
    if data.is_empty() {
        assert_eq!(data.len(), 0);
    } else {
        assert!(data.len() <= 3);
    }
}
