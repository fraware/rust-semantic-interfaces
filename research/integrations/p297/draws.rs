use proptest::prelude::*;
use proptest::strategy::ValueTree;
use proptest::test_runner::TestRunner;

fn main() {
    let mut runner = TestRunner::deterministic();
    let strategy = any::<[u128; 16]>();
    for _ in 0..256 {
        let row = strategy.new_tree(&mut runner).unwrap().current();
        println!("{row:?}");
    }
}
