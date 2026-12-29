import Std

/-- A semantic contract retains every decision on every input in the model. -/
def Sufficient {X I : Type} (obs : I → X → Int) (goal : X → Int) (keep : I → Prop) : Prop :=
  ∀ x y, (∀ i, keep i → obs i x = obs i y) → goal x = goal y

/-- One failed prediction rules out every selection that misses its distinguishing set. -/
theorem witness_cut {X I : Type} (obs : I → X → Int) (goal : X → Int)
    (keep : I → Prop) (h : Sufficient obs goal keep) (x y : X) (hne : goal x ≠ goal y) :
    ∃ i, keep i ∧ obs i x ≠ obs i y := by
  apply Classical.byContradiction
  intro no
  apply hne
  apply h x y
  intro i hi
  exact Classical.byContradiction fun diff => no ⟨i, hi, diff⟩

/-- Every recoverable decision factors through its retained observations.
The decoder need only be correct on observation tuples in the image. -/
theorem sufficient_iff_decoder {X I : Type} (obs : I → X → Int)
    (goal : X → Int) (keep : I → Prop) :
    Sufficient obs goal keep ↔
      ∃ decode : ({i // keep i} → Int) → Int,
        ∀ x, decode (fun i => obs i.val x) = goal x := by
  classical
  constructor
  · intro h
    let view := fun x (i : {i // keep i}) => obs i.val x
    refine ⟨fun v => if p : ∃ x, view x = v then goal (Classical.choose p) else 0, ?_⟩
    intro x
    change (if p : ∃ y, view y = view x then goal (Classical.choose p) else 0) = goal x
    have hex : ∃ y, view y = view x := ⟨x, rfl⟩
    rw [dif_pos hex]
    apply h
    intro i hi
    exact congrFun (Classical.choose_spec hex) ⟨i, hi⟩
  · rintro ⟨decode, correct⟩ x y eq
    rw [← correct x, ← correct y]
    exact congrArg decode (funext fun i => eq i.val i.property)
