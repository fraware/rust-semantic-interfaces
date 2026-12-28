"""Offline shadow policy. A candidate still requires review and a full shadow."""
import hashlib
import re


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def proof(text, harness, rc):
    if (rc != 0 or re.findall(r"^Checking harness (.+?)\.\.\.$",text,re.M) != [harness]
            or re.findall(r"^VERIFICATION:- (\w+)$",text,re.M) != ["SUCCESSFUL"]
            or text.count("Complete - 1 successfully verified harnesses, 0 failures, 1 total.") != 1
            or "Status: FAILURE" in text or "Failed Checks:" in text
            or not text.startswith("Kani Rust Verifier 0.68.0 (standalone)\nCBMC 6.11.0\n")):
        return False
    return bool(re.search(r"^Check \d+: .+\.assertion\.\d+\n\s*- Status: SUCCESS$",text,re.M))


def decision(facts, harness, records, current, expected_pin):
    """Pin comes from the independently retained prior record. Never use a
    prior verdict as a substitute for checking its raw log and input context.
    """
    if not isinstance(current,str) or not re.fullmatch("[a-f0-9]{64}",current):
        return "rerun:configuration"
    if not expected_pin or harness not in facts.get("harnesses",{}):
        return "rerun:identity"
    if not facts.get("sites"):
        return "rerun:empty"
    for phase in ("old","probe"):
        record = records.get(phase,{})
        raw = record.get("raw")
        if not isinstance(raw,bytes) or record.get("context")!=current:
            return "rerun:configuration"
        if digest(raw)!=record.get("sha") or (phase=="old" and expected_pin!=digest(raw)):
            return "rerun:integrity"
        if not facts.get(phase) or record.get("sources")!=facts[phase]:
            return "rerun:source"
        text = raw.decode(errors="replace")
        if not proof(text,harness,record.get("rc")):
            return "rerun:"+phase
    tags = [s["tag"] for s in facts["sites"]]
    hits = re.findall(r'^Check \d+: .+\.cover\.\d+\n\s*- Status: (\w+)\n\s*- Description: "(P296_SITE_\d+)"$',text,re.M)
    if len(set(tags))!=len(tags) or sorted(t for _,t in hits)!=sorted(tags):
        return "rerun:markers"
    if not all(s=="UNREACHABLE" for s,_ in hits):
        return "rerun:reachable"
    return "review:excluded"
