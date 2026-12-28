"""Generate deterministic local fixtures with controlled requested list sizes."""
from pathlib import Path
import sys
p=Path(sys.argv[1])
lines=["#![allow(dead_code, unused_variables)]", "extern crate e6c_dependency;", "pub trait Flag {"]
lines += [f"    const C{i}: usize;" for i in range(128)]
lines += ["}"]
for n in (0,1,16,128):
    for variant in ("none","first","last"):
        if n==0 and variant!="none":
            continue
        lines += [f"pub fn bench_{n}_{variant}<T: Flag, const N: usize>() {{"]
        ops=[f"    std::hint::black_box(T::C{i});" for i in range(n)]
        if variant!="none":
            guard="    const { assert!(N >= 4); }"
            ops.insert(0 if variant=="first" else len(ops),guard)
        lines += ops+["}"]
lines += ["pub fn cross_root<const N: usize>() { e6c_dependency::wrapper::<N>(); }",
          "pub fn cross_closure<const N: usize>() -> impl Fn() { e6c_dependency::closure_guard::<N>() }",
          "pub fn cross_async<const N: usize>() -> impl std::future::Future<Output=()> { e6c_dependency::async_guard::<N>() }"]
p.write_text("\n".join(lines)+"\n",encoding="utf-8")
