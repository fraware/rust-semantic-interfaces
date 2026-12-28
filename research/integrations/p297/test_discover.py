import tempfile
import unittest
from pathlib import Path
from discover import bounds, discover, inputs, neighbors, seeds


OLD = """pub struct Boxed;
impl Boxed {
    pub fn from_int(x:i16) -> Result<Self,()> {
        let n = step(x);
        if n < 0 { Err(()) } else { Ok(Self) }
    }
}
fn step(x:i16) -> i16 {
    let v = x - 12;
    v - 19
}
#[kani::proof]
fn limited() {
    let x:i16 = kani::any();
    kani::assume(x >= 8);
    assert!(Boxed::from_int(x).is_ok());
}
#[test]
fn literal() { assert!(Boxed::from_int(40).is_ok()); }
"""
NEW = OLD.replace("x - 12","x.saturating_sub(12)")


class Tests(unittest.TestCase):
    def examine(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name,source in (("current",text),("prior",OLD)):
                path = root/name/"src/lib.rs"
                path.parent.mkdir(parents=True)
                path.write_text(source)
            return discover(root/"current",root/"prior")

    def test_change_through_call(self):
        item = self.examine(NEW)["candidates"][0]
        self.assertEqual(item["name"],"Boxed::from_int")
        step = next(op for op in item["operations"] if op["chain"]==["from_int","step"])
        self.assertTrue(step["changed"])
        self.assertIn([10,["v"]],step["propagation"])

    def test_restriction(self):
        item = self.examine(NEW)["candidates"][0]
        self.assertEqual(list(neighbors(item["restrictions"],item["types"])),[(0,7)])
        self.assertEqual(item["seeds"],[[40]])

    def test_missing_proof(self):
        item = self.examine(NEW.split("#[kani")[0])["candidates"][0]
        self.assertEqual(item["proofs"],[])

    def test_schedules(self):
        item = self.examine(NEW)["candidates"][0]
        arms = inputs(item,{"src/lib.rs":NEW.splitlines()},[[i]*16 for i in range(256)])
        self.assertEqual([len(x) for x in arms.values()],[64]*3)
        self.assertIn([7],arms["kit"])
        self.assertIn([-32768],arms["native"])
        self.assertIn([40],arms["kit"])

    def test_types(self):
        self.assertEqual(bounds("i8"),(-128,127))
        self.assertEqual(bounds("u64"),(0,2**64-1))
        self.assertEqual(bounds("isize"),(-2**63,2**63-1))

    def test_uncertain_syntax(self):
        self.assertEqual(self.examine("fn incomplete(")["skipped"],["src/lib.rs"])

    def test_skip_noninteger(self):
        self.assertEqual(self.examine("pub fn f(x:bool)->Option<u8>{None}")["candidates"],[])

    def test_literal_width_and_arity(self):
        self.assertEqual(seeds(["assert!(a(256))","assert!(a(1,2))"],"a",["u8"]),[])

    def test_skip_rejected_equality(self):
        item = self.examine("""pub fn f(x:i8,y:i8,z:i8) -> Option<i8> {
            if x == 4 && y == 7 { return Some(z+1); }
            if x == 0 || y == 0 { return None; }
            None
        }""")["candidates"][0]
        self.assertEqual(item["operations"][0]["guards"],{"x":[4],"y":[7]})
