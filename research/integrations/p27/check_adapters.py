"""Check syntax inference and both paths of paired replay drivers."""
import tempfile
from pathlib import Path
from unittest.mock import patch

import partitions
import meter
import replay
from infer import instrument


def check():
    source = b"""
#[kani::proof]
#[kani::stub(Item::pick, model)]
fn proof() { let x = Item::new(); let _ = x.choose(); }
"""
    impl = b"""
impl Item {
    fn choose(&self) {
        match self.mode {
            Mode::First => self.pick(),
            Mode::Second => {}
        }
    }
}
"""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"test.rs"
        path.write_bytes(impl)
        pos,plan = partitions.infer(source,[path],"proof")
        assert source[pos:].startswith(b"let _ =")
        assert plan["arms"]=={"Mode::First":["model"],"Mode::Second":[]}
    test = b"fn test() { if a { assert!(true); } }"
    assert instrument(test,"test").count(b"kani::cover!")==3
    for driver,case in [(replay,"db-old"),(meter,"old"),(partitions,"new")]:
        with patch.object(driver,"run") as call, patch.object(driver,"Trial"), patch("sys.argv",["check",case]):
            driver.main(True)
            assert call.call_count==1
            if driver is partitions:
                assert call.call_args.kwargs["reverse"] is True
            else:
                assert call.call_args.args[-1] is True


if __name__=="__main__":
    check()
