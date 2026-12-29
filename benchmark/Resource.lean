import Std

/- A snapshot is taken with the item in hand. 'other' excludes both that item
   and the iterator. A weak observer affects exclusive access, not unwrapping.
   'release' marks a transition where the replacement relinquishes its owner. -/
namespace Resource

structure Frame where
  other : Nat
  weak : Nat
  release : Bool

inductive Access where
  | shared | recover | exclusive
  deriving DecidableEq

def access (strong weak : Nat) : Access :=
  if strong = 1 then (if weak = 0 then .exclusive else .recover) else .shared

def unwrap : Access → Bool
  | .shared => false
  | _ => true

def borrow : Access → Bool
  | .exclusive => true
  | _ => false

def original (f : Frame) : Access := access (f.other + 2) f.weak

def edited (f : Frame) : Access :=
  access (f.other + 1 + (if f.release then 0 else 1)) f.weak

/-- Two decisions jointly recover every access class. -/
theorem separate (x y : Access) :
    x = y ↔ unwrap x = unwrap y ∧ borrow x = borrow y := by
  cases x <;> cases y <;> decide

/-- Every sufficient representation, even outside the proposed feature set,
    is injective on the three classes. -/
theorem minimal {Y : Type} (encode : Access → Y) (u b : Y → Bool)
    (hu : ∀ a, u (encode a) = unwrap a) (hb : ∀ a, b (encode a) = borrow a) :
    ∀ ⦃x y : Access⦄, encode x = encode y → x = y := by
  intro x y he
  apply (separate x y).mpr
  exact ⟨by rw [← hu, ← hu, he], by rw [← hb, ← hb, he]⟩

theorem one_bit_impossible (encode : Access → Bool) (u b : Bool → Bool)
    (hu : ∀ a, u (encode a) = unwrap a) (hb : ∀ a, b (encode a) = borrow a) :
    False := by
  have inj := minimal encode u b hu hb
  have h₁ : encode .shared ≠ encode .recover := fun h => by cases inj h
  have h₂ : encode .shared ≠ encode .exclusive := fun h => by cases inj h
  have h₃ : encode .recover ≠ encode .exclusive := fun h => by cases inj h
  cases a : encode .shared <;> cases c : encode .recover <;>
    cases d : encode .exclusive <;> simp_all

theorem local_access (f : Frame) :
    original f = edited f ↔ f.release = false ∨ f.other > 0 := by
  rcases f with ⟨a,w,r⟩
  cases r <;> cases a <;> cases w <;> simp [original, edited, access]

theorem local_borrow (f : Frame) :
    borrow (original f) = borrow (edited f) ↔
      f.release = false ∨ f.other > 0 ∨ f.weak > 0 := by
  rcases f with ⟨a,w,r⟩
  cases r <;> cases a <;> cases w <;> simp [original, edited, access, borrow]

/-- Lift an exact one-step criterion to every finite trace, including
    early termination and changing alias counts. -/
theorem lift_rule {A B : Type} (left right : A → B) (safe : A → Prop)
    (rule : ∀ x, left x = right x ↔ safe x) (xs : List A) :
    xs.map left = xs.map right ↔ ∀ x ∈ xs, safe x := by
  induction xs with
  | nil => simp
  | cons x xs ih => simp [rule, ih]

theorem borrow_safe (xs : List Frame) :
    xs.map (fun x => borrow (original x)) = xs.map (fun x => borrow (edited x)) ↔
    ∀ x ∈ xs, x.release = false ∨ x.other > 0 ∨ x.weak > 0 :=
  lift_rule _ _ _ local_borrow xs

/-- A client observes only the access trace. The distinguishing client
    recognizes the original trace exactly. -/
theorem contextual (xs : List Frame) :
    (∀ client : List Access → Bool, client (xs.map original) = client (xs.map edited)) ↔
    ∀ x ∈ xs, x.release = false ∨ x.other > 0 := by
  rw [← lift_rule original edited _ local_access xs]
  constructor
  · intro h
    have t := h (fun ys => decide (xs.map original = ys))
    simpa using t
  · intro h client
    rw [h]

/-- A count observer is strictly stronger than the access quotient. -/
theorem count_safe (xs : List Frame) :
    xs.map (fun x => x.other + 2) =
      xs.map (fun x => x.other + 1 + if x.release then 0 else 1) ↔
    ∀ x ∈ xs, x.release = false := by
  apply lift_rule
  intro x
  cases h : x.release <;> simp [h]

end Resource
