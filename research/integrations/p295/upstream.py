"""Cross-check projection results in complete checkouts with Cargo."""
from pathlib import Path
import tempfile
from history import call
from history_cases import CASES

CHECK = """
#[test]
fn p295_signed_distance() {
    let mut discrepancies = 0u32;
    for x in i8::MIN..=i8::MAX {
        for y in i8::MIN..=i8::MAX {
            let got = <i8 as Int>::abs_diff(x, y);
            let want = ((x as i16) - (y as i16)).unsigned_abs() as u8;
            discrepancies += (got != want) as u32;
        }
    }
    assert_eq!(discrepancies, 0);
}
"""


def run(root, task):
    repo, sha = CASES[task]
    call(root,"compiler","rustc","+stable","-vV")
    call(root,"init","git","init","-q")
    call(root,"fetch","git","fetch","--depth=2","--no-tags","https://github.com/"+repo+".git",sha)
    for label, rev in (("old",sha+"^"),("new",sha)):
        call(root,label+"-checkout","git","checkout","--detach",rev)
        call(root,label+"-head","git","rev-parse","HEAD")
        cmd = ["cargo","+stable","test","-p","libm" if task=="math" else "unicode-width"]
        if task=="math":
            cmd.append("--lib")
        call(root,label+"-suite",*cmd,limit=240,required=False)
        if task=="math":
            path = "src/math/support/int_traits.rs"
            with (root/path).open("a") as out:
                out.write(CHECK)
            target = "p295_signed_distance"
        else:
            path = "tests/tests.rs"
            call(root,label+"-test","git","restore","--source",sha,"--",path)
            target = "test_stacked_variation_selectors_before_ligature"
        call(root,label+"-target",*cmd,target,limit=120,required=False)
        call(root,label+"-restore","git","restore","--",path)


if __name__=="__main__":
    import sys
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp),sys.argv[1])
