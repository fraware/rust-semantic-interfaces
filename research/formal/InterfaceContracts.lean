import Std

/-! Private abstract model. These theorems do not verify rustc or Kani. -/
namespace SemanticInterfaces

universe u v
variable {X : Type u} {Y : Type v}

/-- A query is identifiable from an observation exactly when it is constant on fibers. -/
def FiberConstant (observe : X → Y) (query : X → Prop) : Prop :=
  ∀ x x', observe x = observe x' → (query x ↔ query x')

def Factors (observe : X → Y) (query : X → Prop) : Prop :=
  ∃ readout : Y → Prop, ∀ x, readout (observe x) ↔ query x

theorem factors_iff_fiberConstant (observe : X → Y) (query : X → Prop) :
    Factors observe query ↔ FiberConstant observe query := by
  constructor
  · rintro ⟨readout, h⟩ x x' eq
    exact (h x).symm.trans (eq ▸ h x')
  · intro h
    refine ⟨fun y => ∃ x, observe x = y ∧ query x, ?_⟩
    intro x
    constructor
    · rintro ⟨x', eq, hp⟩
      exact (h x' x eq).mp hp
    · intro hp
      exact ⟨x, rfl, hp⟩

theorem collision_precludes_exact_readout (observe : X → Y) (query : X → Prop)
    (x x' : X) (eq : observe x = observe x') (yes : query x) (no : ¬ query x') :
    ¬ Factors observe query := by
  intro h
  exact no (((factors_iff_fiberConstant observe query).mp h x x' eq).mp yes)

/-- Exactness on the available domain; intentionally no coverage claim. -/
def AvailableExact (observe : X → Option Y) (readout : Y → Bool)
    (query : X → Bool) : Prop :=
  ∀ x y, observe x = some y → readout y = query x

/-- Conservative skip policy: an unknown result does not certify safe eligibility. -/
def conservative (readout : Y → Bool) (obs : Option Y) : Bool :=
  match obs with
  | none => true
  | some y => readout y

theorem conservative_eq_iff (observe : X → Option Y) (readout : Y → Bool)
    (query : X → Bool) (h : AvailableExact observe readout query) (x : X) :
    conservative readout (observe x) = query x ↔
      (observe x = none → query x = true) := by
  cases eq : observe x with
  | none =>
    change true = query x ↔ (none = none → query x = true)
    constructor
    · intro heq _
      exact heq.symm
    · intro heq
      exact (heq rfl).symm
  | some y => simp [conservative, h x y eq]

/-- With exact available results, the conservative policy never turns an
    original positive skip classification into a negative one. -/
theorem conservative_preserves_positive (observe : X → Option Y) (readout : Y → Bool)
    (query : X → Bool) (h : AvailableExact observe readout query) (x : X)
    (positive : query x = true) :
    conservative readout (observe x) = true := by
  cases eq : observe x with
  | none => rfl
  | some y => exact (h x y eq).trans positive

theorem unavailable_negative_changes_decision (observe : X → Option Y)
    (readout : Y → Bool) (query : X → Bool) (x : X)
    (unavailable : observe x = none) (negative : query x = false) :
    conservative readout (observe x) ≠ query x := by
  simp [conservative, unavailable, negative]

/-- A fallback is a control for the policy effect, not removal of a dependency. -/
def fallback (readout : Y → Bool) (original : X → Bool)
    (observe : X → Option Y) (x : X) : Bool :=
  match observe x with
  | none => original x
  | some y => readout y

theorem fallback_exact (observe : X → Option Y) (readout : Y → Bool)
    (query : X → Bool) (h : AvailableExact observe readout query) (x : X) :
    fallback readout query observe x = query x := by
  unfold fallback
  split
  · rfl
  · rename_i y eq
    exact h x y eq

/-- The actual observation distinguishes unavailable from available empty.
    This example shows why collapsing them can destroy exactness. -/
def emptyOrUnavailable (x : Bool) : Option (List Nat) :=
  if x then none else some []

def collapse (x : Option (List Nat)) : List Nat := x.getD []

theorem empty_unavailable_collision :
    ¬ Factors (fun x => collapse (emptyOrUnavailable x)) (fun x => x = true) := by
  apply collision_precludes_exact_readout _ _ true false
  · rfl
  · rfl
  · decide

/-- Deterministic bounded worklist abstraction: S includes the entire pending
    worklist and visited-set state; next is shared by the compared consumers.
    Budget exhaustion is conservative true. No claim about Kani's implementation. -/
def run {S : Type u} (classify : S → Bool) (next : S → Option S) :
    Nat → S → Bool
  | 0, _ => true
  | fuel + 1, s =>
      if classify s then true else
        match next s with
        | none => false
        | some s' => run classify next fuel s'

def trace {S : Type u} (classify : S → Bool) (next : S → Option S) :
    Nat → S → List S
  | 0, _ => []
  | fuel + 1, s =>
      s :: (if classify s then [] else
        match next s with
        | none => []
        | some s' => trace classify next fuel s')

/-- Agreement only along the original visited trace suffices, provided the
    transition function, initial state and budget are identical. -/
theorem run_eq_of_trace_agreement {S : Type u} (a b : S → Bool)
    (next : S → Option S) (fuel : Nat) (s : S)
    (h : ∀ t, t ∈ trace a next fuel s → a t = b t) :
    run a next fuel s = run b next fuel s := by
  induction fuel generalizing s with
  | zero => rfl
  | succ fuel ih =>
    have head : a s = b s := h s (by simp [trace])
    cases ha : a s with
    | true =>
      have hb : b s = true := head.symm.trans ha
      simp [run, ha, hb]
    | false =>
      have hb : b s = false := head.symm.trans ha
      cases hn : next s with
      | none => simp [run, ha, hb, hn]
      | some t =>
        simp only [run, ha, hb, Bool.false_eq_true, ite_false, hn]
        apply ih
        intro q hq
        apply h
        simp [trace, ha, hn, hq]

/-- Integer cost model with shared fixed and analysis costs.
    n = full list size, k = demanded prefix, p = per-operand projection,
    q = incremental retrieval overhead. No empirical fitting. -/
def eagerCost (fixed n k p analysis : Nat) : Nat :=
  fixed + n * p + k * analysis

def lazyCost (fixed k p q analysis : Nat) : Nat :=
  fixed + k * p + k * q + k * analysis

theorem lazy_le_eager_iff (fixed n k p q analysis : Nat) (h : k ≤ n) :
    lazyCost fixed k p q analysis ≤ eagerCost fixed n k p analysis ↔
      k * q ≤ (n - k) * p := by
  have hn : n = k + (n - k) := by omega
  have hp : n * p = k * p + (n - k) * p := by
    calc
      n * p = (k + (n - k)) * p := congrArg (fun t => t * p) hn
      _ = k * p + (n - k) * p := Nat.add_mul ..
  unfold lazyCost eagerCost
  omega

theorem full_scan_extra_cost (fixed n p q analysis : Nat) :
    lazyCost fixed n p q analysis = eagerCost fixed n n p analysis + n * q := by
  unfold lazyCost eagerCost
  omega

#print axioms factors_iff_fiberConstant
#print axioms collision_precludes_exact_readout
#print axioms conservative_eq_iff
#print axioms conservative_preserves_positive
#print axioms unavailable_negative_changes_decision
#print axioms fallback_exact
#print axioms empty_unavailable_collision
#print axioms run_eq_of_trace_agreement
#print axioms lazy_le_eager_iff
#print axioms full_scan_extra_cost

end SemanticInterfaces
