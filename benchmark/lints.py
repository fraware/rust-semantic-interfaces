"""Small independent reductions motivated by rust-lang/rust-clippy issue numbers."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

VERSIONS = ("1.69.0", "1.75.0", "1.81.0", "1.83.0", "1.85.0", "1.86.0", "1.87.0", "1.88.0", "1.89.0", "1.91.0")
CASES = {
    15309: ("needless_range_loop", "fn f(a: [u8; 8]) { for j in 0..8 { std::hint::black_box((a[j], [2; 8][j])); } }"),
    15305: ("unused_async", 'async fn fetch() -> u16 { todo!("later") }'),
    15254: ("manual_abs_diff", "fn gap(x:&u64,y:&u64)->u64 { if x > y {x-y} else {y-x} }"),
    15225: ("arithmetic_side_effects", "fn index(n:std::num::NonZeroU32)->u32 { n.get()-1 }"),
    15204: ("manual_is_multiple_of", "fn f<R:std::ops::Rem<Output=u32>>(x:R,y:R)->bool { x%y == 0 }"),
    15176: ("unused_unit", "fn receive(_: Box<&dyn (FnMut(u16))>) {}"),
    15169: ("missing_panics_doc", "pub fn length()->usize { const { Some(12).unwrap() } }"),
    15068: ("needless_range_loop", "fn f(a: Vec<Vec<u16>>, b: Vec<u16>) { for k in 0..4 { std::hint::black_box((a[0][k], b[k])); } }"),
    15051: ("manual_ok_err", "struct Row(Result<u32,()>); fn value(r:&Row)->Option<&u32>{match &r.0 { Ok(x)=>Some(x), Err(_)=>None }}"),
    15032: ("needless_match", "fn f(a:Result<u8,u8>)->Result<u8,u8>{let y=match a {x @ (Ok(_) | Err(1))=>x, x=>return x}; println!(\"ok\"); y}"),
    15029: ("double_ended_iterator_last", "fn f()->usize{let mut n=0; let _=(0..4).inspect(|_| n+=1).last(); n}"),
    14934: ("borrow_deref_ref", 'fn f(s:&\'static str){{let local=String::new();let ref mut t=&*s; *t=&*local;} println!("{s}");}'),
    14932: ("identity_op", "fn f(){let _=0u32 + &Default::default();}"),
    14930: ("print_literal", 'fn f(){println!("{1} = {2:.0$}", 2, "pi", 3.14159);}'),
    14929: ("range_zip_with_len", "fn f(xs:&[u16]){for (_,n) in xs.iter().zip(0..xs.len()){assert!(n<xs.len());}}"),
    14833: ("unnecessary_to_owned", 'fn f(){let key=String::from("a"); let mut set=std::collections::HashSet::from([&key]); set.remove(&"a".to_owned());}'),
    14754: ("needless_match", 'fn f(r:Result<u8,()>)->Result<u8,()>{let o=match r{Ok(n)=>Ok(n), x@Err(_)=>return x}; println!("accepted");o}'),
    14716: ("manual_unwrap_or_default", 'struct Item(Option<String>);fn name(x:&Item)->&str{match x.0{Some(ref n)=>n,None=>""}}'),
    14704: ("unused_async", "trait Hook{async fn notify(&self){}}"),
    14607: ("needless_lifetimes", "fn read<'a>(p:&'a u16){(||{let _value:&'a u16=p;})();}"),
    14577: ("unused_unit", "trait Marker{} impl Marker for (){} fn accept<R:Marker>(f:impl FnOnce()->R){f();}fn f(){accept(|| -> () {panic!()});}"),
    14562: ("should_implement_trait", "pub struct Session;impl Session{pub fn clone(&self)->Result<Self,()>{Ok(Session)}}"),
    14474: ("needless_return", "fn f()->u8{return 23; #[cfg(any())] 17}"),
    14377: ("shadow_unrelated", "fn f(){let a;let b;(a,b)=(2,3);println!(\"{a} {b}\");}"),
    14255: ("missing_asserts_for_indexing", "fn f(x:&[u16])->u16{assert_eq!(x.len(),2);x[0]+x[1]}"),
    14201: ("unnecessary_map_or", 'fn f(x:Option<String>,tag:String)->bool{let y=x.map_or(false, |s| s==tag);println!("{tag}");y}'),
    14192: ("manual_slice_fill", "fn f(s:&mut [usize]){for i in 0..s.len(){s[i]=i;}}"),
    14189: ("manual_slice_fill", "fn f(){let mut data=vec![1u8,2];for item in &mut data{*item=!*item;}println!(\"{data:?}\");}"),
    14148: ("needless_option_as_deref", "fn consume(_:Option<&mut String>){} trait Hook{fn run(&self,mut x:Option<&mut String>){consume(x.as_deref_mut());consume(x);}}"),
    14099: ("match_bool", "fn f(flag:bool){match flag {true=>'exit:{break 'exit;},false=>()}}"),
    14091: ("missing_const_for_fn", "struct Guard<'a>(u32,&'a mut Vec<u8>);impl Guard<'_>{fn id(self)->u32{let g=std::mem::ManuallyDrop::new(self);g.0}}"),
    14054: ("arithmetic_side_effects", "fn concatenate(a:String,b:String)->String{a+&b}"),
    14013: ("missing_const_for_fn", "pub fn access(p:&std::sync::Arc<u8>)->&u8{p}"),
    13900: ("redundant_clone", 'fn pair(x:impl Clone+std::fmt::Display)->String{let y=x.clone();format!("{}/{}",x,y)}'),
    13883: ("manual_assert", 'fn f(){if cfg!(debug_assertions){panic!("development")}}'),
    13795: ("shadow_unrelated", "struct Node{n:u8} fn take(n:Node)->u8{let Node{n,..}=n;n}"),
    13776: ("needless_late_init", "macro_rules! set{($p:ident)=>{$p=3;}} fn f()->u8{let val;set!(val);val}"),
    13578: ("extra_unused_lifetimes", "trait Ref{} impl<'a,T:'a> Ref for Box<T> where &'a T:Ref {}"),
    11561: ("needless_pass_by_ref_mut", "pub fn adapt(p:&mut impl FnMut(u8)->bool)->impl FnMut(&u8)->bool + '_ {move |v|p(*v)}"),
    11299: ("needless_pass_by_ref_mut", "async fn tick(n:&mut usize){async{*n+=2;}.await;}"),
}


def measure(version, work, detail=None):
    cmd = ["rustup", "run", version, "clippy-driver"]
    help_text = subprocess.check_output(cmd + ["-W", "help"], text=True)
    names = {line.split()[0].replace("-", "_") for line in help_text.splitlines()
             if len(line.split()) >= 2 and line.split()[1] in ("allow", "warn", "deny", "forbid")}
    observed = {}
    for issue, (name, source) in CASES.items():
        lint = "clippy::" + name
        if detail is not None:
            detail[issue] = None
        if lint not in names:
            observed[issue] = "absent"
            continue
        result = subprocess.run(cmd + ["--crate-type=lib", "--edition=2021", "--emit=metadata",
                                "--error-format=json", "--force-warn", lint, "-"],
                                cwd=work, input=source, text=True, capture_output=True, timeout=30)
        events = [json.loads(line) for line in result.stderr.splitlines()]
        if result.returncode == 1 and any(e["level"] == "error" for e in events):
            observed[issue] = "rejected"
        elif result.returncode:
            raise RuntimeError(result.stderr)
        else:
            observed[issue] = "warn" if any((e.get("code") or {}).get("code") == lint
                                              for e in events) else "quiet"
            if detail is not None:
                hits = [e for e in events if (e.get("code") or {}).get("code") == lint]
                edits = [[(s["byte_start"], s["byte_end"], s["suggested_replacement"],
                           s["suggestion_applicability"]) for s in child["spans"]
                          if s.get("suggested_replacement") is not None]
                         for e in hits for child in e["children"]]
                detail[issue] = {"present": bool(hits), "edits": [group for group in edits if group],
                                 "messages": [e["message"] for e in hits],
                                 "children": [[child["message"] for child in e["children"]] for e in hits]}
    return observed


if __name__ == "__main__":
    baseline = json.loads(Path(__file__).with_name("lints.json").read_text())
    cases = baseline["cases"]
    if tuple(baseline["commits"]) != VERSIONS or set(cases) != set(map(str, CASES)):
        raise SystemExit("Clippy benchmark inventory changed")
    for issue, (name, source) in CASES.items():
        record = cases[str(issue)]
        if (record["sha256"] != hashlib.sha256(source.encode()).hexdigest()
                or record["lint"] != name or len(record["pattern"]) != len(VERSIONS)
                or record["issue"] != f"https://github.com/rust-lang/rust-clippy/issues/{issue}"):
            raise SystemExit(f"unregistered change to {issue}")
    differences = []
    with tempfile.TemporaryDirectory() as tmp:
        for release in VERSIONS:
            subprocess.run(["rustup", "toolchain", "install", release, "--profile", "minimal",
                            "--component", "clippy"], check=True, timeout=180)
            compiler = subprocess.check_output(["rustc", "+" + release, "-vV"], text=True)
            commit = baseline["commits"][release]
            if f"commit-hash: {commit}\n" not in compiler or "host: x86_64-unknown-linux-gnu" not in compiler:
                raise RuntimeError(compiler)
            results = measure(release, Path(tmp))
            print("LINTS", json.dumps([release, compiler, results]), flush=True)
            for issue, result in results.items():
                if cases[str(issue)]["pattern"][VERSIONS.index(release)] != result[0]:
                    differences.append((issue, release, result))
    if differences:
        raise SystemExit(f"changed Clippy observations: {differences}")
