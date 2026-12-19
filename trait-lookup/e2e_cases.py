"""Frozen stock Kani path-resolution regression corpus.

Every positive case is a pre-existing, source-pinned upstream regression at
Kani 9bf41c8. The negative control is a disclosed local one-line mutation.
No case selection is allowed after looking at experimental outcomes.
"""
from __future__ import annotations

from dataclasses import dataclass

KANI_SHA = "9bf41c80c4f6aa222b437f0bcf80d15c632b2867"
RUST_SHA = "137d1d49458b73b7b85d2c1599d8730886d65e47"
CBMC_VERSION = "6.11.0"


@dataclass(frozen=True)
class Case:
    label: str
    upstream_path: str
    blob_sha: str
    harness: str
    flags: tuple[str, ...]


STUB_FLAGS = ("-Z", "stubbing")
CONTRACT_FLAGS = ("-Z", "function-contracts", "-Z", "stubbing")

CASES = (
    Case("same_trait_foo", "tests/kani/Stubbing/stub_trait_method.rs",
         "83f4f74cbb13282c4353ba4413275dce918f98f2",
         "check_stub_trait_a_foo", STUB_FLAGS),
    Case("same_trait_bar", "tests/kani/Stubbing/stub_trait_method.rs",
         "83f4f74cbb13282c4353ba4413275dce918f98f2",
         "check_stub_trait_a_bar", STUB_FLAGS),
    Case("other_trait_bar", "tests/kani/Stubbing/stub_trait_method.rs",
         "83f4f74cbb13282c4353ba4413275dce918f98f2",
         "check_stub_trait_b_bar", STUB_FLAGS),
    Case("supertrait", "tests/kani/Stubbing/stub_trait_supertrait.rs",
         "3793e0adc18fc1ffee50ed43df95f1e7b4c7aceb",
         "check_stub_supertrait_method", STUB_FLAGS),
    Case("subtrait", "tests/kani/Stubbing/stub_trait_supertrait.rs",
         "3793e0adc18fc1ffee50ed43df95f1e7b4c7aceb",
         "check_stub_subtrait_method", STUB_FLAGS),
    Case("method_generics", "tests/kani/Stubbing/stub_generic_trait_function.rs",
         "1a817f3d8c0eb66a4f0b314ce8e739d70bacc69f",
         "harness", STUB_FLAGS),
    Case("trait_contract", "tests/kani/FunctionContracts/generic_trait_method.rs",
         "7d5bc32215481d0247e236ef79de4da978aea991",
         "generic_contract", CONTRACT_FLAGS),
    Case("default_contract_unqualified",
         "tests/kani/FunctionContracts/generic_trait_method.rs",
         "7d5bc32215481d0247e236ef79de4da978aea991",
         "unqualified_default_contract", CONTRACT_FLAGS),
    Case("default_contract_qualified",
         "tests/kani/FunctionContracts/generic_trait_method.rs",
         "7d5bc32215481d0247e236ef79de4da978aea991",
         "qualified_default_contract", CONTRACT_FLAGS),
    Case("generic_verified_stub",
         "tests/kani/FunctionContracts/generic_trait_method.rs",
         "7d5bc32215481d0247e236ef79de4da978aea991",
         "verified_generic_stub", CONTRACT_FLAGS),
)

NEGATIVE_INPUT = "tests/kani/Stubbing/stub_trait_method.rs"
NEGATIVE_HARNESS = "check_stub_trait_a_foo"
NEGATIVE_OLD = "assert_eq!(x.foo(), 1);"
NEGATIVE_NEW = "assert_eq!(x.foo(), 999);"
