from pathlib import Path
import sys
p=Path(sys.argv[1])
s=(p/"old-root.rs").read_text()
a="if body_has_const_param_block(body) {"
assert s.count(a)==1
(p/"old-restricted.rs").write_text(s.replace(a,"if crate::old_public_restricted(rustc_internal::stable(def_id)) {"))
