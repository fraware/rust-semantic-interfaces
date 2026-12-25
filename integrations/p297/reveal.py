"""Post-disclosure only. Replay frozen schedules and an informed regression test."""
import json
from pathlib import Path
import tempfile
import sys
from history import OUT, call
from run import HERE, tree, campaign

TARGETS = {
    "chrono": """
#[test]
fn post_disclosure() {
    for year in [i32::MIN, i32::MAX] {
        assert_eq!(chrono::NaiveDate::from_isoywd_opt(year,1,chrono::Weekday::Mon),None);
    }
}
""",
    "jiff": """
#[test]
fn post_disclosure() {
    let date = jiff::civil::date(2024,7,15);
    assert_eq!(date.strftime("%Y %").to_string(),"2024 %");
}
"""
}


def main(root,key,repo,rev):
    call(root,"compiler","rustc","+stable","-vV")
    git = root/"git"
    git.mkdir()
    call(git,"init","git","init","-q")
    call(git,"fetch","git","fetch","--depth=2","--no-tags","https://github.com/"+repo+".git",rev,limit=180)
    call(git,"head","git","rev-parse","FETCH_HEAD")
    prior = call(git,"parent","git","rev-parse",rev+"^").strip()
    client = root/"client"
    client.mkdir()
    (client/"Cargo.toml").write_text('[package]\nname="replay"\nversion="0.1.0"\nedition="2021"\n'
        '[lib]\npath="test.rs"\n[dependencies]\n'+key+'={path="../upstream"}\n')
    (client/"test.rs").write_text(TARGETS[key])
    for tag,version in (("parent-test",prior),("corrected-test",rev)):
        target = tree(root,git,version,"upstream")
        call(client,tag,"cargo","+stable","test","--lib","--","--nocapture",limit=180,required=False)
        if tag=="parent-test":
            target.rename(root/"old")
            # Force recompilation even for equal-length files with old archive timestamps.
            call(client,"clean","cargo","+stable","clean","-p",key)
    cases = json.loads((HERE/"sealed"/(key+".json")).read_text())
    campaign(target,"reveal",cases)


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp),sys.argv[1],sys.argv[2],sys.argv[3])
