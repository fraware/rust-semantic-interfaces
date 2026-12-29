//! Compare five independently maintained compiler-version interfaces.
fn observations() -> [bool; 5] {
    let compiler = rustc_version::version().expect("query rustc");
    let built = rustc_version_runtime::version();
    let config = autocfg::AutoCfg::with_dir(std::env::temp_dir()).expect("detect rustc");
    [
        config.probe_rustc_version(1, 81),
        version_check::is_min_version("1.81.0").expect("read release"),
        rustversion::cfg!(since(1.81)),
        (compiler.major, compiler.minor) >= (1, 81),
        (built.major, built.minor) >= (1, 81),
    ]
}

fn main() {
    println!("{:?}", observations());
}

#[test]
fn agreement() {
    let values = observations();
    assert!(values.iter().all(|v| *v == values[0]));
}
