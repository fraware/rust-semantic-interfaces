"""Strict version-one compatibility manifest and consumer-output contracts."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Any

_ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}\Z")
_TOOLCHAIN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+:-]{0,99}\Z")
_SHA = re.compile(r"[0-9a-f]{40}\Z")


class ContractError(ValueError):
    """The submitted manifest or consumer response violates its contract."""


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ContractError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _nonfinite(value: str) -> None:
    raise ContractError(f"non-finite JSON number {value} is invalid")


def load_json(source: bytes) -> Any:
    """Parse strict UTF-8 JSON with duplicate/non-finite values rejected."""
    try:
        return json.loads(
            source.decode("utf-8"),
            object_pairs_hook=_unique_pairs,
            parse_constant=_nonfinite,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ContractError(f"invalid UTF-8 JSON: {exc}") from exc


def _object(value: Any, keys: set[str], required: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ContractError(f"{label} must be a JSON object")
    missing, extra = required - value.keys(), value.keys() - keys
    if missing or extra:
        raise ContractError(f"{label} invalid fields; missing={sorted(missing)}, unexpected={sorted(extra)}")
    return value


def _name(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ContractError(f"{label} must be an identifier matching {_ID.pattern}")
    return value


def _argv(value: Any, label: str) -> tuple[str, ...]:
    if (
        not isinstance(value, list) or not 1 <= len(value) <= 64
        or any(not isinstance(x, str) or not x or "\x00" in x or len(x) > 4096 for x in value)
    ):
        raise ContractError(f"{label} must be an argv list of 1–64 nonempty strings")
    return tuple(value)


def _json_value(value: Any) -> None:
    """Reject floats and values that cannot be compared exactly by JSON type."""
    if value is None or type(value) in (str, bool, int):
        return
    if isinstance(value, list):
        for x in value:
            _json_value(x)
        return
    if isinstance(value, dict) and all(isinstance(k, str) for k in value):
        for x in value.values():
            _json_value(x)
        return
    raise ContractError("decision values must be JSON scalars/arrays/objects; floats are not supported")


def canonical(value: Any) -> str:
    """Canonical JSON prevents Python bool==int from masking a semantic change."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


@dataclass(frozen=True)
class Variant:
    id: str
    toolchain: str
    rustc_commit: str | None


@dataclass(frozen=True)
class Case:
    id: str
    argv: tuple[str, ...]
    expected: dict[str, Any]


@dataclass(frozen=True)
class InputRef:
    """One explicitly declared, immutable consumer source input."""
    path: str
    sha256: str | None


@dataclass(frozen=True)
class Plan:
    project: str
    manifest: Path
    digest: str
    variants: tuple[Variant, ...]
    cases: tuple[Case, ...]
    inputs: tuple[InputRef, ...]
    build: tuple[str, ...] | None
    timeout_seconds: int


def read_plan(path: Path) -> Plan:
    """Load a versioned plan; paths resolve relative to the manifest's folder."""
    path = path.resolve(strict=True)
    raw = path.read_bytes()
    if len(raw) > 1024 * 1024:
        raise ContractError("manifest exceeds 1 MiB")
    v = _object(
        load_json(raw),
        {"schema_version", "project", "variants", "cases", "inputs", "build", "timeout_seconds"},
        {"schema_version", "project", "variants", "cases"}, "manifest",
    )
    if type(v["schema_version"]) is not int or v["schema_version"] != 1:
        raise ContractError("manifest schema_version must be integer 1")
    project = _name(v["project"], "project")
    timeout = v.get("timeout_seconds", 60)
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ContractError("timeout_seconds must be an integer from 1 to 600")
    build = None if v.get("build") is None else _argv(v["build"], "build")
    if not isinstance(v["variants"], list) or not 2 <= len(v["variants"]) <= 8:
        raise ContractError("variants must contain 2–8 configurations")
    variants: list[Variant] = []
    for item in v["variants"]:
        obj = _object(item, {"id", "toolchain", "rustc_commit"}, {"id", "toolchain"}, "variant")
        ident = _name(obj["id"], "variant.id")
        tc = obj["toolchain"]
        if not isinstance(tc, str) or not _TOOLCHAIN.fullmatch(tc):
            raise ContractError(f"{ident}: invalid Rust toolchain name")
        sha = obj.get("rustc_commit")
        if sha is not None and (not isinstance(sha, str) or not _SHA.fullmatch(sha)):
            raise ContractError(f"{ident}: rustc_commit must be a 40-character lower-case SHA-1")
        variants.append(Variant(ident, tc, sha))
    if len({x.id for x in variants}) != len(variants):
        raise ContractError("variant identifiers must be unique")
    if not isinstance(v["cases"], list) or not 1 <= len(v["cases"]) <= 128:
        raise ContractError("cases must contain 1–128 tests")
    cases: list[Case] = []
    for item in v["cases"]:
        obj = _object(item, {"id", "argv", "expected"}, {"id", "argv", "expected"}, "case")
        ident = _name(obj["id"], "case.id")
        expect = _object(obj["expected"], {"decisions"}, {"decisions"}, f"{ident}.expected")
        decisions = expect["decisions"]
        if not isinstance(decisions, dict) or not decisions:
            raise ContractError(f"{ident}: expected.decisions must be a nonempty object")
        if any(not isinstance(key, str) or not key or len(key) > 256 for key in decisions):
            raise ContractError(f"{ident}: invalid semantic decision key")
        _json_value(decisions)
        cases.append(Case(ident, _argv(obj["argv"], f"{ident}.argv"), decisions))
    if len({x.id for x in cases}) != len(cases):
        raise ContractError("case identifiers must be unique")
    input_refs: list[InputRef] = []
    raw_inputs = v.get("inputs", [])
    if not isinstance(raw_inputs, list) or len(raw_inputs) > 128:
        raise ContractError("inputs must be an array of at most 128 source files")
    source_root = path.parent.resolve()
    for entry in raw_inputs:
        obj = _object(entry, {"path", "sha256"}, {"path"}, "input")
        name = obj["path"]
        if (not isinstance(name, str) or not name or "\\x00" in name
                or "\\\\" in name or len(name) > 1024):
            raise ContractError("input.path must be a nonempty relative POSIX file path")
        item_path = Path(name)
        if item_path.is_absolute() or any(x in (".", "..") for x in name.split("/")):
            raise ContractError(f"input file must stay within the manifest directory: {name}")
        try:
            resolved = (source_root / item_path).resolve(strict=True)
        except OSError as exc:
            raise ContractError(f"missing declared input {name}: {exc}") from exc
        if not resolved.is_relative_to(source_root) or not resolved.is_file():
            raise ContractError(f"input must be a regular file within manifest directory: {name}")
        pinned = obj.get("sha256")
        if pinned is not None and (
            not isinstance(pinned, str) or not re.fullmatch(r"[a-f0-9]{64}", pinned)
        ):
            raise ContractError(f"{name}: expected SHA-256 must be a 64-digit lowercase hex string")
        input_refs.append(InputRef(name, pinned))
    if len({item.path for item in input_refs}) != len(input_refs):
        raise ContractError("declared input paths must be unique")
    return Plan(project, path, hashlib.sha256(raw).hexdigest(),
                tuple(variants), tuple(cases), tuple(input_refs), build, timeout)


def read_consumer_output(raw: bytes) -> tuple[dict[str, Any], list[str]]:
    """Read precisely one JSON object; no permissive text scraping or fallback."""
    obj = _object(load_json(raw), {"schema_version", "decisions", "unsupported"},
                  {"schema_version", "decisions", "unsupported"}, "consumer output")
    if type(obj["schema_version"]) is not int or obj["schema_version"] != 1:
        raise ContractError("consumer output schema_version must equal 1")
    decisions, unsupported = obj["decisions"], obj["unsupported"]
    if not isinstance(decisions, dict) or any(
        not isinstance(k, str) or not k or len(k) > 256 for k in decisions
    ):
        raise ContractError("consumer decisions must be a keyed JSON object")
    _json_value(decisions)
    if (not isinstance(unsupported, list) or len(unsupported) > 128
            or any(not isinstance(x, str) or not x or len(x) > 256 for x in unsupported)
            or len(set(unsupported)) != len(unsupported)):
        raise ContractError("unsupported must be an array of distinct nonempty decision keys")
    if set(decisions) & set(unsupported):
        raise ContractError("a decision cannot be both observed and unsupported")
    return decisions, unsupported
