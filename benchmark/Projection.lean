import Std

/- Prefixes of a sequential traversal. Count = consumed + remaining.
   The original always retains the seed while the iterator lives.
   Its replacement retains it exactly while remaining is positive.
   No item survives the iteration that handles it. -/
namespace Projection

structure Snapshot where
  consumed : Nat
  remaining : Nat
  others : Nat
  watchers : Nat

inductive Key where
  | alias | empty | exhausted | weak | multiple | manySteps | zeroSteps
  deriving DecidableEq

def read (s : Snapshot) : Key → Bool
  | .alias => decide (s.others > 0)
  | .empty => decide (s.consumed + s.remaining = 0)
  | .exhausted => decide (s.remaining = 0)
  | .weak => decide (s.watchers > 0)
  | .multiple => decide (s.consumed + s.remaining > 1)
  | .manySteps => decide (s.consumed > 1)
  | .zeroSteps => decide (s.consumed = 0)

/-- Early destruction, successful unwrap, successful mutable borrow.
    With a retained seed all three are false. -/
def outcome (s : Snapshot) : Bool × Bool × Bool :=
  let released := decide (s.remaining + s.others = 0)
  let owns := released && decide (s.consumed > 0)
  (released, owns, owns && decide (s.watchers = 0))

def decode (alias exhausted weak noItem : Bool) : Bool × Bool × Bool :=
  let early := exhausted && !alias
  let owns := early && !noItem
  (early, owns, owns && !weak)

theorem reconstruction (s : Snapshot) (choice : Key)
    (hc : choice = .empty ∨ choice = .zeroSteps) :
    outcome s = decode (read s .alias) (read s .exhausted) (read s .weak) (read s choice) := by
  rcases s with ⟨k, r, a, w⟩
  rcases hc with h | h <;> subst choice <;>
    cases k <;> cases r <;> cases a <;> cases w <;> simp [outcome, read, decode, Nat.add_eq_zero]

def Sufficient (keep : Key → Prop) : Prop :=
  ∀ s t, (∀ i, keep i → read s i = read t i) → outcome s = outcome t

/-- All adequate subsets, including all nonminimal ones. -/
theorem characterize (keep : Key → Prop) :
    Sufficient keep ↔ keep .alias ∧ keep .exhausted ∧ keep .weak ∧
      (keep .empty ∨ keep .zeroSteps) := by
  classical
  constructor
  · intro h
    refine ⟨?_, ?_, ?_, ?_⟩
    · apply Classical.byContradiction
      intro no
      have impossible := h ⟨0,0,0,0⟩ ⟨0,0,1,0⟩ (by
        intro i hi
        cases i <;> first | rfl | exact False.elim (no hi))
      revert impossible
      decide
    · apply Classical.byContradiction
      intro no
      have impossible := h ⟨2,0,0,0⟩ ⟨2,1,0,0⟩ (by
        intro i hi
        cases i <;> first | rfl | exact False.elim (no hi))
      revert impossible
      decide
    · apply Classical.byContradiction
      intro no
      have impossible := h ⟨1,0,0,0⟩ ⟨1,0,0,1⟩ (by
        intro i hi
        cases i <;> first | rfl | exact False.elim (no hi))
      revert impossible
      decide
    · apply Classical.byContradiction
      intro no
      have impossible := h ⟨0,0,0,0⟩ ⟨1,0,0,0⟩ (by
        intro i hi
        cases i <;> first | rfl | exact False.elim (no (.inl hi)) | exact False.elim (no (.inr hi)))
      revert impossible
      decide
  · rintro ⟨ha, he, hw, hc⟩ s t equal
    obtain ⟨key, hk, chosen⟩ : ∃ key, keep key ∧ (key = .empty ∨ key = .zeroSteps) := by
      rcases hc with h | h
      · exact ⟨.empty, h, Or.inl rfl⟩
      · exact ⟨.zeroSteps, h, Or.inr rfl⟩
    rw [reconstruction s key chosen, reconstruction t key chosen,
        equal _ ha, equal _ he, equal _ hw, equal _ hk]

end Projection
