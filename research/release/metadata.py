"""Check the private rehearsal against the workflow and citation we ship."""
from pathlib import Path
import tomllib
import yaml


def read_yaml(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


project = tomllib.loads(Path("release/pyproject.toml").read_text())["project"]
citation = read_yaml("release/CITATION.cff")
author, = citation["authors"]
name = f"{author['given-names']} {author['family-names']}"
if (citation["version"] != project["version"] or citation["license"] != project["license"]
        or project["authors"] != [{"name": name}]
        or Path("release/README.md").read_text().splitlines()[0] != "# " + citation["title"]):
    raise SystemExit("Citation, README and distribution metadata disagree")
private = Path(".github/workflows/release-inventory.yml").read_text()
public = read_yaml("release/ci.yml")
if public["jobs"]["distribution"] != yaml.safe_load(
        private.replace("bash release/check.sh", "bash ci/check.sh"))["jobs"]["distribution"]:
    raise SystemExit("Distribution CI differs from the exported workflow")
print("Citation and release workflow agree with the candidate")
