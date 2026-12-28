"""Generate balanced machine challenges after both strategies are frozen."""
import json
from pathlib import Path
import random
import secrets


def generate():
    seed = secrets.randbits(128)
    rng = random.Random(seed)
    folder = Path("tasks")
    folder.mkdir()
    (folder/"seed.txt").write_text(str(seed))
    plan = [(group, changed, first) for group in range(3)
            for changed in range(2) for first in range(2) for _ in range(2)]
    rng.shuffle(plan)
    order = {}
    for i,(group, changed, first) in enumerate(plan):
        task = f"t{i:02}"
        order[task] = ["metadata","direct"][::1 if first else -1] + ["native"]
        a,b = rng.sample(range(1,31),2)
        x,y = rng.sample(range(11,99),2)
        suffix = rng.randrange(10000)
        if group == 0:
            types = [f"Token{suffix}",f"Token{suffix+1}"]
            definitions = "".join(f"#[derive(Default)] struct {t};\n" for t in types)
        elif group == 1:
            types = [f"Width<{n}>" for n in (a,b)]
            definitions = "#[derive(Default)] struct Width<const N: usize>;"
        else:
            types = [f"[u8; {n}]" for n in (a,b)]
            definitions = ""
        left = rng.randrange(2)
        impls = [f"impl Policy<{tag}> for Hub {{ const MARK:u8 = {mark}; }}"
                 for tag,mark in zip(types,[x,y])]
        rng.shuffle(impls)
        source = f"""#![allow(dead_code)]
{definitions}
struct Hub;
trait Policy<T> {{
    const MARK:u8;
    fn apply(&self, _: T) -> u8 {{
        #[cfg(oracle)]
        {{ return Self::MARK; }}
        #[cfg(not(oracle))]
        {{ 7 }}
    }}
}}
{impls[0]}
{impls[1]}
type Expected = {types[left]};
type Candidate = {types[left ^ changed]};
fn reference() -> u8 {{ Hub.apply(Expected::default()) }}
fn current() -> u8 {{ Hub.apply(Candidate::default()) }}
#[cfg(native_guard)]
fn main() {{
    use std::any::TypeId;
    println!("{{}}",TypeId::of::<Expected>() == TypeId::of::<Candidate>());
}}
#[cfg(oracle)]
fn main() {{ println!("{{}} {{}}", reference(), current()); }}
"""
        (folder/task).mkdir()
        (folder/task/"case.rs").write_text(source)
    (folder/"order.json").write_text(json.dumps(order, indent=2))


if __name__ == "__main__":
    generate()
